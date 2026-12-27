#!/usr/bin/env python3
"""
verify_offsets.py — magic64 patch offsets safety check

パッチを当てる前に、uboot_b.bin の対象オフセットに
「期待通りの命令ワードが入っているか」を確認します。

想定通りのワードが入っていれば [OK]、
既にパッチ済みなら [ALREADY_PATCHED]、
異なるワードが入っていれば [MISMATCH] を表示します。

[MISMATCH] の場合、そのオフセットは別ファームウェアの可能性が高く、
パッチを当てると起動不能（ブリック）になる恐れがあります。
docs/04_OFFSET_FINDING.md の手順で再特定してください。

使用例:
    python verify_offsets.py uboot_b.bin
    python verify_offsets.py uboot_b.bin --verbose
    python verify_offsets.py uboot_b.bin --load-base 0xb5000000

Exit code:
    0  全オフセット OK（または ALREADY_PATCHED）
    1  1つ以上 MISMATCH
    2  ファイル読み込みエラー等
"""

import argparse
import os
import struct
import sys

# ──────────────────────────────────────────────────────────────────────
# 検証対象（ファームウェア 2.8.0_U / Nubia S 5G A403ZT / Z6701S で確認済み）
#
# key:   コードオフセット（ファイルオフセット - DHTB ヘッダ 0x200）
#         magic_pack_ums9620.py の --patch に渡す値と同じ
# value: (期待ワード, パッチワード, 説明)
#   - 期待ワード: 純正 uboot_b.bin に入っているべき現在のワード
#                 ※ little-endian 32bit 値（struct.unpack('<I', ...) の結果）
#   - パッチワード: magic64 で書き込む予定のワード
#
# ファイル上のバイト列との関係:
#   期待ワード 0xA9BE7BFD → ファイルバイト列 fd 7b be a9
#   （ARM64 命令は little-endian で格納される）
# ──────────────────────────────────────────────────────────────────────
PATCHES = {
    0x1FEC8: (
        0x97FFAF10,   # BL 0xbd08 (signed imm26 = -0x143c0)
        0xD503201F,   # NOP
        "BL 0xbd08 (警告呼び出し) -> NOP",
    ),
    0xBB08: (
        0xA9BE7BFD,   # STP X29, X30, [SP, #-0x20]!
        0xD65F03C0,   # RET
        "0xbd08 関数先頭 -> RET",
    ),
}

# DHTB ヘッダサイズ（"DHTB" の4バイト + ペイロードサイズ等）
DHTB_HEADER_SIZE = 0x200

# 検証済みファームウェアのパーティションサイズ（参考表示用）
EXPECTED_PARTITION_SIZE = 0x900000  # 9,437,184 bytes
# 有効コードサイズ（uboot_bak.bin のサイズ）
EXPECTED_PAYLOAD_END = 0x217398  # 2,192,280 bytes


def read_u32(data, offset):
    """ファイルオフセット offset から 4 バイト little-endian を読む"""
    return struct.unpack("<I", data[offset:offset + 4])[0]


def check_dhtb_header(data):
    """先頭が DHTB ヘッダで始まっているかチェック"""
    if len(data) < DHTB_HEADER_SIZE:
        return False, f"ファイルサイズが小さすぎます ({len(data)} bytes)"

    magic = data[:4]
    if magic != b"DHTB":
        return False, f"先頭が DHTB ではありません: {magic.hex()} (期待: 44485442)"

    # mImgSize (offset 0x08 にあることが多い、参考表示のみ)
    img_size = read_u32(data, 0x08) if len(data) >= 0x0C else 0
    return True, f"DHTB ヘッダ OK (mImgSize=0x{img_size:x})"


def verify_patches(data, verbose=False):
    """全パッチオフセットを検証。結果リストを返す"""
    results = []

    for code_off, (expected_orig, patch_word, desc) in PATCHES.items():
        file_off = code_off + DHTB_HEADER_SIZE

        if file_off + 4 > len(data):
            results.append({
                "code_off": code_off,
                "file_off": file_off,
                "status": "OUT_OF_RANGE",
                "cur": None,
                "expected_orig": expected_orig,
                "patch_word": patch_word,
                "desc": desc,
            })
            continue

        cur = read_u32(data, file_off)

        if cur == expected_orig:
            status = "OK"
        elif cur == patch_word:
            status = "ALREADY_PATCHED"
        else:
            status = "MISMATCH"

        results.append({
            "code_off": code_off,
            "file_off": file_off,
            "status": status,
            "cur": cur,
            "expected_orig": expected_orig,
            "patch_word": patch_word,
            "desc": desc,
        })

    return results


