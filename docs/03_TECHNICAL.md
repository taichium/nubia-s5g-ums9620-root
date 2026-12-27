# Technical Deep Dive — なぜこの方法が効くのか

Nubia S 5G (A403ZT / メーカー型番 Z6701S / Unisoc UMS9620) の起動チェーンと、
`magic64` + `KernelSU-Next` がなぜ成功するのかを、実際の逆アセンブル結果と
ログに基づいて解説します。

---

## 0. オフセット表記について（最初に必ず読んでください）

本ドキュメントでは、2種類のオフセットを扱います。混同を防ぐため、
常に **「コードオフセット」「ファイルオフセット」** を明示します。

| 用語 | 定義 | 使う場面 |
|---|---|---|
| **コードオフセット** | DHTB ヘッダ `0x200` を除いた、payload 内の相対位置 | `magic_pack_ums9620.py --patch` の引数 |
| **ファイルオフセット** | `uboot_b.bin` 先頭からの絶対位置 | `verify_offsets.py`、逆アセンブル、ログ解析 |
| **ランタイムアドレス** | `LOAD_BASE + コードオフセット` | 実行時メモリ上の位置 |

**換算式**:

```
ファイルオフセット = コードオフセット + 0x200 (DHTB ヘッダ)
ランタイムアドレス = 0xb5000000 + コードオフセット
```

**例**（関数先頭の位置）:

| 表現 | 値 |
|---|---|
| コードオフセット | `0xbb08` ← **`--patch` に渡す値** |
| ファイルオフセット | `0xbd08` ← 逆アセンブル・ログ上の位置 |
| ランタイムアドレス | `0xb500bb08` |

「0xbb08 RET」と「0xbd08 RET」は**同じ場所を指します**。
前者はコードオフセット、後者はファイルオフセットです。

---

## 1. 端末の基本情報

| 項目 | 値 | 区分 | 出典 |
|---|---|---|---|
| 機種 | Nubia S 5G | — | — |
| 型番（キャリア） | A403ZT | — | Y!mobile 版 |
| 型番（メーカー） | Z6701S | — | ZTE / Nubia 内部型番 |
| SoC | Unisoc UMS9620（市販名: **Unisoc T760**） | — | — |
| LK platform | `qogirn6pro` | 【確実】 | `uboot_log` |
| LK target | `ums9620_2h10` | 【確実】 | `uboot_log` |
| DRAM | `0xfffff000` (~4GB) | 【確実】 | `uboot_log` |
| Android | 15 | 【確実】 | `init_boot` props |
| カーネル | `5.15.178-android13-8` | 【確実】 | `uname -r` |
| ファームウェア | `2.8.0_U` | 【確実】 | — |
| **アクティブスロット** | **slot B**（`Device is using slot b`） | 【確実】 | `spd_dump` ログ |
| U-Boot load base | `0xb5000000` | 【確実】 | `uboot_log` のスタックアドレス |
| DHTB ヘッダサイズ | `0x200` (512 bytes) | 【確実】 | 先頭 `44485442` |
| U-Boot パーティションサイズ | `0x900000` (9,437,184 bytes) | 【確実】 | `dir` 結果 |
| 有効コードサイズ | `0x217398` (2,192,280 bytes) | 【確実】 | `chsize` の出力 |

**U-Boot load base の根拠**: `uboot_log` に以下の記述があり、
LK のスタックが `0xb5...` にあることが確認できます。

```
arch_context_switch: cpu 0, old 0xb5240230 (idle 0, pri 0, flags 0x11),
                              new 0xb57cd010 (bootstrap2, pri 16, flags 0x7)
boot args 0x2 0x30c51835 0xb5e00711 0x711
```

`0xb5240230` / `0xb57cd010` は LK のスレッドスタックポインタ。
`magic_pack_ums9620.py` のデフォルト `--load-base 0xb5000000` と整合します。

---

## 2. 起動チェーンの全体像

