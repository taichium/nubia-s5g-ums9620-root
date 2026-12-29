# Nubia S 5G (A403ZT / Z6701S, Unisoc UMS9620 / T760) Bootloader Unlock & Root Guide — magic64 + KernelSU-Next

> Nubia S 5G (Unisoc UMS9620, Android 15, kernel 5.15.178-android13-8) の
> Bootloader Unlock から KernelSU-Next による Root 化までの手順です。
> **ファームウェア 2.8.0_U で検証済み。**

---

> **English summary**: Root guide for Nubia S 5G (A403ZT / Z6701S, Unisoc UMS9620 / T760,
> Android 15, kernel 5.15.178-android13-8). Verified on firmware 2.8.0_U, active slot B.
> Uses **magic64** (signature-preserving U-Boot runtime patching) + **KernelSU-Next LKM**
> (`android13-5.15`). Detailed docs are in Japanese — see `docs/` for full instructions.

**Key points**:
- Bootloader unlock via CVE-2022-38694 (`exec_addr 0x65012f48`)
- magic64 patch on `uboot_b`: `0x1fec8` NOP + `0xbb08` RET
- KernelSU-Next v3.4.2 LKM on `init_boot_b` (KMI `android13-5.15`)
- `vbmeta_b` stays stock (do NOT modify)

**Verified environment**: Nubia S 5G (A403ZT), UMS9620, Android 15, FW 2.8.0_U, slot B.

**Docs** (Japanese): `docs/01_BOOTLOADER_UNLOCK.md`, `docs/02_ROOT_MAGIC64.md`,
`docs/03_TECHNICAL.md`, `docs/04_OFFSET_FINDING.md`, `docs/05_RECOVERY.md`

---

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


## ⚠️ スロット（A/B）について — 最初に確認してください

本手順は **アクティブスロットが B の端末** で検証しています。
`uboot_b` / `init_boot_b` / `vbmeta_b` という `_b` 表記は、
**端末の現在のアクティブスロットに合わせている**だけで、
Bスロットを選んだ理由は「検証時の端末がたまたまBだった」からです。

### 自分の端末のアクティブスロットを確認する

```cmd
adb shell getprop ro.boot.slot_suffix
```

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

## Generic Firmware

本リポジトリで使用する汎用ファームウェアは、OneDriveで共有しています。

### ダウンロード

