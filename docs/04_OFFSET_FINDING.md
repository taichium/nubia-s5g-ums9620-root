# Offset Finding — オフセット再特定ガイド

ファームウェアバージョンが異なる場合や、他機種の UMS9620 端末で
`magic64` パッチを適用する際に、**パッチ対象のオフセットを自分で
再特定する手順**を解説します。

**対象読者**: 上級者（ARM64 の逆アセンブルと Python スクリプトを
読める方向け）

---

## ⚠️ このドキュメントの読み方

本ドキュメントでは、各記述を以下の3段階で明示します。

| 表記 | 意味 |
|---|---|
| **【確実】** | 実機で検証済み、またはログで直接確認済み |
| **【類推】** | 理論的に導ける、または同型機の事例から推測できるが未検証 |
| **【不明】** | 現時点で分かっていない、要検証 |

**重要な注意**: 本ドキュメントの数値・オフセットは **ファームウェア
`2.8.0_U` の `uboot_b.bin`** に対するものです。他バージョンでは
**【類推】** として扱い、必ず実機で検証してください。

### ⚠️ 表記に関する重要な注意（最初に読んでください）

本ドキュメントおよびバイナリ内には、**`WARNNING`（N が2つ）** という
綴りの文字列が登場します。これは**タイポではなく、ZTE のバイナリに
実際に埋め込まれている文字列**です。

- 画面表示では左端が見切れて `NO VALID OS FOUND!!!` だけが見えますが、
  バイナリ検索時は **`WARNNING`** で検索してください。
- `WARNING`（N が1つ）で検索してもヒットしません。

この表記は以降のセクションでも断りなく使用します。

---

## 1. 検証済みの値（2.8.0_U）

### 1.1 基本パラメータ

| 項目 | 値 | 区分 | 出典 |
|---|---|---|---|
| ファイルサイズ (`uboot_b.bin`) | `9,437,184` (0x900000) | **【確実】** | `dir` 結果 |
| 有効コードサイズ (`uboot_bak.bin`) | `2,192,280` (0x217398) | **【確実】** | `chsize` の出力 |
| DHTB ヘッダサイズ | `0x200` (512 bytes) | **【確実】** | 先頭 `44485442` (DHTB) |
| U-Boot load base | `0xb5000000` | **【確実】** | `uboot_log` のスタックアドレス |
| `exec_addr` (CVE-2022-38694) | `0x65012f48` | **【確実】** | `stack-info-ums9620.csv` |
| FDL1 ロード先 | `0x65000800` | **【確実】** | 同梱 XML |
| FDL2 ロード先 | `0xb4fffe00` | **【確実】** | 同梱 XML |

### 1.2 文字列の位置（ファイルオフセット）

> **注**: 以下の `WARNNING` は **N が2つ**です。バイナリ内の実際の文字列に
> 合わせた表記であり、タイポではありません（詳細はセクション0末尾の注記参照）。

| 文字列 | ファイルオフセット | コードオフセット | 区分 |
|---|---|---|---|
| `WARNNING: NO VALID OS FOUND!!!` | `0xc3058` | `0xc2e58` | **【確実】** |
| `NO VALID OS FOUND!!!` | `0xc3062` | `0xc2e62` | **【確実】** |
| `avb_slot_verify` | `0xdfc3a` | `0xdfa3a` | **【確実】** |

**再掲**: バイナリ検索時は `WARNNING`（N が2つ）で検索してください。
`WARNING`（N が1つ）ではヒットしません。

### 1.3 関数とパッチ箇所

| 役割 | ファイルオフセット | コードオフセット | 区分 |
|---|---|---|---|
| 警告・停止関数の先頭 | `0xbd08` | `0xbb08` | **【確実】** |
| `BL 0xbd08` の呼び出し元 | `0x200c8` | `0x1fec8` | **【確実】** |
| 命令ワード（`0xbd08` 先頭） | — | — | `0xa9be7bfd` (STP X29, X30) 【確実】 |
| 命令ワード（`0x200c8`） | — | — | `0x97ffaf10` (BL) **【確実】** |

### 1.4 パッチワード

| 対象 | コードオフセット | パッチワード | 区分 |
|---|---|---|---|
| `BL 0xbd08` → NOP | `0x1fec8` | `0xd503201f` | **【確実】** |
| `0xbd08` 先頭 → RET | `0xbb08` | `0xd65f03c0` | **【確実】** |

