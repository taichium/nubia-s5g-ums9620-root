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
