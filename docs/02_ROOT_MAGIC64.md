# Root — magic64 + KernelSU-Next LKM

Nubia S 5G (Z6701S / UMS9620) を **magic64 方式でU-Bootにパッチ**し、
**KernelSU-Next の LKM** で Root を取得する手順です。

**検証済み環境**:

| 項目 | 値 |
|---|---|
| 機種 | Nubia S 5G (Z6701S) |
| SoC | Unisoc UMS9620 |
| Android | 15 |
| カーネル | `5.15.178-android13-8` |
| ファームウェア | `2.8.0_U` |
| U-Boot load base | `0xb5000000` |
| KernelSU-Next | `v3.4.2` (LKM / GKI2) |

---

## ⚠️ 作業前に必ず読んでください

- **`docs/01_BOOTLOADER_UNLOCK.md` が完了していること**が前提です。
  Bootloader がアンロック済みで、全パーティションのバックアップが取得済みである必要があります。
- **`vbmeta_b` は変更しません**。純正のまま使用します。
- **`init_boot_b` の再パックは行いません**。KernelSU-Next マネージャーが
  生成するパッチ済みイメージをそのまま書き込みます。
- ファームウェア `2.8.0_U` で検証済みです。**他バージョンではオフセットが
  ずれる可能性**があります（後述の「オフセット再検証」参照）。
- 自己責任でお願いします。

---

## 🧭 なぜこの方式なのか（これまでの失敗とその理由）

Nubia S 5G (UMS9620) は、ZTE の Bootloader が **`init_boot` の完全性検証**を
非常に厳格に行います。以下は実際に試して失敗した方法です。

| 試した方法 | 結果 | 失敗理由 |
|---|---|---|
| Magisk パッチ (`init_boot_b`) | `NO VALID OS FOUND!!!` | Magisk が boot ヘッダを変更 → ZTE Bootloader が拒否 |
| APatch パッチ (`boot_b`) | `NO VALID OS FOUND!!!` | 同上 |
| KernelSU-Next LKM 単体 (`init_boot_b`) | `NO VALID OS FOUND!!!` | `init_boot` の完全性検証で弾かれる |
| `vbmeta_patched.img` (`--flags 2` + チェーン保持) | `NO VALID OS FOUND!!!` | ZTE 独自の署名検証。`vbmeta` 改変が検知される |
| `vbmeta_empty.img` (`--flags 2`、チェーンなし) | Nubia ロゴ → 1分後再起動ループ | AVB 検証は通るが、`init` が `super` をマウントできず |
| `magiskboot` で `uboot_b` を再パック | 起動不能 | SPL の RSA 署名検証で弾かれる |
| `magiskboot` で `init_boot_b` を再パック | `NO VALID OS FOUND!!!` | ZTE Bootloader が要求するヘッダ構造が崩れる |
| `kernelsu.ko` を公式版に差し替え | `NO VALID OS FOUND!!!` | 同上（ramdisk 再パックで構造が変わる） |

**解決策**: **U-Boot 自体の AVB 停止ルーチンを無効化する**。
magic64 方式であれば、SPL の RSA 署名検証は純正のまま通過しつつ、
U-Boot の実行時動作だけを書き換えられます。

---

## 🛠️ 必要なもの