UMS9620 の起動は以下の順で進みます。

```
BootROM (SPRD3)
  │  ← ハードウェア ROM。CVE-2022-38694 の影響を受ける
  ▼
SPL (splloader / 256KB)
  │  ← DHTB ヘッダの RSA 署名で U-Boot を検証
  ▼
U-Boot (uboot_b / 9MB)
  │  ← AVB で vbmeta / boot / init_boot を検証
  ▼
Linux Kernel (boot_b)
  │
  ▼
Android (init_boot_b の init → first_stage_init)
```

### 各段階の検証

| 段階 | 検証対象 | 方式 | バイパス方法 |
|---|---|---|---|
| **BootROM** | SPL / FDL1 | 署名検証 | **CVE-2022-38694** (`exec_addr`) |
| **SPL** | U-Boot payload | RSA 署名 (DHTB) | **magic64**（署名保持 + 実行時パッチ） |
| **U-Boot** | vbmeta / boot / init_boot | AVB (`avb_slot_verify`) | **`0xbd08` 関数無効化** |
| **Linux kernel** | dm-verity | ハッシュツリー | AVB が通れば通常は検証される |

**重要**: 各段階は独立した検証を持ちます。**上流を突破しても下流で弾かれる**ため、
これまでの試行錯誤では「U-Boot の AVB は通ったが `init_boot` で弾かれる」
といった現象が起きていました。

---

## 3. U-Boot の AVB 検証内部

### 3.1 `uboot_b.bin` の構造

```
0x00000  DHTB ヘッダ (0x200 バイト)
         └─ 先頭 "DHTB" (0x44485442)
         └─ mImgSize = 有効ペイロードサイズ
         └─ RSA 署名、証明書チェーン
0x00200  コード本体 (AArch64)
         ...
0x217398 有効コード終端（uboot_bak.bin のサイズ = 2,192,280 バイト）
         ...
         AVB フッター + パディング
0x900000 パーティション終端 (9,437,184 バイト)
```

### 3.2 重要な文字列の位置

| 文字列 | ファイルオフセット | コードオフセット |
|---|---|---|
| `WARNNING: NO VALID OS FOUND!!!` | `0xc3058` | `0xc2e58` |
| `NO VALID OS FOUND!!!` | `0xc3062` | `0xc2e62` |
| `avb_slot_verify` | `0xdfc3a` | `0xdfa3a` |

**`WARNNING` の綴りに注意**: 実際の文字列は **N が2つ**（`WARNNING`）。
画面表示では左端が見切れて `NO VALID OS FOUND!!!` だけが見えていました。
ログ解析時は `WARNNING` で検索する必要があります。

### 3.3 AVB 検証の呼び出しフロー

`uboot_b.bin` のファイルオフセット `0x200c4` 付近の逆アセンブル結果:

| ファイルオフセット | コードオフセット | 命令ワード (LE) | 逆アセンブル |
|---|---|---|---|
| `0x200c4` | `0x1fec4` | `0x9401166f` | `BL`（別関数へ） |
| `0x200c8` | `0x1fec8` | `0x97ffaf10` | **`BL 0xbd08`**（警告関数呼び出し） |
| `0x200cc` | `0x1fecc` | `0x97ffeae2` | `BL`（正常起動パス） |

**`BL 0xbd08` の検証**:

```
word = 0x97ffaf10
BL encoding: bits[31:26] = 0b100101 (0x25) ✓
imm26 = 0x97ffaf10 & 0x03ffffff = 0x03ffaf10
bit 25 (0x02000000) がセット → 負のオフセット
signed imm26 = 0x03ffaf10 - 0x04000000 = -0x0050f0
offset = -0x0050f0 << 2 = -0x143c0
target = 0x200c8 + (-0x143c0) = 0xbd08 ✓
```

### 3.4 警告・停止関数（ファイルオフセット `0xbd08`）の構造