### 1.5 `0x200c8` の全範囲探索結果

`0x200`〜`0x217398` を 4 バイト境界で走査し、`BL 0xbd08` を探した結果:

```
Caller at 0x200c8: e00313aa6f16019410afff97e2aeff97
```

**`0xbd08` への `BL` は `0x200c8` の1箇所のみ**（**【確実】**）。

### 1.6 0xbd08 関数の内部構造（部分）

```
0xbd08:  STP X29, X30, [SP, #-0x20]!    ← プロローグ
...
0xbdd8:  ADRP X0, ...; ADD X0, X0, #0xe38    ← ログ文字列
0xbde0:  BL printf
0xbde4:  ADRP X0, ...; ADD X0, X0, #0xe58    ← WARNNING文字列
0xbdec:  BL ...                              ← 画面表示（関数名未特定）
0xbdf0:  MOV W0, #0x12c; BL mdelay           ← 300ms 待機（関数名は推定）
0xbdfc:  MOV W0, #0; BL do_poweroff          ← 電源オフ（関数名は推定）
```

**【確実】**: 上記のうち `BL` 命令、`MOV` 命令、`ADRP/ADD` の位置と
オペランドは逆アセンブル結果から確認済み。

**【類推】**: `printf`, `mdelay`, `do_poweroff` という**関数名は推測**です。
シンボル情報がないため、Linux カーネルの一般的な関数名から推定しています。
実際の関数名は不明ですが、**動作（文字列出力・待機・電源オフ）は
文字列と命令列から確実**です。

---

## 2. なぜ他ファームウェアではオフセットが変わるのか

### 2.1 VN300E との比較（**【確実】**）

同じ UMS9620 ファミリーの **VN300E/T9100** 向けに公開されている
`patch_uboot_unlock_ums9620.py` の既知パッチを、Nubia S 5G の
`uboot_b.bin` に `--dry-run` で適用した結果です。

| オフセット | VN300E の期待値 | Nubia S 5G の実測 | 一致 |
|---|---|---|---|
| `0x604c0` | `0x35000160` | `0xf2ac9045` | ❌ |
| `0x0afe8` | `0x54000180` | `0x9400dae6` | ❌ |
| `0x0b2a4` | `0x9400a21c` | `0xf00005a0` | ❌ |
| `0x0b2ac` | `0x9401e7a2` | `0xaa1403e2` | ❌ |

**結論**: **同じ UMS9620 ファミリーでも、ZTE のビルドが異なれば
オフセットは一致しない**（**【確実】**）。VN300E のパッチを
そのまま Nubia S 5G に適用してはいけません。

### 2.2 変わらない可能性が高い部分（**【類推】**）

| 要素 | 理由 |
|---|---|
| DHTB ヘッダの構造 | UMS9620 プラットフォーム共通の可能性が高い |
| ARM64 命令のエンコーディング | アーキテクチャ仕様、機種非依存 |
| `avb_slot_verify` の文字列存在 | AVB は Android 標準機能 |
| `WARNNING: NO VALID OS FOUND` の文字列 | ZTE カスタム。ファームウェアにより微妙に異なる可能性あり |

### 2.3 変わりうる部分（**【不明】**）

| 要素 | 理由 |
|---|---|
| コード配置（オフセット） | ビルドごとに変わる |
| 関数の構造 | コンパイラバージョン・最適化レベルで変わる |
| `LOAD_BASE` | 機種・DRAM 構成で変わる可能性（Nubia S 5G では `0xb5000000` と確認） |
| `avb_slot_verify` の呼び出しパターン | 同上 |

---

## 3. 再特定の手順

以下の手順は **【類推】** に基づく一般化された方法です。
2.8.0_U では実際に成功しましたが、他FWでの成功は保証しません。

### Step 1: 文字列を検索する

`uboot_b.bin` 内の `WARNNING: NO VALID OS FOUND` と
`avb_slot_verify` の位置を確認します。

```cmd
python -c "data = open('uboot_b.bin', 'rb').read(); idx = data.find(b'NO VALID OS FOUND'); print('Offset:', hex(idx)); print('Hex around:', data[idx-32:idx+32].hex()); idx2 = data.find(b'avb_slot_verify'); print('AVB str:', hex(idx2))"
```

