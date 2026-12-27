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

GitHubのREADMEで最もよく使われる定番のスタイルです。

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
