#!/usr/bin/env python3
"""
verify_offsets.py — magic64 patch offsets safety check

パッチを当てる前に、uboot_b.bin の対象オフセットに
「期待通りの命令ワードが入っているか」を確認します。

想定通りのワードが入っていれば [OK]、
既にパッチ済みなら [ALREADY_PATCHED]、
異なるワードが入っていれば [MISMATCH] を表示します。

magic64 適用後のファイル（payload が 0x210 に移動）も自動検出して
正しく検証します。

使用例:
    python verify_offsets.py uboot_b.bin
    python verify_offsets.py uboot_patched_ret.img
    python verify_offsets.py uboot_b.bin --verbose
"""

import argparse
import os
import struct
import sys

PATCHES = {
    0x1FEC8: (
        0x97FFAF10,   # BL 0xbd08
        0xD503201F,   # NOP
        "BL 0xbd08 (警告呼び出し) -> NOP",
    ),
    0xBB08: (
        0xA9BE7BFD,   # STP X29, X30, [SP, #-0x20]!
        0xD65F03C0,   # RET
        "0xbd08 関数先頭 -> RET",
    ),
}

# 純正ファイルの DHTB ヘッダサイズ
DHTB_HEADER_SIZE = 0x200
# magic64 適用後の DHTB ヘッダサイズ（payload が 0x210 に移動）
MAGIC64_HEADER_SIZE = 0x210

EXPECTED_PARTITION_SIZE = 0x900000


def read_u32(data, offset):
    """ファイルオフセット offset から 4 バイト little-endian を読む"""
    return struct.unpack("<I", data[offset:offset + 4])[0]


def detect_magic64(data):
    """
    magic64 適用済みかを検出する。

    magic64 は 0x200 に B (branch) 命令を配置し、
    その後ろを NOP でパディングする。
    純正ファイルでは 0x200 に BL 0xbd08 などの実命令がある。
    """
    if len(data) < DHTB_HEADER_SIZE + 0x10:
        return False

    w0 = read_u32(data, DHTB_HEADER_SIZE)
    # ARM64 B 命令: bits[31:26] = 0b000101 → 0x14000000
    is_branch = (w0 & 0xFC000000) == 0x14000000

    # 後続が NOP または 0 でパディングされているか確認
    pad_words = [read_u32(data, DHTB_HEADER_SIZE + i) for i in (4, 8, 12)]
    is_padded = all(w in (0xD503201F, 0x00000000) for w in pad_words)

    return is_branch and is_padded


def check_dhtb_header(data, is_magic64):
    """先頭が DHTB ヘッダで始まっているかチェック"""
    if len(data) < DHTB_HEADER_SIZE:
        return False, f"ファイルサイズが小さすぎます ({len(data)} bytes)"

    magic = data[:4]
    if magic != b"DHTB":
        return False, f"先頭が DHTB ではありません: {magic.hex()} (期待: 44485442)"

    return True, "DHTB ヘッダ OK"


def verify_patches(data, header_size, verbose=False):
    """全パッチオフセットを検証。結果リストを返す"""
    results = []

    for code_off, (expected_orig, patch_word, desc) in PATCHES.items():
        file_off = code_off + header_size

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
    print()
    print("Patch verification results:")
    print("-" * 78)

    for r in results:
        status = r["status"]
        if status == "OK":
            icon = "OK"
            detail = f"cur=0x{r['cur']:08x} (== expected orig)"
        elif status == "ALREADY_PATCHED":
            icon = "ALREADY_PATCHED"
            detail = f"cur=0x{r['cur']:08x} (== patch word)"
        elif status == "OUT_OF_RANGE":
            icon = "OUT_OF_RANGE"
            detail = "file offset beyond file size"
        else:
            icon = "MISMATCH"
            detail = (
                f"cur=0x{r['cur']:08x} "
                f"expected_orig=0x{r['expected_orig']:08x} "
                f"patch=0x{r['patch_word']:08x}"
            )

        print(f"  [{icon}] code 0x{r['code_off']:x}  file 0x{r['file_off']:x}")
        print(f"         {r['desc']}")
        print(f"         {detail}")

        if verbose and status == "MISMATCH":
            print("         >>> オフセットが異なります。")
            print("         >>> docs/04_OFFSET_FINDING.md で再特定してください。")

    print("-" * 78)


def summarize(results):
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
        print("  ✓ パッチ済みファイルです。パッチは正しく適用されています。")
        return 0

    print()
    print("  ✓ すべてのオフセットが期待通りです。パッチ生成に進んでください。")
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Verify magic64 patch offsets against a uboot_b.bin",
    )
    parser.add_argument("input", help="uboot_b.bin または uboot_patched_*.img のパス")
    parser.add_argument("--verbose", "-v", action="store_true")
    parser.add_argument("--load-base", default="0xb5000000")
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

    is_magic64 = detect_magic64(data)
    header_size = MAGIC64_HEADER_SIZE if is_magic64 else DHTB_HEADER_SIZE

    print(f"File: {path}")
    print(f"Size: {len(data)} bytes (0x{len(data):x})")
    print(f"LOAD_BASE: {args.load_base}")
    print(f"Mode: {'magic64-patched' if is_magic64 else 'stock'}")
    print(f"Header size: 0x{header_size:x}")

    ok, msg = check_dhtb_header(data, is_magic64)
    print(f"Header: {msg}")
    if not ok:
        print("ERROR: DHTB ヘッダが不正です。", file=sys.stderr)
        return 2

    if len(data) == EXPECTED_PARTITION_SIZE:
        print(f"Partition size: OK (0x{EXPECTED_PARTITION_SIZE:x})")
    else:
        print(f"Partition size: WARNING "
              f"(expected 0x{EXPECTED_PARTITION_SIZE:x}, got 0x{len(data):x})")

    results = verify_patches(data, header_size, verbose=args.verbose)
    print_results(results, verbose=args.verbose)
    return summarize(results)


if __name__ == "__main__":
    sys.exit(main())