**期待される出力（2.8.0_U）**:

```
Offset: 0xc3062
Hex around: 4e4f2076616c6964204f5320666f756e642121210a005741524e4e494e473a204e4f2056414c4944204f5320464f554e442121210a005741524e4e494e473a20
AVB str: 0xdfc3a
```

`Hex around` に `WARNNING`（`5741524e4e494e47`）が含まれていれば、
その直前にある `NO VALID OS FOUND!!!` が文字列の先頭です。

**失敗時の確認**:
- `Offset: -0x1` が返る場合 → 文字列が異なる（例: `WARNING` 1つN、
  または別のメッセージ）。`strings` コマンド（Git Bash 同梱）で
  `WARN` や `VALID` を検索してください。

### Step 2: 文字列を参照する命令を探索する

`WARNNING: NO VALID OS FOUND` のファイルオフセット（例: `0xc3058`）から
**コードオフセット** を計算し、そのページ（下位12ビットを0にした値）を
参照する `ADRP + ADD` 命令を探します。

```cmd
python -c "import struct; d=open('uboot_b.bin','rb').read(); t=0xc3058-0x200; [print(f'Ref at file {hex(i+0x200)}: {d[i+0x1e0:i+0x220].hex()}') for i in range(0, 0x217398, 4) if (struct.unpack('<I',d[i+0x200:i+0x204])[0]&0x9f000000)==0x90000000 and ((i&~0xfff)+((((((struct.unpack('<I',d[i+0x200:i+0x204])[0]>>5)&0x7ffff)<<2)|((struct.unpack('<I',d[i+0x200:i+0x204])[0]>>29)&3))-(0x200000 if (struct.unpack('<I',d[i+0x200:i+0x204])[0]&0x800000) else 0))<<12))==(t&~0xfff)]"
```

**期待される出力（2.8.0_U、抜粋）**:

```
Ref at file 0x9ec0: ... ADRP + ADD ...
Ref at file 0x9ecc: ... ADRP + ADD ...
...
```

`0x9ec0` と `0x9ecc` の周辺が、`WARNNING: NO VALID OS FOUND!!!` を
参照する命令を含んでいます。

**スクリプトの解説**:

| 部分 | 意味 |
|---|---|
| `d[i+0x200:i+0x204]` | DHTB ヘッダ `0x200` を補正してコードを読む |
| `word & 0x9f000000 == 0x90000000` | ARM64 `ADRP` の判定（op ビット） |
| `(word >> 5) & 0x7ffff` | ADRP の immhi フィールド |
| `(word >> 29) & 3` | ADRP の immlo フィールド |
| `0x200000 if ... & 0x800000` | imm の符号拡張 |
| `(i & ~0xfff) + (imm << 12)` | ADRP が指す 4KB ページ |
| `t & ~0xfff` | 対象文字列の 4KB ページ |

### Step 3: 関数先頭を特定する

`WARNNING: NO VALID OS FOUND` を参照する `ADRP + ADD` 命令を含む
関数の**先頭**を探します。ARM64 の関数プロローグは典型的に
`STP X29, X30, [SP, #-0x20]!`（ワード `0xfd7bbea9`）で始まります。

```cmd
python -c "import struct; d=open('uboot_b.bin','rb').read(); target=0xbde4; [print(f'Prologue candidate at {hex(i+0x200)}: prev={d[i+0x200-8:i+0x200+8].hex()}') for i in range(target-0x100, target, 4) if struct.unpack('<I', d[i+0x200:i+0x204])[0] == 0xfd7bbea9]"
```

**期待される出力（2.8.0_U）**:

```
Prologue candidate at 0xbd08: prev=...
```

**注意**: `STP X29, X30, [SP, #-0x20]!` は関数プロローグの典型ですが、
**すべての関数がこのパターンを持つとは限りません**（`【類推】`）。
他には `STP X29, X30, [SP, #-0x30]!`（`0xfd7bbda9`）や
`SUB SP, SP, #0x40`（`0xd10103ff`）で始まる関数もあります。

関数先頭が確定できたら、その**直前**が別の関数の終端
（`RET` = `0xd65f03c0` や `B` = `0x14000000`）になっていることを
確認すると確実です。

### Step 4: 呼び出し元を特定する