ファイルオフセット `0xbd08`（コードオフセット `0xbb08`）を先頭とする関数の
逆アセンブル結果です。命令ワードは **little-endian の 32bit 値**で、
ARM64 の命令エンコーディングと一致します。

```
0xbd08:  0xa9be7bfd   STP X29, X30, [SP, #-0x20]!   ← 関数プロローグ
...
0xbdd8:  0xd65f03c0   RET                            ← 早期リターン経路
0xbddc:  0xf00005a0   ADRP X0, ...                   ← ログ文字列のページ
0xbde0:  0x9138e000   ADD X0, X0, #0xe38             ← ログ文字列
0xbde4:  0x9400ab5a   BL printf                      ← ログ出力（推定）
0xbde8:  0xf00005a0   ADRP X0, ...                   ← WARNNING文字列のページ
0xbdec:  0x91396000   ADD X0, X0, #0xe58             ← WARNNING文字列
0xbdf0:  0x940203ab   BL ...                         ← 画面表示（関数名未特定）
0xbdf4:  0x52802580   MOV W0, #0x12c                 ← 300ms
0xbdf8:  0x97fffec5   BL mdelay                      ← 待機（関数名は推定）
0xbdfc:  0x52800000   MOV W0, #0                       
0xbe00:  0x9401cef9   BL do_poweroff                 ← 電源オフ（関数名は推定）
```

**【確実】**: 上記のうち `BL`、`MOV`、`ADRP/ADD`、`STP`、`RET` の位置と
オペランドは逆アセンブル結果（hex ダンプ）から確認済み。

**【類推】**: `printf`, `mdelay`, `do_poweroff` という**関数名は推測**です。
シンボル情報がないため、Linux カーネルの一般的な関数名から推定しています。
実際の関数名は不明ですが、**動作（文字列出力・待機・電源オフ）は
文字列と命令列から確実**です。

**関数の動作**:

1. 引数 `W0`（`avb_slot_verify` の戻り値）をチェック
2. `W0 == 0` なら `0xbdd8` の `RET` で**早期リターン**（正常起動へ）
3. `W0 != 0` ならエラーコードに応じて分岐
4. `WARNNING: NO VALID OS FOUND!!!` を画面・UART に表示
5. `mdelay(300)` で 300ms 待機
6. `do_poweroff()` で電源オフ（= 端末停止）

### 3.5 パッチ対象の整理（コード／ファイル両表記）

| パッチ | コードオフセット | ファイルオフセット | ランタイムアドレス | 元のワード | パッチワード |
|---|---|---|---|---|---|
| `BL 0xbd08` → NOP | **`0x1fec8`** | `0x200c8` | `0xb501fec8` | `0x97ffaf10` | `0xd503201f` |
| `0xbd08` 先頭 → RET | **`0xbb08`** | `0xbd08` | `0xb500bb08` | `0xa9be7bfd` | `0xd65f03c0` |

**コマンド例**:

```cmd
python UnisocBypass\tools\magic_pack_ums9620.py uboot_b.bin uboot_patched_ret.img ^
  --patch 0x1fec8=0xd503201f ^
  --patch 0xbb08=0xd65f03c0
```

`--patch` に渡すのは**コードオフセット**です。

### 3.6 なぜ 2段階パッチが必要か

**`0x1fec8` の NOP だけでは不十分**だった理由:

1. `0x1fec8`（ファイル `0x200c8`）の `BL 0xbd08` を NOP にしても、
   KernelSU-Next の `init_boot_b` を書き込んだときに
   `NO VALID OS FOUND!!!` が**再発した**（実機ログ）
2. `0xbd08` 関数を**直接呼び出している箇所は `0x200c8` の1箇所だけ**だったが、
   全範囲探索（`0x200`〜`0x217398`）で見つかったのもこの1箇所のみ
3. それでも `0xbd08` の先頭を `RET` にすると解決した