def print_results(results, verbose=False):
    """検証結果を見やすく表示"""
    print()
    print("Patch verification results:")
    print("-" * 78)

    for r in results:
        code_off = r["code_off"]
        file_off = r["file_off"]
        status = r["status"]
        desc = r["desc"]

        if status == "OK":
            icon = "OK"
            detail = f"cur=0x{r['cur']:08x} (== expected orig)"
        elif status == "ALREADY_PATCHED":
            icon = "ALREADY_PATCHED"
            detail = f"cur=0x{r['cur']:08x} (== patch word)"
        elif status == "OUT_OF_RANGE":
            icon = "OUT_OF_RANGE"
            detail = "file offset beyond file size"
        else:  # MISMATCH
            icon = "MISMATCH"
            detail = (
                f"cur=0x{r['cur']:08x} "
                f"expected_orig=0x{r['expected_orig']:08x} "
                f"patch=0x{r['patch_word']:08x}"
            )

        print(f"  [{icon}] code 0x{code_off:x}  file 0x{file_off:x}")
        print(f"         {desc}")
        print(f"         {detail}")

        if verbose and status == "MISMATCH":
            print(f"         >>> オフセットが異なります。")
            print(f"         >>> docs/04_OFFSET_FINDING.md で再特定してください。")

    print("-" * 78)


def summarize(results):
    """終了コードを決める"""
    mismatches = sum(1 for r in results if r["status"] == "MISMATCH")
    out_of_range = sum(1 for r in results if r["status"] == "OUT_OF_RANGE")
    already = sum(1 for r in results if r["status"] == "ALREADY_PATCHED")
    ok_count = sum(1 for r in results if r["status"] == "OK")

    print()
    print(f"Summary: OK={ok_count}  ALREADY_PATCHED={already}  "
          f"MISMATCH={mismatches}  OUT_OF_RANGE={out_of_range}")

    if mismatches > 0 or out_of_range > 0:
        print()
        print("  ⚠️  オフセットが一致しない箇所があります。")
        print("  ⚠️  このファイルにパッチを当てると起動不能になる可能性があります。")
        print("  ⚠️  docs/04_OFFSET_FINDING.md の手順でオフセットを再特定してください。")
        return 1

    if already > 0 and ok_count == 0:
        print()
        print("  このファイルはすでにパッチ済みです。")
        print("  純正 uboot_b.bin に対して実行してください。")
        return 0  # 既にパッチ済みなら安全上の問題はない

    print()
    print("  ✓ すべてのオフセットが期待通りです。パッチ生成に進んでください。")
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Verify magic64 patch offsets against a stock uboot_b.bin",
    )
    parser.add_argument(
        "input",
        help="uboot_b.bin のパス",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="MISMATCH 時に詳細メッセージを表示",
    )
    parser.add_argument(
        "--load-base",
        default="0xb5000000",
        help="参考表示用の LOAD_BASE (default: 0xb5000000)",
    )
    args = parser.parse_args()

    path = args.input
    if not os.path.exists(path):
        print(f"ERROR: ファイルが見つかりません: {path}", file=sys.stderr)
        return 2

    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError as e:
        print(f"ERROR: 読み込み失敗: {e}", file=sys.stderr)
        return 2

    print(f"File: {path}")
    print(f"Size: {len(data)} bytes (0x{len(data):x})")
    print(f"LOAD_BASE: {args.load_base}")

    # DHTB ヘッダの確認
    ok, msg = check_dhtb_header(data)
    print(f"Header: {msg}")
    if not ok:
        print("ERROR: DHTB ヘッダが不正です。正しい uboot_b.bin を指定してください。",
              file=sys.stderr)
        return 2

    # パーティションサイズの参考表示
    if len(data) == EXPECTED_PARTITION_SIZE:
        print(f"Partition size: OK (matches Nubia S 5G 0x{EXPECTED_PARTITION_SIZE:x})")
    else:
        print(f"Partition size: WARNING "
              f"(expected 0x{EXPECTED_PARTITION_SIZE:x} for Nubia S 5G, "
              f"got 0x{len(data):x})")

    # 検証実行
    results = verify_patches(data, verbose=args.verbose)
    print_results(results, verbose=args.verbose)
    return summarize(results)


if __name__ == "__main__":
    sys.exit(main())