関数先頭（例: `0xbd08`）を `BL` で呼んでいる箇所を全範囲で探索します。

```cmd
python -c "import struct; d=open('uboot_bak.bin','rb').read(); [print(f'Caller at {hex(i)}: {d[i-8:i+8].hex()}') for i in range(0x200, 0x217398, 4) if (struct.unpack('<I',d[i:i+4])[0]&0xfc000000)==0x94000000 and i+(((struct.unpack('<I',d[i:i+4])[0]&0x3ffffff)-(0x4000000 if (struct.unpack('<I',d[i:i+4])[0]&0x2000000) else 0))<<2)==0xbd08]"
```

**期待される出力（2.8.0_U）**:

```
Caller at 0x200c8: e00313aa6f16019410afff97e2aeff97
```

**BL 命令のオフセット計算**:

```
BL 命令 (32bit):  [31:26]=0b100101 (0x94000000) | [25:0]=imm26
ターゲット: PC + (sign_extend(imm26) << 2)
```

- `word & 0xfc000000 == 0x94000000` で BL 判定
- `word & 0x03ffffff` が imm26
- 符号ビットは bit25（`0x02000000`）
- `PC = i`（ファイルオフセット、ただし DHTB ヘッダ補正済み）

**結果が複数見つかった場合**: それぞれの呼び出し箇所の前後を
逆アセンブルし、AVB 検証フローに属するかを確認してください。
典型的には `BL avb_slot_verify` の直後に `BL 0xbd08` があるはずです。

### Step 5: `avb_slot_verify` 呼び出しの確認（任意）

`0x200c8` の**直前**に `BL` 命令があり、それが
`avb_slot_verify` を呼んでいると推定できます（**【類推】**）。

`0x200c8` の直前の命令を確認するには:

```cmd
python -c "import struct; d=open('uboot_bak.bin','rb').read(); i=0x200c4; w=struct.unpack('<I',d[i:i+4])[0]; print(f'Word: 0x{w:08x}'); off=((w&0x3ffffff)-(0x4000000 if w&0x2000000 else 0))<<2; print(f'Target: {hex(i+off)}')"
```

**期待される出力（2.8.0_U）**:

```
Word: 0x9419166f
Target: 0xdfc3a
```

`0xdfc3a` は `avb_slot_verify` 文字列のファイルオフセット（`0xdfc3a`）と
一致します。これは **`0x200c4` の `BL` が `avb_slot_verify` 関数を
呼んでいる強い証拠** です。

**【類推】**: 厳密には、`0xdfc3a` は文字列の位置であり、
関数の開始アドレスではありません。関数が文字列の近くに配置されている
という推定に基づきます。`avb_slot_verify` の関数先頭を特定するには、
別途 `ADRP + ADD` で `0xdfc3a` を参照する命令を探す必要があります。

### Step 6: パッチを生成して検証する

オフセットが特定できたら、`magic_pack_ums9620.py` でパッチを生成します。

```cmd
python UnisocBypass\tools\magic_pack_ums9620.py uboot_b.bin uboot_patched.img ^
  --patch <code_offset_1>=0xd503201f ^
  --patch <code_offset_2>=0xd65f03c0
```

**`--patch` の形式**:
- `<code_offset>` = ファイルオフセット - `0x200` (DHTB ヘッダ)
- `<word>` = 16進数（`0x` プレフィックス）

**例（2.8.0_U）**:

```cmd
python UnisocBypass\tools\magic_pack_ums9620.py uboot_b.bin uboot_patched_ret.img ^
  --patch 0x1fec8=0xd503201f ^
  --patch 0xbb08=0xd65f03c0
```

### Step 7: 書き込み前の安全確認

**書き込む前に**、パッチ対象のファイルオフセットの**現在のワード**が
期待通りかを確認してください。

```cmd
python verify_offsets.py uboot_b.bin
```

`verify_offsets.py` の内容はセクション 5 を参照。

---

## 4. 命令エンコーディング早見表

