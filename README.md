# nubia-s5g-ums9620-root
Nubia S 5G (UMS9620) Root guide — magic64 + KernelSU-Next
# Nubia S 5G (Z6701S) Root Guide — UMS9620 / KernelSU-Next

> Nubia S 5G (Unisoc UMS9620, Android 15, kernel 5.15.178-android13-8) の
> Bootloader Unlock から KernelSU-Next による Root 化までの手順です。
> **ファームウェア 2.8.0_U で検証済み。**

## ⚠️ 免責事項（最初に必ず読んでください）

- 本手順は**自己責任**です。端末の故障・データ損失・文鎮化について一切の保証はありません。
- **必ず全パーティションのバックアップ**を取得してから作業してください。
- **ファームウェアバージョン依存**です。2.8.0_U 以外ではオフセットがずれる可能性があります。

| 項目 | 値 |
|---|---|
| 機種 | Nubia S 5G（**A403ZT** / メーカー型番 **Z6701S**） |
| SoC | Unisoc UMS9620（市販名：**Unisoc T760**） |
| Android | 15 |
| カーネル | `5.15.178-android13-8` |
| ファームウェア | `2.8.0_U` |
| アクティブスロット | **slot B**（`Device is using slot b`） |
| U-Boot load base | `0xb5000000` |

## 🚀 Quick Start（概要）

1. **Bootloader Unlock**（CVE-2022-38694 バイパス）
2. **全パーティションバックアップ**（`super` と `userdata` を除く **73パーティション、約1.52GB**）
3. **magic64 で U-Boot パッチ**
   - コードオフセット `0x1fec8`（ファイルオフセット `0x200c8`）→ `NOP`
   - コードオフセット `0xbb08`（ファイルオフセット `0xbd08`）→ `RET`
4. **KernelSU-Next LKM パッチ**（`init_boot_b`、KMI `android13-5.15`）
5. **書き込み＆起動確認**

詳細は [docs/01_BOOTLOADER_UNLOCK.md](docs/01_BOOTLOADER_UNLOCK.md) から順に読んでください。

## 📁 ドキュメント構成

| ファイル | 内容 |
|---|---|
| `docs/01_BOOTLOADER_UNLOCK.md` | BLU + 完全バックアップ |
| `docs/02_ROOT_MAGIC64.md` | magic64 + KernelSU-Next 手順 |
| `docs/03_TECHNICAL.md` | なぜコードオフセット `0xbb08`（ファイルオフセット `0xbd08`）の `RET` で効くのか |
| `docs/04_OFFSET_FINDING.md` | オフセット再特定手順（他FW向け） |
| `docs/05_RECOVERY.md` | 復旧手順 |

## 🛠️ 必要なツール

| ツール | リンク | 検証バージョン |
|---|---|---|
| UnisocBypass | https://github.com/TheGammaSqueeze/UnisocBypass | `magic_pack_ums9620.py`（MIT） |
| CVE-2022-38694 BLU | https://github.com/TomKing062/CVE-2022-38694_unlock_bootloader/releases/tag/1.72 | `1.72`（MIT） |
| KernelSU-Next | https://github.com/KernelSU-Next/KernelSU-Next | `v3.4.2` |
| `spd_dump` | BLUパッケージに同梱（`exec_addr` 対応版） | — |
## 📝 注意事項

- **OTA更新はしないでください**。`uboot_b` パッチが上書きされ、起動不能になる可能性があります。
- パッチ済みバイナリは**配布していません**。必ず**自分自身の純正バックアップ**から生成してください。

## 📜 ライセンス

このリポジトリのドキュメントは **MIT License** です（詳細は [LICENSE](LICENSE)）。

使用しているツールのライセンス:
- [UnisocBypass](https://github.com/TheGammaSqueeze/UnisocBypass) — MIT
- [CVE-2022-38694_unlock_bootloader](https://github.com/TomKing062/CVE-2022-38694_unlock_bootloader) — MIT
- [KernelSU-Next](https://github.com/KernelSU-Next/KernelSU-Next) — GPL-3.0


> **補足**: この手順は、Unisoc BootROM の脆弱性 **CVE-2022-38694** を応用した
> バイパス手法（`exec_addr` による署名検証回避）を使用しています。
> 対象 SoC の **UMS9620 は「Unisoc T760」** としても知られています。