**推測される理由（【類推】）**:

- `avb_slot_verify` の内部、あるいは `0x200cc` 以降の正常起動パスの中で、
  **別の経路から `0xbd08` が間接的に呼ばれている**可能性
- または、`0x1fec8` の NOP だけでは `0x200c4` の `BL avb_slot_verify` の
  戻り値チェックが別の場所で行われている可能性

`0xbd08` 関数自体を `RET` にすることで、**どの経路から呼ばれても
即座に戻る**ようになり、警告・停止処理が完全に無効化されます。

---

## 4. magic64 の仕組み

### 4.1 なぜ通常のパッチではダメなのか

SPL は U-Boot の **ペイロード部分**（DHTB ヘッダを除くコード本体）を
RSA 署名で検証します。`uboot_b.bin` を1バイトでも改変すると、
SPL が「署名不一致」と判定して起動を停止します。

これが、`magiskboot` で `uboot_b` を再パックして失敗した理由です。
`magic64` は、**署名対象のペイロードを1バイトも変更せずに**、
実行時に命令を書き換えることでこの問題を回避します。

### 4.2 magic64 が生成するレイアウト

`magic_pack_ums9620.py` のヘルプ出力より:

```
0x000  sys_img_header (DHTB, 0x200)   mImgSize += 0x100
0x200  jump code (0x10)               B -> shellcode
0x210  payload (mImgSize bytes)       UNCHANGED (RSA stays valid)
...    shellcode (0x70) + patch_data + pad   (0xF0 total)
...    sprdsignedimageheader footer (0x60)   payload_offset=0x210, cert_offset+=0x100
...    cert / priv / dbg data
then truncated back to the original partition size (drops only zero padding)
```

**元の構造**:

```
0x000  DHTB ヘッダ (0x200)
0x200  payload (mImgSize bytes)  ← 署名対象
0x200+mImgSize  AVB フッター等
```

**magic64 適用後**:

```
0x000  DHTB ヘッダ (0x200)       mImgSize + 0x100
0x200  ジャンプコード (0x10)     B -> shellcode
0x210  payload (mImgSize bytes)  ← 元のペイロードと完全一致（署名対象）
0x210+mImgSize  shellcode (0x70) + patch_data + pad (0xF0)
       ↓
       フッター (0x60)          payload_offset=0x210, cert_offset += 0x100
       cert / priv / dbg
```

**ポイント**:

1. **ペイロード（`0x210`〜`0x210+mImgSize`）は元のバイト列と完全一致**
   → SPL の RSA 検証が通る
2. `mImgSize` を `+0x100` してフッターの `payload_offset` を `0x210` に変更
   → SPL は新しい位置のペイロードを読みに行く
3. `cert_offset` も `+0x100` して署名位置を調整
4. 元のパーティションサイズに切り詰め（末尾のゼロパディングを削除）

### 4.3 実行時のフロー

```
SPL が起動
  │
  │ 1. DHTB ヘッダを読む
  │ 2. payload_offset=0x210 から mImgSize バイトを読み込む
  │ 3. RSA 署名検証 → **成功**（ペイロードは純正と同一）
  │ 4. エントリーポイント（0x200 のジャンプコード）へ
  ▼
ジャンプコード (0x200, 0x10 バイト)
  │
  │ B shellcode
  ▼
シェルコード (0x70 バイト)
  │
  │ 1. payload を 0x210 から元の位置 0x200 へコピー
  │    （元の U-Boot が想定する配置に戻す）
  │ 2. パッチテーブルを読み、対象アドレスへパッチワードを書き込む
  │    - 0xb5000000 + 0x1fec8 → 0xd503201f (NOP)
  │    - 0xb5000000 + 0xbb08  → 0xd65f03c0 (RET)
  │ 3. 本来の _start へジャンプ
  ▼
本来の U-Boot コード（パッチ適用済み）
  │
  │ AVB 検証が走るが、0xbd08 が RET になっているため
  │ 検証エラーでも警告・停止しない
  ▼
Linux カーネル起動
```