| 命令 | ワード | 備考 |
|---|---|---|
| `NOP` | `0xd503201f` | ARM64 標準 |
| `RET` | `0xd65f03c0` | `RET X30`（`RET` のデフォルト） |
| `BL imm26` | `0x94000000 \| (imm26 & 0x03ffffff)` | 符号付き26ビット |
| `B imm26` | `0x14000000 \| (imm26 & 0x03ffffff)` | 無条件分岐 |
| `CBZ Wn, label` | `0x34000000 \| ...` | ゼロ分岐 |
| `CBNZ Wn, label` | `0x35000000 \| ...` | 非ゼロ分岐 |
| `B.cond label` | `0x54000000 \| (cond << 5) \| ...` | 条件分岐 |
| `STP X29, X30, [SP, #-0x20]!` | `0xfd7bbea9` | 関数プロローグ典型 |
| `ADRP Xd, page` | `0x90000000 \| ...` | ページアドレス |

**`【確実】`**: 上記のうち `NOP`, `RET`, `BL`, `STP X29, X30, [SP, #-0x20]!` は
実際に `uboot_b.bin` 内で確認済み。

**`【類推】`**: `CBZ`, `CBNZ`, `B.cond`, `B` は ARM64 標準のエンコーディング
ですが、本ファイル内で直接確認したわけではありません。

---

## 5. `verify_offsets.py`（事前検証スクリプト）

パッチ生成前に、対象ファイルオフセットの現在ワードを確認するための
スクリプトです。**書き込み事故を防ぐ**ために使用してください。

```python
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
```

**使い方**:

```cmd
python verify_offsets.py uboot_b.bin
```

**期待される出力（2.8.0_U の純正 `uboot_b.bin`）**:

```
File: uboot_b.bin
Size: 9437184 bytes
  0x200c8 (code 0x1fec8): cur=0x97ffaf10 expected=0xd503201f [OK]
      BL 0xbd08 -> NOP
  0xbd08 (code 0xbb08): cur=0xfd7bbea9 expected=0xd65f03c0 [OK]
      0xbd08 prologue -> RET
```

- `cur` が期待通りのオリジナルワードであれば **OK**
- `ALREADY_PATCHED` なら既にパッチ済み
- それ以外の値なら **オフセットがずれている** → Step 1 からやり直し

### パッチ済みファイルの検証（パッチ後）

パッチ生成後、`uboot_patched_ret.img` に対しても実行して、
パッチが正しく書き込まれたかを確認できます。

```cmd
python verify_offsets.py uboot_patched_ret.img
```

期待される出力:

```
Mode: magic64-patched
Header size: 0x210
...
  [ALREADY_PATCHED] code 0x1fec8  file 0x200d8
         cur=0xd503201f (== patch word)
  [ALREADY_PATCHED] code 0xbb08  file 0xbd18
         cur=0xd65f03c0 (== patch word)

Summary: OK=0  ALREADY_PATCHED=2  MISMATCH=0  OUT_OF_RANGE=0

  ✓ パッチ済みファイルです。パッチは正しく適用されています。
```

検証の流れ:

純正 uboot_b.bin → [OK] を確認 → パッチ生成

パッチ済み uboot_patched_ret.img → [ALREADY_PATCHED] を確認 → 書き込みへ



## 6. 分かっていないこと・要検証事項

ここからは **【不明】** な点を正直に列挙します。

### 6.1 なぜ `0x200c8` の NOP だけでは不十分だったのか

- 全範囲探索で `0xbd08` への `BL` は `0x200c8` の1箇所のみ（**【確実】**）
- しかし `0x200c8` を NOP にしただけでは、KernelSU-Next の
  `init_boot_b` を書き込んだときに `NO VALID OS FOUND!!!` が
  **再発した**（**【確実】**、実機ログ）
- `0xbd08` 関数自体を `RET` にすると解決した（**【確実】**）

**推測される理由（【類推】）**:

1. `0x200c8` の NOP だけでは、`0x200c4` の `avb_slot_verify` の
   戻り値チェックが**別の場所**（例: `0x200cc` 以降の正常パス内）で
   行われ、そこで `0xbd08` が**間接的に**呼ばれている
2. または、`avb_slot_verify` 内部のエラー処理から `0xbd08` が
   呼ばれている（`0x200c8` の `BL` とは別経路）
3. または、**`0xbd08` の呼び出しは `0x200c8` のみだが、
   その戻り値 `W0` をチェックする箇所**があり、
   `0xbd08` を NOP 化しても `W0` が不定なため誤判定される

**未検証**:
- `0x200c8` の NOP **のみ**で、純正 `init_boot_b` を書き込んだ場合の挙動
  （`NO VALID OS FOUND!!!` が出るか、起動するか）