| ファイル | 入手元 | 備考 |
|---|---|---|
| `uboot_b.bin` | 自分自身の純正バックアップ (9,437,184 bytes) | `docs/01` で吸い出し済み |
| `init_boot_b.bin` | 同上 (8,388,608 bytes) | 同上 |
| `vbmeta_b.bin` | 同上 (1,048,576 bytes) | 変更しないが復旧用に |
| `magic_pack_ums9620.py` | [UnisocBypass](https://github.com/TheGammaSqueeze/UnisocBypass) の `tools/` | magic64 パッケージャー |
| KernelSU-Next マネージャー APK | [KernelSU-Next/KernelSU-Next](https://github.com/KernelSU-Next/KernelSU-Next) Releases | v3.4.2 で検証 |
| `spd_dump.exe` | `docs/01` で展開したもの | `exec_addr` 対応版 |
| `fdl1-dl.bin`, `fdl2-dl.bin` | 同上 | |

---

## 手順

### ステップ1: U-Boot のパッチ生成（magic64）

`C:\ums9620_ZTE_universal` で以下を実行します。

```cmd
python UnisocBypass\tools\magic_pack_ums9620.py uboot_b.bin uboot_patched_ret.img ^
  --patch 0x1fec8=0xd503201f ^
  --patch 0xbb08=0xd65f03c0
```

**オプションの意味**:

| オプション | 意味 |
|---|---|
| `uboot_b.bin` | 入力: 自分自身の純正 U-Boot |
| `uboot_patched_ret.img` | 出力ファイル名 |
| `--patch 0x1fec8=0xd503201f` | ファイルオフセット `0x200c8` の `BL 0xbd08` → **NOP** |
| `--patch 0xbb08=0xd65f03c0` | ファイルオフセット `0xbd08` の関数先頭 → **RET** |
| `--load-base` (省略時 `0xb5000000`) | U-Boot のロードアドレス（`uboot_log` から確認済み） |

成功すると以下のような出力が出ます。

```
load base: 0xb5000000
  patch @ code 0x1fec8 (runtime 0xb501fec8) = 0xd503201f
  patch @ code 0xbb08 (runtime 0xb500bb08) = 0xd65f03c0
wrote uboot_patched_ret.img (9437184 bytes, == partition size)
```

**⚠️ オフセットは「payload 内のコードオフセット」** です。
ファイルオフセットから DHTB ヘッダの `0x200` を引いた値になります。

| ファイルオフセット | コードオフセット | 用途 |
|---|---|---|
| `0x200c8` | `0x1fec8` | `BL 0xbd08` (警告関数呼び出し) |
| `0xbd08` | `0xbb08` | 警告関数の先頭 |

### ステップ2: KernelSU-Next で `init_boot_b` をパッチ

1. **純正 `init_boot_b.bin`** を端末の `Download` フォルダにコピーします。
2. **KernelSU-Next マネージャー APK** を端末にインストールします。
   - ⚠️ 事前に **APatch や公式 KernelSU はアンインストール** しておいてください。
3. マネージャーを開き、「インストール」→「イメージを選択してパッチ」を選択。
4. `init_boot_b.bin` を選択します。
5. **KMI を尋ねられたら必ず `android13-5.15` を手動選択**します。
   - `init_boot` にはカーネル本体が含まれないため、KMI の自動検出は失敗します。
   - あなたのカーネル `5.15.178-android13-8` に合致する KMI は `android13-5.15` です。
6. パッチを実行し、生成された `kernelsu_next_patched_YYYYMMDD_HHMMSS.img` を
   PC の `C:\ums9620_ZTE_universal` にコピーします。

**⚠️ 他の LKM を使ってはいけません**:

| ファイル名 | 使用可否 | 理由 |
|---|---|---|
| `android13-5.15` 系 | ✅ **使用** | カーネル 5.15.178 に合致 |
| `android14-6.1` 系 | ❌ **使用禁止** | ABI 不一致でカーネルパニック |
| `android15-6.6` 系 | ❌ **使用禁止** | ABI 不一致でカーネルパニック |
| `susfs` パッチ入り | ❌ **非推奨** | KMI シンボルが純正と異なる場合がある |

**ファイル名（例）**: `kernelsu_next_patched_20261227_020355.img`（検証時のもの）

### ステップ3: 書き込み

端末の電源を完全に切り、**音量下ボタン（ー）を押しっぱなし**にして
USB ケーブルを接続します。以下のコマンドを実行します。

```cmd
spd_dump --wait 300 exec_addr 0x65012f48 ^
  fdl fdl1-dl.bin 0x65000800 ^
  fdl fdl2-dl.bin 0xb4fffe00 ^
  exec ^
  w uboot_b uboot_patched_ret.img ^
  w init_boot_b kernelsu_next_patched_20261227_020355.img ^
  set_active b ^
  reset
```

**書き込むパーティション**:

| パーティション | ファイル | 役割 |
|---|---|---|
| `uboot_b` | `uboot_patched_ret.img` | AVB 停止ルーチン無効化 |
| `init_boot_b` | `kernelsu_next_patched_*.img` | KernelSU-Next LKM |
| `vbmeta_b` | **書き込まない** | 純正のまま |

**⚠️ `vbmeta_b` は変更しないでください**。
書き換えると `NO VALID OS FOUND!!!` が再発します。

### ステップ4: 起動確認

再起動後、以下を確認します。

1. **Android のホーム画面が表示される**（`NO VALID OS FOUND!!!` が出ない）
2. **KernelSU-Next マネージャーを開く**
3. ステータスが以下になっていれば成功:
   - **動作中 / Working**
   - **LKM (GKI2)**
   - バージョン `v3.4.2`（または使用したバージョン）

### ステップ5: Root 権限の付与

⚠️ **KernelSU-Next には SuperKey はありません**（それは APatch の機能です）。

1. マネージャーアプリを開く
2. **「Superuser」タブ**を開く
3. Root 権限を与えたいアプリのトグルを**オン**にする
4. ADB シェルに権限を与えたい場合は「**システムアプリを表示**」をオンにし、
   「**Shell**」を許可する

---

## 🔍 仕組み: なぜ `0xbd08` を RET にすると効くのか

### AVB 検証の流れ

U-Boot の AVB 検証は以下の流れで動作します（逆アセンブル結果より）。

```
0x200c4:  BL avb_slot_verify            ← AVB 検証を実行（戻り値: W0）
0x200c8:  BL 0xbd08                     ← 警告・停止関数を呼び出し
0x200cc:  BL ...                        ← 正常起動パス
```

- `avb_slot_verify` が成功すると `W0 = 0` が返り、`0x200c8` の `BL 0xbd08` を
  **経由しても関数内で早期リターン**します（内部で `W0` がチェックされている）。
- 検証が**失敗**すると `W0 != 0` で `0xbd08` 関数に入り、
  `WARNNING: NO VALID OS FOUND!!!` を画面と UART に出力し、
  `mdelay(300)` → `do_poweroff()` で停止します。

### `0xbd08` 関数の構造

```
0xbd08:  STP X29, X30, [SP, #-0x20]!    ← 関数プロローグ
0xbd0c:  ...
...
0xbdd8:  ADRP X0, ...; ADD X0, X0, #0xe38    ← ログ文字列
0xbde0:  BL printf
0xbde4:  ADRP X0, ...; ADD X0, X0, #0xe58    ← "WARNNING: NO VALID OS FOUND!!!"
0xbdec:  BL ...                              ← 画面表示
0xbdf0:  MOV W0, #0x12c; BL mdelay           ← 300ms 待機
0xbdfc:  MOV W0, #0; BL do_poweroff          ← 電源オフ
```

### 2段階パッチの理由

`0x200c8` の `BL` を NOP にするだけでは、**別の経路から `0xbd08` が
呼ばれる場合に対処できません**。`0xbd08` の関数先頭を `RET` にすることで、
**どこから呼ばれても即座に戻る**ようになります。

| パッチ | 効果 |
|---|---|
| `0x200c8` (`0x1fec8`) → NOP | AVB 失敗時の警告呼び出しを無効化 |
| `0xbd08` (`0xbb08`) → RET | 関数自体を無効化（どこから呼ばれても戻る） |

### magic64 が署名を壊さない理由

SPL (Secondary Program Loader) は U-Boot の**ペイロード部分**に対して
RSA 署名検証を行います。magic64 は:

1. **ペイロード本体は 1 バイトも変更しない**（署名は有効なまま）
2. ペイロードの**前**に小さなジャンプコードを追加
3. ペイロードの**後**にシェルコード + パッチテーブルを追加
4. 起動時、シェルコードがメモリ上で対象命令を書き換える

つまり、**フラッシュ上の署名対象は純正のまま**で、
**メモリ上でのみ** 命令が書き換わります。

---

## 🔧 オフセット再検証（他ファームウェア向け）

ファームウェアバージョンが異なる場合、`0x1fec8` や `0xbb08` の
オフセットがずれている可能性があります。

### 検証スクリプト

```python
# verify_offsets.py
import struct, sys

PATCHES = {
    0x1fec8: 0xd503201f,  # BL 0xbd08 -> NOP
    0xbb08:  0xd65f03c0,  # 関数プロローグ -> RET
}

def main(path):
    d = open(path, 'rb').read()
    for off, expected in PATCHES.items():
        file_off = off + 0x200  # DHTB ヘッダ
        cur = struct.unpack('<I', d[file_off:file_off+4])[0]
        if cur == expected:
            print(f"  0x{off:x}: already patched")
        else:
            print(f"  0x{off:x}: current=0x{cur:08x} -> patch to 0x{expected:08x}")

if __name__ == "__main__":
    main(sys.argv[1])
```

実行:

```cmd
python verify_offsets.py uboot_b.bin
```

### オフセットがずれていた場合

`0x1fec8`（`0x200c8`）が `BL` 命令（上位ビットが `0x94...`）でない場合、
以下の手順で再特定します。詳細は `docs/04_OFFSET_FINDING.md` を参照してください。

1. `uboot_b.bin` 内の `WARNNING: NO VALID OS FOUND` 文字列を検索
2. その文字列を参照する `ADRP + ADD` 命令を探索
3. その命令を含む関数の**先頭**を特定（`RET` 対象）
4. その関数を `BL` で呼んでいる箇所を探索（`NOP` 対象）
5. DHTB ヘッダの `0x200` を引いてコードオフセットに変換

---

## 復旧手順（万が一のとき）

起動しなくなった場合は、**純正の U-Boot と `init_boot` を書き戻します**。
BootROM モード（音量下 + USB 接続）で以下を実行してください。

```cmd
spd_dump --wait 300 exec_addr 0x65012f48 ^
  fdl fdl1-dl.bin 0x65000800 ^
  fdl fdl2-dl.bin 0xb4fffe00 ^
  exec ^
  w uboot_b uboot_b.bin ^
  w init_boot_b init_boot_b.bin ^
  set_active b ^
  reset
```

BootROM はハードウェア ROM なので、**この操作で確実に復旧できます**。

---

## トラブルシューティング

### `WARNING: NO VALID OS FOUND!!!` が出る

- `vbmeta_b` が純正に戻っているか確認してください。
- `uboot_patched_ret.img` のパッチが正しく適用されているか確認してください。
- `init_boot_b` は**再パックせずに**、KernelSU-Next マネージャーが生成した
  ものをそのまま書き込んでください。

### `Nubia be yourself` 画面で 1分後に再起動ループ

- `uboot_patched_ret.img` のパッチが不完全な可能性があります（`0x1fec8` のみで
  `0xbb08` が適用されていない等）。
- または、`init_boot_b` に **KernelSU-Next 以外のパッチ済みイメージ**が
  書き込まれている可能性があります。純正 `init_boot_b.bin` を書き戻し、
  KernelSU-Next マネージャーで**再度パッチ**してください。

### KernelSU-Next が「未インストール」になる

- KMI が間違っている可能性があります。`android13-5.15` を選択して
  **パッチを再生成**してください。
- `init_boot_b` を**純正から**パッチし直してください
  （一度パッチしたイメージを再パッチしない）。

### カーネルパニック・即時再起動

- **`android15-6.6` 系の LKM を使っていませんか？** 必ず `android13-5.15` を
  使用してください。
- カーネルの `vermagic` (`5.15.178-android13-8`) と KMI が合致している必要があります。

---

## ⚠️ 重要な注意事項

### OTA 更新はしないでください

`uboot_b` に magic64 パッチを当てているため、**OTA で `uboot_b` が
上書きされるとパッチが消え、起動不能になる可能性**があります。
システムアップデートは**凍結**することを強く推奨します。

### `0xbd08` RET の副作用について

`0xbd08` は「AVB 検証失敗時の警告・停止関数」ですが、他のエラー処理から
も呼ばれている可能性があります。通常使用で問題ないことを確認済みですが、
**異常な再起動や動作不安定**が発生した場合は、`0x200c8` の NOP のみの
パッチ（`uboot_patched.img`）に戻すことを検討してください。
ただし、その場合は `NO VALID OS FOUND!!!` が再発する可能性があります。

### パッチ済みバイナリは配布しないでください

`uboot_patched_ret.img` や `kernelsu_next_patched_*.img` は、
**他端末・他ファームウェアでは動作しません**。また、`init_boot_b` の
パッチ済みイメージは KernelSU-Next の著作物でもあります。
**必ず各自が自分自身のバックアップから生成**してください。

---

## 参考

- [TheGammaSqueeze/UnisocBypass](https://github.com/TheGammaSqueeze/UnisocBypass) — magic64 パッケージャー
- [KernelSU-Next/KernelSU-Next](https://github.com/KernelSU-Next/KernelSU-Next) — LKM Root
- [zjh812/VN300E-UMS9620-root](https://github.com/zjh812/VN300E-UMS9620-root) — 同型機の先行事例
- [keaidang/TYH831T-S9-Bootloader-Root](https://github.com/keaidang/TYH831T-S9-Bootloader-Root) — magic64 + Root の別実装