### 4.4 パッチテーブルの形式

`magic_pack_ums9620.py` に渡した `--patch` は、以下のように変換されます。

| 入力 | コードオフセット | ランタイムアドレス | パッチワード | 命令 |
|---|---|---|---|---|
| `--patch 0x1fec8=0xd503201f` | `0x1fec8` | `0xb501fec8` | `0xd503201f` | NOP |
| `--patch 0xbb08=0xd65f03c0` | `0xbb08` | `0xb500bb08` | `0xd65f03c0` | RET |

**オフセットの関係**:

```
ファイルオフセット = コードオフセット + 0x200 (DHTB ヘッダ)
ランタイムアドレス = LOAD_BASE + コードオフセット
```

- コード `0x1fec8` → ファイル `0x200c8` → ランタイム `0xb501fec8`
- コード `0xbb08` → ファイル `0xbd08` → ランタイム `0xb500bb08`

### 4.5 署名が壊れない理由のまとめ

| 検証者 | 検証対象 | magic64 後の状態 | 結果 |
|---|---|---|---|
| SPL | payload (0x210〜) | 純正と完全一致 | ✅ 通過 |
| SPL | mImgSize | +0x100 されている | ✅ 新しい値で検証 |
| SPL | cert_offset | +0x100 されている | ✅ 正しい位置に署名あり |
| 実行時 | メモリ上のコード | シェルコードが書き換え | 警告関数が無効化 |

---

## 5. なぜ他の方法が失敗したか

これまで試した全パターンと、その失敗理由の比較です。

### 5.1 試行錯誤の全記録

| # | 試した方法 | 対象 | 結果 | 失敗理由 |
|---|---|---|---|---|
| 1 | Magisk パッチ | `init_boot_b` | `NO VALID OS FOUND!!!` | Magisk が boot ヘッダを変更 → ZTE Bootloader が拒否 |
| 2 | APatch パッチ | `boot_b` | `NO VALID OS FOUND!!!` | 同上 |
| 3 | KernelSU-Next LKM 単体 | `init_boot_b` | `NO VALID OS FOUND!!!` | `init_boot` の完全性検証で弾かれる |
| 4 | `vbmeta_patched.img` (`--flags 2` + チェーン保持) | `vbmeta_b` | `NO VALID OS FOUND!!!` | ZTE 独自の署名検証。`vbmeta` 改変が検知される |
| 5 | `vbmeta_empty.img` (`--flags 2`、チェーンなし) | `vbmeta_b` | Nubia ロゴ → 1分後再起動ループ | AVB 検証は通るが、`init` が `super` をマウントできず |
| 6 | `vbmeta_patched.img` (正規署名 + チェーン保持) | `vbmeta_b` | 1分後再起動ループ | 同上 |
| 7 | `magiskboot` で `uboot_b` 再パック | `uboot_b` | 起動不能 | SPL の RSA 署名検証で弾かれる |
| 8 | `magiskboot` で `init_boot_b` 再パック | `init_boot_b` | `NO VALID OS FOUND!!!` | ZTE Bootloader が要求するヘッダ構造が崩れる |
| 9 | `kernelsu.ko` を公式版に差し替え | `init_boot_b` | `NO VALID OS FOUND!!!` | 同上（ramdisk 再パックで構造が変わる） |
| 10 | **magic64 + KernelSU-Next** | `uboot_b` + `init_boot_b` | **成功** | — |

### 5.2 vbmeta パッチが失敗した理由

`vbmeta_b.bin` の `avbtool info_image` 解析結果:

```
Algorithm: SHA256_RSA4096
Rollback Index: 0
Flags: 0
Rollback Index Location: 0
Public key (sha1): 49d9179a9d60f8bb7f748832db46c8e35866a159
Descriptors:
  Chain Partition: boot, init_boot, dtbo, vendor_boot,
                   vbmeta_system, vbmeta_vendor, vbmeta_system_ext,
                   vbmeta_product, vbmeta_odm, nr_modem, nr_phy,
                   l_agdsp, pm_sys
```