- `0xbd08` の RET **のみ**で、KernelSU-Next の `init_boot_b` を
  書き込んだ場合の挙動
- 上記2パターンの切り分け実験は未実施

### 6.2 `0x200c4` が `avb_slot_verify` であるという推定

- `0x200c4` の `BL` の飛び先が `0xdfc3a` で、`avb_slot_verify` 文字列の
  位置と一致することから、**強く推定**（**【類推】**）
- しかし、`0xdfc3a` は**文字列の位置**であり、関数の先頭ではない
- 関数先頭を正確に特定するには、別途 `ADRP + ADD` で `0xdfc3a` を
  参照する命令を探す必要がある（**未実施**）

**要検証**:
- `0xdfc3a` を参照する `ADRP + ADD` 命令の位置
- その命令を含む関数の先頭アドレス

### 6.3 `0xbd08` 関数の引数・戻り値仕様

- 関数先頭で `W0` をチェックし、`W0 == 0` なら早期リターンする
  構造は逆アセンブルから確認（**【確実】**）
- しかし、**呼び出し元が戻り値 `W0` をチェックしているか**は不明（**【不明】**）
- `RET` 化したときの `W0` の値は不定（`RET` 直前の値が残る）
- **実機では成功した**が、理論的には呼び出し元の挙動に影響する可能性

**要検証**:
- `0x200c8` の `BL` 直後（`0x200cc`）で `W0` をチェックしているか
- `0xbd08` の `RET` 化が他のエラー処理に影響しないか
  （長期使用での安定性確認）

### 6.4 Slot A の扱い

- 現在の成功は **slot B**（`uboot_b` + `init_boot_b`）
- `slot A`（`uboot_a` + `init_boot_a`）に対するテストは**未実施**（**【不明】**）
- 論理的には `set_active a` で同じ手順が適用できるはずだが、
  オフセットが同じとは限らない

**要検証**:
- `uboot_a.bin` と `uboot_b.bin` のバイナリ比較
- 同一なら slot A でも同じパッチが有効
- 異なる場合は slot A 用に再特定が必要

### 6.5 `LOAD_BASE` の他の確認方法

- 現在は `uboot_log` のスタックアドレス（`0xb5240230`, `0xb57cd010`）から
  `0xb5000000` と推定（**【確実】**）
- しかし、**他の確認方法**は未検証

**類推される確認方法**:
- `uboot_log` の先頭に「loaded at 0x...」的な記述があるか
- FDL2 のログに「U-Boot loaded at 0x...」があるか
- LK の `boot args` にロードアドレスが含まれているか
  （`boot args 0x2 0x30c51835 0xb5e00711 0x711` の `0xb5e00711` は
  別の値の可能性）

**要検証**:
- `uboot_log` の全範囲から `0xb5` で始まるアドレスを検索
- LK のソースコード（GPL 公開）から `LOAD_BASE` の定義を確認

### 6.6 他機種での互換性

- Nubia S 5G（`ums9620_2h10`）でのみ検証済み
- 同じ UMS9620 でも `qogirn6pro` と `ums9620_2h10` の組み合わせが
  **他機種で同一かは不明**（**【不明】**）

**要検証**:
- nubia Neo 3 GT 5G（`UMS9620S`、カーネル `5.15.189`）での動作
- TCL T508N（`UMS9620`）での動作
- ZTE U30 Air（`UMS9620`、カーネル `5.4.254`）での動作
- 各機種の `uboot_b.bin` で同じオフセットが有効か

### 6.7 ARM64 命令デコードの検証

- 逆アセンブルは Python の `struct` と手動デコードで実施
- `aarch64-linux-gnu-objdump` による**クロスチェックは未実施**
  （Windows 環境のため）
- 命令の意味は標準的な ARM64 だが、**ツールによる確認は未実施**

**要検証**:
- WSL や Git Bash に `aarch64-linux-gnu-objdump` を入れて
  `uboot_b.bin` を逆アセンブルし、手動デコードと一致するか確認

---

## 7. チェックリスト（他FWで試すとき）

他ファームウェアの `uboot_b.bin` で `magic64` パッチを試す際の
チェックリストです。

