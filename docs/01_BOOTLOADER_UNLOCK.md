# Bootloader Unlock — Nubia S 5G (Z6701S / UMS9620)

CVE-2022-38694 バイパスを用いて、Nubia S 5G (Z6701S, Unisoc UMS9620) の
Bootloader をアンロックする手順です。

**検証済みファームウェア**: `2.8.0_U`

---

## ⚠️ 作業前に必ず読んでください

- **データは全て初期化されます**。必要なデータは事前にバックアップしてください。
- **パスは半角英数字のみ**にしてください（例: `C:\ums9620_ZTE_universal`）。
  日本語を含むパス（`C:\Users\...\新しいフォルダー\...` など）では、
  内部ツールがファイルを正しく読み込めず失敗します。
- 作業中は **USBケーブルを抜かないでください**。
- 自己責任でお願いします。文鎮化しても保証はありません。

---

## 必要なもの

| ファイル | 入手元 | 備考 |
|---|---|---|
| `ums9620_ZTE_universal.zip` | [TomKing062/CVE-2022-38694_unlock_bootloader](https://github.com/TomKing062/CVE-2022-38694_unlock_bootloader) Releases | 最新リリースの Assets から |
| UNISOC USB ドライバ | `SPD_Driver_R4.20.4201` 以降 | 検索して入手 |
| Windows PC | — | 半角英数字のパスで作業 |

### `ums9620_ZTE_universal.zip` の中身

展開すると以下のファイルが入っています。

```text
├── adb.exe
├── AdbWinApi.dll
├── AdbWinUsbApi.dll
├── Channel.ini
├── Channel9.dll
├── chsize.exe
├── custom_exec_no_verify_65012f48.bin  # CVE-2022-38694 バイパスペイロード
├── fdl1-dl.bin                         # FDL1 (62,024 bytes)
├── fdl2-cboot.bin                      # カスタムブートローダー
├── fdl2-dl.bin                         # FDL2 (1,035,432 bytes)
├── fdl2-sign.bin
├── gen_spl-unlock.exe                  # SPL パッチツール
├── misc-wipe.bin                       # 初期化フラグ
├── spd_dump.exe                        # exec_addr 対応版
└── unlock_autopatch_9620_autodl.bat    # 自動実行スクリプト
```



---

## 手順

### ステップ1: パッケージ展開

1. `ums9620_ZTE_universal.zip` を `C:\ums9620_ZTE_universal` に展開します。
2. UNISOC USB ドライバをインストールします（`DriverSetup.exe` を管理者実行）。
3. 端末の電源を完全に切ります。

### ステップ2: バッチファイル実行

`C:\ums9620_ZTE_universal` で `unlock_autopatch_9620_autodl.bat` をダブルクリック、
またはコマンドプロンプトから実行します。

```cmd
cd /d C:\ums9620_ZTE_universal
unlock_autopatch_9620_autodl.bat
```

冒頭の adb reboot autodloader は、端末が既にオフの場合は
device not found エラーが出ますが無視して大丈夫です。

Waiting for dl_diag connection (300s) と表示されたら、
音量下ボタン（ー）だけを押しっぱなしにして USB ケーブルを接続します
（電源ボタンには触れないでください）。











# `docs/01_BOOTLOADER_UNLOCK.md` 全文

以下をそのままコピーして、GitHubの `docs/01_BOOTLOADER_UNLOCK.md` に貼り付けてください。

---

```markdown
# Bootloader Unlock — Nubia S 5G (Z6701S / UMS9620)

CVE-2022-38694 バイパスを用いて、Nubia S 5G (Z6701S, Unisoc UMS9620) の
Bootloader をアンロックする手順です。

**検証済みファームウェア**: `2.8.0_U`

---

## ⚠️ 作業前に必ず読んでください

- **データは全て初期化されます**。必要なデータは事前にバックアップしてください。
- **パスは半角英数字のみ**にしてください（例: `C:\ums9620_ZTE_universal`）。
  日本語を含むパス（`C:\Users\...\新しいフォルダー\...` など）では、
  内部ツールがファイルを正しく読み込めず失敗します。
- 作業中は **USBケーブルを抜かないでください**。
- 自己責任でお願いします。文鎮化しても保証はありません。

---

## 必要なもの

| ファイル | 入手元 | 備考 |
|---|---|---|
| `ums9620_ZTE_universal.zip` | [TomKing062/CVE-2022-38694_unlock_bootloader](https://github.com/TomKing062/CVE-2022-38694_unlock_bootloader) Releases | 最新リリースの Assets から |
| UNISOC USB ドライバ | `SPD_Driver_R4.20.4201` 以降 | 検索して入手 |
| Windows PC | — | 半角英数字のパスで作業 |

### `ums9620_ZTE_universal.zip` の中身

展開すると以下のファイルが入っています。

```
adb.exe
AdbWinApi.dll
AdbWinUsbApi.dll
Channel.ini
Channel9.dll
chsize.exe
custom_exec_no_verify_65012f48.bin   ← CVE-2022-38694 バイパスペイロード
fdl1-dl.bin                           ← FDL1 (62,024 bytes)
fdl2-cboot.bin                        ← カスタムブートローダー
fdl2-dl.bin                           ← FDL2 (1,035,432 bytes)
fdl2-sign.bin
gen_spl-unlock.exe                    ← SPL パッチツール
misc-wipe.bin                         ← 初期化フラグ
spd_dump.exe                          ← exec_addr 対応版
unlock_autopatch_9620_autodl.bat      ← 自動実行スクリプト
```

---

## 手順

### ステップ1: パッケージ展開

1. `ums9620_ZTE_universal.zip` を `C:\ums9620_ZTE_universal` に展開します。
2. UNISOC USB ドライバをインストールします（`DriverSetup.exe` を管理者実行）。
3. 端末の電源を完全に切ります。

### ステップ2: バッチファイル実行

`C:\ums9620_ZTE_universal` で `unlock_autopatch_9620_autodl.bat` をダブルクリック、
またはコマンドプロンプトから実行します。

```cmd
cd /d C:\ums9620_ZTE_universal
unlock_autopatch_9620_autodl.bat
```

冒頭の `adb reboot autodloader` は、端末が既にオフの場合は
`device not found` エラーが出ますが**無視して大丈夫**です。

`Waiting for dl_diag connection (300s)` と表示されたら、
**音量下ボタン（ー）だけを押しっぱなし**にして USB ケーブルを接続します
（電源ボタンには触れないでください）。

### ステップ3: pause ごとの確認

バッチは重要な節目で `続行するには何かキーを押してください . . .` で停止します。
**エラーが出ていないか確認してから**キーを押してください。

#### 1回目の pause

以下が表示されていれば正常です。

```
Read Part Done: splloader+0x0, target: 0x40000, read: 0x40000
Read Part Done: uboot_b+0x0, target: 0x900000, read: 0x900000
Erase Part Done: splloader
Erase Part Done: splloader_bak
```

この時点で、フォルダ内に以下が生成されています（**復旧の命綱**なので必ず退避）。

| ファイル | サイズ | 内容 |
|---|---|---|
| `splloader.bin` | 262,144 bytes | 純正 SPL |
| `uboot.bin` | 9,437,184 bytes | 純正 U-Boot |
| `pgpt.bin` | 32,768 bytes | パーティションテーブル |
| `partition_*.xml` | 3,228 bytes | パーティション定義 |

#### 2回目の pause

以下が表示されていれば正常です。

```
0x10858
0x217398
```

- `0x10858`: `gen_spl-unlock` が SPL の署名検証部分をパッチした位置
- `0x217398`: `chsize` が `uboot.bin` の有効サイズを計算した結果

この時点で `u-boot-spl-16k-sign.bin` と `uboot_bak.bin` が生成されています。

#### 3回目の pause

`miscdata` の `0x2000` から 64 バイト読み出した結果が表示されます。

```
recv (72):
7e 00 93 00 40 16 f0 db 4c 4d e4 2b c2 37 63 a2
45 dc 6f 41 97 67 8a b8 eb e6 c4 bf db 33 9b 2b
17 57 6a 23 d8 fb 95 e2 5a 5c 03 f1 cf 48 7a 1d
e2 cd b1 8e 8e fb 95 e2 5a 5c 03 f1 cf 48 7a 1d
e2 cd b1 8e 8e 1d cc 7e
```

判定基準:

| 表示 | 意味 | 対処 |
|---|---|---|
| 64バイトが **全て `00`** | アンロック失敗（1回目） | バッチを **2回目実行**（`may need twice`） |
| **32バイトのトークン + 16バイトのハッシュ × 2** | **アンロック成功** | そのままキーを押して次へ |

### ステップ4: 復元と初期化

最後の pause でキーを押すと、以下が自動実行されます。

```
r boot                          ← 純正 boot_b.img を吸い出し
w splloader u-boot-spl-16k-sign.bin   ← 純正 SPL を書き戻し
w uboot uboot_bak.bin           ← 純正 U-Boot を書き戻し
w misc misc-wipe.bin            ← 初期化フラグを書き込み
reset                           ← 再起動
```

端末は再起動し、**「Erasing...」→ 初期セットアップ画面**へ進みます。
初回起動は 2〜5 分ほどかかります。

### ステップ5: アンロック確認

初期セットアップ完了後、以下で確認します。

1. 「設定」→「デバイス情報」→「ビルド番号」を7回タップ
2. 「システム」→「開発者向けオプション」を開く
3. **「OEMロック解除」が標準でオン**になっていれば成功

---

## 完全バックアップ（Root化前に必須）

BLU完了後、Root化に進む前に**全73パーティション（約1.52GB）**を一括で吸い出します。
`super`（6.3GB）と `userdata`（110GB）は除きます。

### 実行コマンド

`C:\ums9620_ZTE_universal` で以下を実行します。

```cmd
spd_dump --wait 300 exec_addr 0x65012f48 ^
  fdl fdl1-dl.bin 0x65000800 ^
  fdl fdl2-dl.bin 0xb4fffe00 ^
  exec ^
  r splloader r splloader_bak r prodnv r miscdata r misc r persist ^
  r ztecfg r ztepersist r calinv r nr_runtimenv1 r nr_runtimenv2 ^
  r trustos_a r trustos_b r sml_a r sml_b r uboot_a r uboot_b ^
  r logo_a r logo_b r fbootlogo r nr_fixnv1_a r nr_fixnv1_b ^
  r nr_fixnv2_a r nr_fixnv2_b r nr_modem_a r nr_modem_b ^
  r nr_deltanv_a r nr_deltanv_b r nr_phy_a r nr_phy_b ^
  r l_agdsp_a r l_agdsp_b r pm_sys_a r pm_sys_b ^
  r ch_sys_a r ch_sys_b r teecfg_a r teecfg_b ^
  r hypervsior_a r hypervsior_b r boot_a r boot_b ^
  r vendor_boot_a r vendor_boot_b r init_boot_a r init_boot_b ^
  r dtb_a r dtb_b r dtbo_a r dtbo_b ^
  r vbmeta_a r vbmeta_b r vbmeta_system_a r vbmeta_system_b ^
  r vbmeta_vendor_a r vbmeta_vendor_b ^
  r vbmeta_system_ext_a r vbmeta_system_ext_b ^
  r vbmeta_product_a r vbmeta_product_b ^
  r vbmeta_odm_a r vbmeta_odm_b ^
  r avbmeta_rs_a r avbmeta_rs_b ^
  r common_rs1_a r common_rs1_b r common_rs2_a r common_rs2_b ^
  r ise_a r ise_b r isedata ^
  reset
```

**実行手順**:

1. 上記コマンドを実行し、`Waiting for dl_diag connection (300s)` の待機状態にする
2. 端末の電源を完全に切る
3. 音量下ボタンを押しっぱなしにして USB 接続
4. 合計約 1.52GB を読み出すため、完了まで **1〜2分** かかる
5. 最後に `reset` で自動再起動

### 検証

各パーティションの `Read Part Done:` ログで、
`target` と `read` のサイズが一致していることを確認します。

```
Read Part Done: splloader+0x0, target: 0x40000, read: 0x40000    ← OK
Read Part Done: uboot_b+0x0, target: 0x900000, read: 0x900000    ← OK
```

### 重要バックアップファイル一覧

| ファイル | サイズ | 用途 |
|---|---|---|
| `init_boot_b.bin` | 8MB | **Root化ターゲット**（KernelSU-Next パッチ） |
| `uboot_b.bin` | 9MB | **Root化ターゲット**（magic64 パッチ） |
| `vbmeta_b.bin` | 1MB | AVB 検証（Root化では**変更しない**） |
| `splloader.bin` | 256KB | 復旧用 |
| `boot_b.bin` | 64MB | 予備 |
| `prodnv.bin` | 64MB | 個体識別情報 |
| `persist.bin` | 2MB | 通信キャリブレーション |
| `nr_fixnv1_b.bin` | 50MB | IMEI 関連 |
| `ztepersist.bin` | 32MB | ZTE 個体情報 |

### OS本体（super）の完全バックアップ（任意）

システム領域まで完全にバックアップしたい場合は、以下を単体で実行します。

```cmd
spd_dump --wait 300 exec_addr 0x65012f48 ^
  fdl fdl1-dl.bin 0x65000800 ^
  fdl fdl2-dl.bin 0xb4fffe00 ^
  exec r super reset
```

約 6.3GB、読み出しに **5〜8分** かかります。

---

## トラブルシューティング

### `find port failed` が表示された

バッチが端末を一度 `reset` させた直後、Windows が一時的にポートを見失う
正常な挙動です。**キーを押して先へ進まず、コマンドプロンプトのウィンドウを
「×」で閉じてください**。すでに 1回目の処理で端末側の SPL が消去されているため、
ケーブルを挿したまま**もう一度バッチを最初から実行**すれば続きから再開します。

### 3回目の pause で64バイトが全て `00` だった

バッチ内のコメントにもある通り、アンロックが 1 回で完了しない場合があります。
**そのまま 2回目の実行**をしてください。

### `adb reboot autodloader` で `device not found`

端末が既にオフの場合に発生します。**無視して続行**してください。

### 端末が再起動を繰り返す

通常は起きませんが、万一起きた場合は **音量下ボタンを押しながら
USB 接続**で BootROM モードに入り、`unlock_autopatch_9620_autodl.bat` を
再実行してください。

---

## 参考

- [TomKing062/CVE-2022-38694_unlock_bootloader](https://github.com/TomKing062/CVE-2022-38694_unlock_bootloader) — BLU パッケージ
- [TheGammaSqueeze/UnisocBypass](https://github.com/TheGammaSqueeze/UnisocBypass) — magic64 パッケージャー（次のステップで使用）
- [zjh812/VN300E-UMS9620-root](https://github.com/zjh812/VN300E-UMS9620-root) — 同型機の先行事例
```