- `vbmeta_b` は **SHA256_RSA4096** で署名され、公開鍵は `49d9179a...`
- チェーンパーティションとして `init_boot` や `boot` を検証する構造
- `--flags 2` で検証を無効化しても、**ZTE の Bootloader が独自に
  `vbmeta_b` の署名を検証している**（公開鍵がハードコードされている可能性）

そのため、`vbmeta_b` を改変すると `NO VALID OS FOUND!!!` が発生します。

一方、`vbmeta_empty.img`（チェーンなし）は Bootloader を通過しますが、
Android 側の `first_stage_init` が `super` / `vendor` のマウント情報を
見つけられず、1分後にタイムアウト再起動します。

### 5.3 magiskboot 再パックが失敗した理由

`init_boot` イメージの構造:

```
HEADER_VER      [4]
KERNEL_SZ       [0]             ← init_boot はカーネル本体を持たない
RAMDISK_SZ      [3127145]
PAGESIZE        [4096]
CMDLINE         []
RAMDISK_FMT     [lz4_legacy]
VBMETA          （AVB フッター含む）
```

`magiskboot` で `unpack` / `repack` すると、**Android Boot Image v4 ヘッダの
メタデータ**（`os_version`, `header_version` 等）が再計算されます。
ZTE の Bootloader は、このヘッダの特定フィールドを検証しているため、
`magiskboot` の再パックで値が変わると `NO VALID OS FOUND!!!` になります。

KernelSU-Next マネージャーの `ksud` パッチャーは、この ZTE の
ヘッダ要求を満たす形式でイメージを再構築できるため、
`init_boot_b` のパッチ自体は Bootloader を通過します
（ただし、`init_boot` の完全性検証が別の層で行われるため、
magic64 パッチなしでは `NO VALID OS FOUND!!!` になります）。

---

## 6. KernelSU-Next LKM のロード

### 6.1 KernelSU-Next パッチ後の `init_boot_b` 構造

KernelSU-Next でパッチした `init_boot_b` の ramdisk の中身:

| ファイル | サイズ | 役割 |
|---|---|---|
| `init` | 603,072 | **ksuinit**（KernelSU-Next の init） |
| `init.real` | 3,507,072 | ZTE 純正の init（リネーム保存） |
| `kernelsu.ko` | 501,696 | KernelSU-Next の LKM モジュール |
| `ksu_config` | 9 | KernelSU-Next の設定 |
| `debug_ramdisk/`, `dev/`, `metadata/`, `mnt/`, `proc/`, `sys/`, `system/` | — | 標準的な ramdisk 構造 |

**ksuinit の役割**:

1. 起動時に `kernelsu.ko` をロード（`insmod` 相当）
2. LKM が正常にロードされたら `init.real` を exec
3. `init.real` が本来の Android 起動処理を実行

### 6.2 KMI の重要性

`kernelsu.ko` は **KMI（Kernel Module Interface）** に合致している必要があります。

| 項目 | 値 |
|---|---|
| カーネルバージョン | `5.15.178-android13-8` |
| 正しい KMI | **`android13-5.15`** |
| 誤った KMI | `android14-6.1`, `android15-6.6`, `susfs` パッチ入り |

**KMI を間違えると何が起きるか**:

- `android15-6.6` の `.ko` を `5.15.178` カーネルにロード → **カーネルパニック**
- `module_layout` の CRC 不一致 → モジュールロード拒否
- シンボル解決失敗 → ロード失敗（「未インストール」表示）

**`init_boot` の特殊性**:

`init_boot` には**カーネル本体が含まれない**（`KERNEL_SZ = 0`）ため、
KernelSU-Next マネージャーは KMI を自動検出できません。
**必ず手動で `android13-5.15` を選択**する必要があります。