**共有リンク**: [Generic_Firmware (OneDrive)](https://1drv.ms/u/c/f4e40f491b254962/IQB2--yQ7lgdQ4ifE9NUTj9wAZtICyFBPOR28SjFKV_TWN4?e=7lGCTe)

### 注意事項

- 上記リンクはOneDriveの共有リンクです。ブラウザで開いてファイルを取得してください。
- `git clone` や `curl` では取得できません（直接ダウンロードリンクではありません）。
- リンクの閲覧にはMicrosoftアカウントでのサインインが必要な場合があります。
- 共有リンクの有効期限・アクセス権限はOneDrive側の設定に依存します。
- **リンクが無効になった場合は、GitHubのIssueで通知してください。**

### 収録ファイル（概要）

| 分類 | ファイル例 | 備考 |
|---|---|---|
| ブート関連 | boot_a/b.bin, init_boot_a/b.bin, vendor_boot_a/b.bin | A/Bスロット構成 |
| ブートローダ | splloader.bin, uboot_a/b.bin, sml_a/b.bin | |
| 検証・メタデータ | vbmeta_a/b.bin, vbmeta_system_*.bin, avbmeta_rs_*.bin | AVB署名情報 |
| デバイスツリー | dtb_a/b.bin, dtbo_a/b.bin | ハードウェア構成依存 |
| ロゴ・表示 | logo_a/b.bin, fbootlogo.bin | |
| TEE・セキュリティ | trustos_a/b.bin, teecfg_a/b.bin, ise_a/b.bin | |
| ハイパーバイザ | hypervsior_a/b.bin | |
| その他 | common_rs1_a/b.bin, common_rs2_a/b.bin | |

**合計: 38ファイル・約659MB（2026/12/27時点）**

> **注**: ファイル数は実際にZIPを展開して確認してください。
> `dir /b *.bin | find /c /v ""` でカウントできます。

### 端末固有情報について

本ファームウェアは汎用版のため、シリアルナンバー・IMEI・MACアドレスなどの
個体識別情報は含まれません。ただし、vbmeta系の署名情報やdtb/dtboなどの
ハードウェア構成依存データは含まれます。

**除外したファイル**（個体固有情報を含むため非収録）:

| ファイル | 含まれる情報 |
|---|---|
| prodnv.bin | シリアル番号、IMEI、MACアドレス、DRMキー |
| persist.bin | センサーキャリブレーション、Wi-Fi/BT MAC |
| ztepersist.bin | アプリ使用履歴、充電履歴、OTA履歴 |
| nr_fixnv1/2_a/b.bin | モデム固定NV（IMEI関連） |
| nr_runtimenv1/2.bin | モデム実行時NV |
| nr_modem_a/b.bin, nr_phy_a/b.bin | モデム・RFキャリブレーション（未確認） |
| nr_deltanv_a/b.bin | ネットワーク差分NV |
| calinv.bin | RFキャリブレーション |
| ztecfg.bin | キャリア・個体設定 |
| isedata.bin | セキュアエレメント固有データ |
| l_agdsp_a/b.bin, pm_sys_a/b.bin, ch_sys_a/b.bin | 個体特性含む可能性（未確認） |
| miscdata.bin | シリアル番号、ロック状態、端末固有フラグ |

### SHA-256C:

```
adf10f4a9a8ebdedcd59e1afdd62e5678e5d3031f7cdb31fa7a634e171a28a07
```

取得方法:
```cmd
certutil -hashfile nubia-s5g-a403zt-2.8.0u-generic-firmware.zip SHA256
```

免責事項

· ファームウェアバイナリの再配布は著作権・DMCAのリスクがあります。
  本ファイルは「研究・復旧目的」に限定して共有してください。
· 同一ビルド（2.8.0_U）以外では動作保証なし。
· 書き込みは自己責任で。文鎮化しても責任を負いません。
· 必ず純正バックアップを取得してから作業してください。
· パッチ済みバイナリは含まれていません。Root化手順は
  docs/02_ROOT_MAGIC64.md を参照してください。

検証済み環境

| 項目 | 値 |
|---|---|
| 機種 | Nubia S 5G (A403ZT / Z6701S) |
| SoC Unisoc | UMS9620 (T760) |
| Android | 15 |
| カーネル | 5.15.178-android13-8 |
| ファームウェア | 2.8.0_U |
| スロット | B |

## 謝辞・協力

本プロジェクトの調査・解析・ドキュメント作成にあたり、以下のAIツールを活用しました。

- Google AI モード（Gemini） — 情報収集・手順の壁打ち
- DeepSeek V4.1 flash 1214 — バイナリ解析補助・ドキュメント執筆・検証スクリプト作成

AIの出力は補助であり、最終的な判断・実機検証は自己責任で実施しています。

## 📜 ライセンス

このリポジトリのドキュメントは **MIT License** です（詳細は [LICENSE](LICENSE)）。

使用しているツールのライセンス:
- [UnisocBypass](https://github.com/TheGammaSqueeze/UnisocBypass) — MIT
- [CVE-2022-38694_unlock_bootloader](https://github.com/TomKing062/CVE-2022-38694_unlock_bootloader) — MIT
- [KernelSU-Next](https://github.com/KernelSU-Next/KernelSU-Next) — GPL-3.0


> **補足**: この手順は、Unisoc BootROM の脆弱性 **CVE-2022-38694** を応用した
> バイパス手法（`exec_addr` による署名検証回避）を使用しています。
> 対象 SoC の **UMS9620 は「Unisoc T760」** としても知られています。