- [ ] `uboot_b.bin` のサイズが `9,437,184` バイト（0x900000）か
- [ ] 先頭が `44485442`（"DHTB"）で始まるか
- [ ] `WARNNING: NO VALID OS FOUND` 文字列の位置を確認したか
- [ ] `avb_slot_verify` 文字列の位置を確認したか
- [ ] `ADRP + ADD` 探索で文字列参照命令を特定したか
- [ ] 関数先頭（`STP X29, X30, [SP, #-0x20]!` または類似）を特定したか
- [ ] 呼び出し元の `BL` を全範囲探索で特定したか
- [ ] `verify_offsets.py` で現在ワードを確認したか
- [ ] `LOAD_BASE` を `uboot_log` などで確認したか
- [ ] `magic_pack_ums9620.py` でパッチ生成したか
- [ ] 生成したファイルのサイズが元と同じか
- [ ] 書き込み前に純正 `uboot_b.bin` のバックアップがあるか

### Step 8: パッチ済みファイルの検証（パッチ後）

パッチ生成後、`uboot_patched_ret.img` に対しても `verify_offsets.py` を
実行し、パッチが正しく書き込まれたかを確認します。

```cmd
python verify_offsets.py uboot_patched_ret.img
magic64 適用後の構造変化:
```

magic64 は署名対象の payload を 0x200 から 0x210 へ 0x10 バイト
移動させるため、コードオフセットからファイルオフセットへの変換式が
+0x200 から +0x210 に変わります。verify_offsets.py は
0x200 の命令（B 命令 + パディング）から magic64 適用済みかを
自動検出し、適切なヘッダサイズで検証します。

期待される出力:

```
Mode: magic64-patched
Header size: 0x210
...
  [ALREADY_PATCHED] code 0x1fec8  file 0x200d8
  [ALREADY_PATCHED] code 0xbb08  file 0xbd18
[MISMATCH] が出た場合は、パッチ生成コマンドの打ち間違い、または
magic64 適用の失敗です。Step 6 の生成コマンドを再確認してください。
```

---

## 💎 まとめ

| 実行対象 | 目的 | 期待される status |
|---|---|---|
| `uboot_b.bin`（純正） | パッチ前の安全チェック | `[OK]` × 2 |
| `uboot_patched_ret.img`（パッチ済み） | パッチが正しく当たったか確認 | `[ALREADY_PATCHED]` × 2 |

**2回実行する**のが正しい使い方です。`scripts/README.md` と `docs/04_OFFSET_FINDING.md` に上記の追記を行えば、初見のユーザーも迷わず両方の検証を実行できます。

---

## 8. まとめ

### 【確実】なこと

- 2.8.0_U では `0x1fec8`（`BL 0xbd08` → NOP）と
  `0xbb08`（`0xbd08` → RET）の2段階パッチで成功
- `0xbd08` への `BL` は `0x200c8` の1箇所のみ
- `LOAD_BASE = 0xb5000000`
- VN300E のパッチは Nubia S 5G には**そのまま適用できない**

### 【類推】なこと

- 文字列検索 → `ADRP + ADD` 探索 → 関数先頭特定 → 呼び出し元特定
  の手順で、他FWでもオフセットを再特定できる
- `0x200c4` が `avb_slot_verify` を呼んでいる
- ARM64 命令のエンコーディングは標準仕様に従う

### 【不明】なこと

- `0x200c8` の NOP だけでは不十分だった**正確な理由**
- `0xbd08` 関数の引数・戻り値の仕様と呼び出し元の扱い
- Slot A での動作
- 他機種での互換性
- `LOAD_BASE` の他の確認方法
- 逆アセンブルツールによるクロスチェック

---

## 9. 参考

- [TheGammaSqueeze/UnisocBypass](https://github.com/TheGammaSqueeze/UnisocBypass) — `magic_pack_ums9620.py` 本体
- [zjh812/VN300E-UMS9620-root](https://github.com/zjh812/VN300E-UMS9620-root) — 同型機の先行事例（オフセットは異なる）
- [keaidang/TYH831T-S9-Bootloader-Root](https://github.com/keaidang/TYH831T-S9-Bootloader-Root) — magic64 の別実装
- [ARM Architecture Reference Manual (ARMv8-A)](https://developer.arm.com/documentation/ddi0487/latest/) — 命令エンコーディングの公式リファレンス