### 6.3 GKI 2.0 とベンダーカスタマイズ

Nubia S 5G のカーネルは **GKI 2.0 の表記**（`android13-8`）を持ちますが、
ZTE がメーカー独自のシンボル改変を入れている可能性があります。

- **公式版 KernelSU の LKM**（`android13-5.15`）: KernelSU-Next より
  フックが少なく、互換性が高い可能性
- **KernelSU-Next の LKM**（`android13-5.15`）: v3.4.2 で検証済み

今回成功したのは **KernelSU-Next v3.4.2 の `android13-5.15` LKM** です。

---

## 7. オフセットの求め方（概要）

詳細は `docs/04_OFFSET_FINDING.md` を参照。ここでは流れのみ記載します。

### 7.1 文字列から関数を特定

1. `uboot_b.bin` 内の `WARNNING: NO VALID OS FOUND` を検索 → ファイル `0xc3058`
2. `avb_slot_verify` を検索 → ファイル `0xdfc3a`
3. ARM64 の `ADRP + ADD` 命令を探索し、上記文字列を参照する命令を特定
4. その命令を含む関数の**先頭**を特定 → ファイル `0xbd08`

### 7.2 呼び出し元の特定

1. ファイル `0xbd08` を `BL` で呼んでいる箇所を全範囲探索
   （`0x200`〜`0x217398`、4バイト境界）
2. `BL` 命令のエンコーディング: `0x94000000 | (imm26 << 2)`
3. `imm26` を符号付きで計算し、`0xbd08` に一致するものを抽出
4. 結果: **ファイル `0x200c8` の1箇所のみ**

### 7.3 DHTB ヘッダ補正

```
ファイルオフセット = コードオフセット + 0x200
```

ADRP 探索時は、ファイルオフセットから `0x200` を引いたコードオフセットで
計算する必要があります（`0xc3058` を参照する命令は `0x9e80` 付近にある）。

### 7.4 パッチワードの決定

| 対象 | ファイルオフセット | コードオフセット | 元のワード | パッチワード |
|---|---|---|---|---|
| `BL 0xbd08` (NOP化) | `0x200c8` | **`0x1fec8`** | `0x97ffaf10` | `0xd503201f` |
| `0xbd08` 先頭 (RET化) | `0xbd08` | **`0xbb08`** | `0xa9be7bfd` | `0xd65f03c0` |

**ARM64 命令のエンコーディング**:

- `NOP`: `0xd503201f`
- `RET`: `0xd65f03c0`
- `BL imm26`: `0x94000000 | (imm26 & 0x03ffffff)`
- `STP X29, X30, [SP, #-0x20]!`: `0xa9be7bfd`
- `CBZ / CBNZ / B.cond`: 各種

**注意**: 命令ワードは **little-endian の 32bit 値**です。
ファイル上のバイト列は逆順（`a9be7bfd` なら `fd 7b be a9`）になります。

---

## 8. 参考情報

### 8.1 FDL のアドレス

| 項目 | アドレス |
|---|---|
| `exec_addr`（CVE-2022-38694 バイパス） | `0x65012f48` |
| FDL1 ロード先 | `0x65000800` |
| FDL2 ロード先 | `0xb4fffe00` |
| BootROM バージョン | `SPRD3` |
| FDL1 バージョン | `Spreadtrum Boot Block version 1.1` |

### 8.2 パーティション構成（抜粋）

| # | パーティション | サイズ | 役割 |
|---|---|---|---|
| 0 | `splloader` | 256KB | SPL |
| 8 | `uboot_a` | 9MB | U-Boot (slot A) |
| 9 | `uboot_b` | 9MB | U-Boot (slot B) |
| 10 | `uboot_log` | 21MB | U-Boot ログ |
| 40 | `boot_a` | 64MB | boot (slot A) |
| 41 | `boot_b` | 64MB | boot (slot B) |
| 44 | `init_boot_a` | 8MB | init_boot (slot A) |
| 45 | `init_boot_b` | 8MB | init_boot (slot B) |
| 53 | `vbmeta_a` | 1MB | vbmeta (slot A) |
| 54 | `vbmeta_b` | 1MB | vbmeta (slot B) |
| 50 | `super` | 6368MB | system/vendor |
| 76 | `userdata` | 110966MB | ユーザーデータ |

**A/B スロット**: 現在アクティブは **slot B**（`Device is using slot b`）。
本ドキュメントの手順は**すべて slot B を前提**としています。

### 8.3 `uboot_log` から読み取れる情報

```
LK (0, restored from storage)
dram size fffff000
booting 3 cpus
platform: qogirn6pro
target:   ums9620_2h10
project:  ums9620_2h10
buildid:  2026-02-28-22:57:16_LOCAL
release:  user
...
chip id = 0x756d733936323000   ← "ums9620" の ASCII
VID = 0x1
```

- `buildid` が `LOCAL` なのは、純正ビルドだが内部向けリリースのため
- `release: user` はユーザービルド（非デバッグ）
- `chip id` は UMS9620 を ASCII で表現したもの

### 8.4 逆アセンブルに使ったツール

- Python の `struct` モジュールで機械語を直接解析
- ARM64 命令のエンコーディングは手動デコード
- `aarch64-linux-gnu-objdump` は使用せず（Windows 環境のため）
- `magiskboot`（Windows 版）で `init_boot` イメージの分解・再パックを検証

---

## 9. まとめ：技術的な鍵

1. **BootROM 層**: CVE-2022-38694 で SPL の署名検証をバイパス
2. **SPL 層**: magic64 で **RSA 署名を保持したまま**実行時パッチ
3. **U-Boot 層**: `0xbd08` 関数を RET 化して **AVB 停止ルーチンを完全無効化**
   - コードオフセット `0x1fec8`（ファイル `0x200c8`）→ NOP
   - コードオフセット `0xbb08`（ファイル `0xbd08`）→ RET
4. **Kernel 層**: KernelSU-Next の LKM（`android13-5.15`）を `init_boot_b` に適用
5. **AVB 層**: `vbmeta_b` は**純正のまま**（変更すると ZTE 独自検証で弾かれる）

この組み合わせにより、**ZTE の各層の検証を独立に突破**しつつ、
**SPL の RSA 署名検証は純正のまま**通過させることに成功しています。
```

---

## ⚠️ 関連ファイルの修正について

今回の `03_TECHNICAL.md` の書き直しに伴い、以下の**2ファイルにも同じ誤り**があることを確認しました。あわせて修正してください。

### 1. `scripts/verify_offsets.py` — `0xBB08` の期待値が誤り

```python
# 誤り
0xBB08: (
    0xFD7BBEA9,   # ← これは byte 列を逆順に読んだ値
    0xD65F03C0,
    "0xbd08 関数先頭 -> RET",
),

# 正しい（little-endian 32bit 値）
0xBB08: (
    0xA9BE7BFD,   # STP X29, X30, [SP, #-0x20]!
    0xD65F03C0,
    "0xbd08 関数先頭 -> RET",
),
```

`0xFD7BBEA9` はファイル上のバイト列 `fd 7b be a9` を**big-endian で読んだ値**で、ARM64 の命令エンコーディング（little-endian の 32bit 値 `0xA9BE7BFD`）とは異なります。`struct.unpack('<I', ...)` は little-endian で読むので、期待値は `0xA9BE7BFD` が正解です。

### 2. `docs/04_OFFSET_FINDING.md` — 同じ誤りが2箇所

- セクション 1.3 の表: `0xfd7bbea9` → **`0xa9be7bfd`**
- セクション 5 の `verify_offsets.py`: 上記と同じ修正

