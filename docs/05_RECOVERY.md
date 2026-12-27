# Recovery — 復旧手順

Nubia S 5G (Z6701S / UMS9620) の Root 化作業中に起動しなくなった場合の
復旧手順です。**BootROM はハードウェア ROM なので、`spd_dump` が使える限り
確実に復旧できます**。

---

## ⚠️ 基本原則

1. **慌てない**。BootROM モードに入れれば、純正バックアップから完全復旧できます。
2. **バックアップを最優先で確認**。`docs/01` で吸い出した純正イメージが
   手元にあるか確認してください。
3. **書き込み前に読み出しで確認**。`spd_dump` は書き込みだけでなく読み出しも
   できます。不安な場合は現在のパーティションを吸い出して比較してください。

---

## 症状別の切り分け表

| 症状 | 原因の候補 | 対処 |
|---|---|---|
| `NO VALID OS FOUND!!!` が表示される | `init_boot_b` または `vbmeta_b` が不正 | [パターンA](#パターンa-init_boot_b-を純正に戻す) |
| `Nubia be yourself` 画面で1分後に再起動ループ | `init_boot_b` のパッチが不完全 / LKM 不一致 | [パターンA](#パターンa-init_boot_b-を純正に戻す) |
| 画面が真っ暗のまま何も表示されない | `uboot_b` のパッチが不正 / `splloader` が不正 | [パターンC](#パターンc-完全純正復旧) |
| カーネルパニックで即時再起動 | **誤った KMI の LKM を適用した**（本機の正しい KMI は `android13-5.15`。`android15-6.6` や `android14-6.1` など別 KMI の `.ko` を使うと発生） | [パターンA](#パターンa-init_boot_b-を純正に戻す) |
| Fastboot / Recovery に入れない | ブートローダー層の問題 | [パターンC](#パターンc-完全純正復旧) |
| `spd_dump` が端末を認識しない | USB ドライバ / ポートの問題 | [BootROM に入る方法](#bootrom-モードに入る方法) |
| 端末が全く反応しない | バッテリー切れ / ハードウェア障害 | 充電してから再試行 |


> **KMI についての補足**: 本機のカーネルは `5.15.178-android13-8` であり、
> 正しい KMI は **`android13-5.15`** です（`docs/02_ROOT_MAGIC64.md` 参照）。
> `android15-6.6` は Android 15 世代の**別カーネル向け KMI** であり、
> 本機とは無関係です。誤って別 KMI の `.ko` を `init_boot_b` に適用すると、
> `module_layout` の CRC 不一致やシンボル解決失敗によりカーネルパニックを
> 起こします。

---

## BootROM モードに入る方法

復旧作業はすべて **BootROM モード**（`spd_dump` が待機している状態）で行います。

### 通常時（端末が起動する場合）

1. 端末の電源を完全に切る（電源ボタン10〜15秒長押し）
2. USB ケーブルを抜く
3. **音量下ボタン（ー）を押しっぱなし**にする
4. 音量下を押したまま **USB ケーブルを接続**

### 再起動ループ中の場合

端末が再起動を繰り返している場合、タイミングが重要です。

1. **先に PC 側で `spd_dump` を待機状態にする**
   ```cmd
   spd_dump --wait 300 exec_addr 0x65012f48 ^
     fdl fdl1-dl.bin 0x65000800 ^
     fdl fdl2-dl.bin 0xb4fffe00 ^
     exec ^
     w init_boot_b init_boot_b.bin ^
     set_active b reset
Waiting for dl_diag connection (300s) と表示されたら待機完了。

2. **音量下ボタンを先に押しっぱなし**にする（離さない）

3. もう片方の手で **電源ボタンを10〜15秒長押し**して強制電源オフ

4. **画面が暗転した瞬間**に電源ボタンだけを離し、
   **すぐに USB ケーブルを接続**

5. 音量下ボタンは**接続後も押し続ける**

### `Connection failed` が一瞬で出る場合

Windows が COM ポートを一時的にロックしている可能性があります。

- USB ケーブルを抜いて **5秒待つ**
- コマンドを再実行
- 上記の手順で再接続

---

## パターンA: `init_boot_b` を純正に戻す

**最も頻繁に使う復旧パターン**です。`uboot_b` の magic64 パッチと
`vbmeta_b` は**そのまま**にし、`init_boot_b` だけを純正に戻します。

### 使用場面

- `NO VALID OS FOUND!!!` が表示される
- `Nubia be yourself` 画面で再起動ループ
- KernelSU-Next が「未インストール」になる
- カーネルパニックで即時再起動

### コマンド

```cmd
spd_dump --wait 300 exec_addr 0x65012f48 ^
  fdl fdl1-dl.bin 0x65000800 ^
  fdl fdl2-dl.bin 0xb4fffe00 ^
  exec ^
  w init_boot_b init_boot_b.bin ^
  set_active b ^
  reset
```

> **引数の意味**: `exec_addr` / `fdl` のロード先は固定値です。
> 詳細は「[BootROM モードに入る方法](#bootrom-モードに入る方法)」の
> 引数早見表を参照してください。


### 確認

- `Write Part Done: init_boot_b` が表示され、
  `target` と `written` が **8,388,608** で一致していること
- 端末が再起動し、通常のホーム画面が表示されること

### この状態でできること

- 通常の Android 使用
- 再度 KernelSU-Next パッチを `init_boot_b` に書き込む（Root 再挑戦）
- `uboot_b` の magic64 パッチは残っているので、`NO VALID OS FOUND!!!` は
  出にくい状態

---

## パターンB: `uboot_b` だけ純正に戻す

magic64 パッチを外して、`uboot_b` を純正に戻します。
**`vbmeta_b` と `init_boot_b` は現在の状態を維持**します。

### 使用場面

- `uboot_b` のパッチが原因で起動しない（画面が真っ暗等）
- magic64 パッチの効果を検証したい

### コマンド

```cmd
spd_dump --wait 300 exec_addr 0x65012f48 ^
  fdl fdl1-dl.bin 0x65000800 ^
  fdl fdl2-dl.bin 0xb4fffe00 ^
  exec ^
  w uboot_b uboot_b.bin ^
  set_active b ^
  reset
```

> **引数の意味**: `exec_addr` / `fdl` のロード先は固定値です。
> 詳細は「[BootROM モードに入る方法](#bootrom-モードに入る方法)」の
> 引数早見表を参照してください。


### 注意

`init_boot_b` に KernelSU-Next パッチが入っている場合、
`uboot_b` を純正に戻すと **`NO VALID OS FOUND!!!` が再発**します。
その場合は続けてパターンAを実行してください。

---

## パターンC: 完全純正復旧

`uboot_b`、`vbmeta_b`、`init_boot_b` を**すべて純正**に戻します。
Root 化を完全に取り消した状態です。

### 使用場面

- 端末を完全に純正状態に戻したい
- OTA 更新を適用したい（**推奨しません**、後述）
- 他の復旧パターンで起動しない

### コマンド

```cmd
spd_dump --wait 300 exec_addr 0x65012f48 ^
  fdl fdl1-dl.bin 0x65000800 ^
  fdl fdl2-dl.bin 0xb4fffe00 ^
  exec ^
  w uboot_b uboot_b.bin ^
  w vbmeta_b vbmeta_b.bin ^
  w init_boot_b init_boot_b.bin ^
  set_active b ^
  reset
```

> **引数の意味**: `exec_addr` / `fdl` のロード先は固定値です。
> 詳細は「[BootROM モードに入る方法](#bootrom-モードに入る方法)」の
> 引数早見表を参照してください。

### 確認

- 3つの `Write Part Done` がすべて表示されること
- 端末が再起動し、ホーム画面が表示されること
- KernelSU-Next マネージャーが「未インストール」になること（正常）

---

## パターンD: 特定パーティションのみ書き戻す

個別のパーティションだけを純正に戻したい場合の汎用コマンドです。

### コマンドの基本形

```cmd
spd_dump --wait 300 exec_addr 0x65012f48 ^
  fdl fdl1-dl.bin 0x65000800 ^
  fdl fdl2-dl.bin 0xb4fffe00 ^
  exec ^
  w <パーティション名> <ファイル名> ^
  set_active b ^
  reset
```


> **引数の意味**: `exec_addr` / `fdl` のロード先は固定値です。
> 詳細は「[BootROM モードに入る方法](#bootrom-モードに入る方法)」の
> 引数早見表を参照してください。


コマンドの引数について（復旧時に慌てないための早見表）:

引数	意味
--wait 300	端末接続を最大 300 秒待機
exec_addr 0x65012f48	CVE-2022-38694 バイパスの実行アドレス（固定）
fdl fdl1-dl.bin 0x65000800	FDL1 を 0x65000800 にロード（固定）
fdl fdl2-dl.bin 0xb4fffe00	FDL2 を 0xb4fffe00 にロード（固定）
exec	FDL2 を実行し、ダウンロードモード（FDL2>）へ移行
w <パーティション> <ファイル>	指定パーティションにファイルを書き込み
set_active b	スロット B をアクティブに設定（本機は slot B 運用）
reset	端末を再起動
注意: exec_addr と FDL のロード先は Nubia S 5G (UMS9620) 固定です。
他機種では異なるため、docs/01_BOOTLOADER_UNLOCK.md の値を参照してください。


### 主要パーティションの対応表

| パーティション | 純正ファイル | サイズ | 用途 |
|---|---|---|---|
| `uboot_b` | `uboot_b.bin` | 9,437,184 | ブートローダー |
| `vbmeta_b` | `vbmeta_b.bin` | 1,048,576 | AVB 検証 |
| `init_boot_b` | `init_boot_b.bin` | 8,388,608 | Root ターゲット |
| `boot_b` | `boot_b.bin` | 67,108,864 | カーネル本体 |
| `vendor_boot_b` | `vendor_boot_b.bin` | 104,857,600 | ベンダーブート |
| `dtbo_b` | `dtbo_b.bin` | 8,388,608 | DTBO |
| `splloader` | `splloader.bin` | 262,144 | SPL |
| `misc` | `misc.bin` | 1,048,576 | 設定 |
| `miscdata` | `miscdata.bin` | 1,048,576 | アンロック状態 |

### 複数パーティションを一度に書き戻す

`w` コマンドは連続して指定できます。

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

---

## 復旧後の確認

復旧コマンド実行後、以下を確認してください。

### 1. 通常起動の確認

- 端末が再起動し、**ホーム画面が表示される**
- `NO VALID OS FOUND!!!` が出ない
- 再起動ループにならない

### 2. 開発者向けオプションの確認

- 「設定」→「デバイス情報」→「ビルド番号」を7回タップ
- 「システム」→「開発者向けオプション」を開く
- **「OEMロック解除」がグレーアウトしてオン**になっていれば、
  Bootloader アンロックは維持されている

### 3. KernelSU-Next の確認（Root 化している場合）

- マネージャーを開く
- 「動作中 / LKM(GKI2)」と表示されていれば Root 有効
- 「未インストール」なら Root 無効（純正状態）

---

## 全パーティションリスト（参考）

`docs/01` で吸い出した 76 パーティションの一覧です。
復旧時に必要なパーティションを素早く特定できます。

### ブートローダー系

| # | パーティション | サイズ | 重要度 |
|---|---|---|---|
| 0 | `splloader` | 256KB | ★★★ |
| 6 | `sml_a` | 1MB | ★★ |
| 7 | `sml_b` | 1MB | ★★ |
| 8 | `uboot_a` | 9MB | ★★ |
| 9 | `uboot_b` | 9MB | ★★★ |
| 4 | `trustos_a` | 6MB | ★★ |
| 5 | `trustos_b` | 6MB | ★★ |
| 36 | `teecfg_a` | 1MB | ★ |
| 37 | `teecfg_b` | 1MB | ★ |
| 38 | `hypervsior_a` | 10MB | ★ |
| 39 | `hypervsior_b` | 10MB | ★ |

### AVB 検証系

| # | パーティション | サイズ | 重要度 |
|---|---|---|---|
| 53 | `vbmeta_a` | 1MB | ★★ |
| 54 | `vbmeta_b` | 1MB | ★★★ |
| 57 | `vbmeta_system_a` | 1MB | ★ |
| 58 | `vbmeta_system_b` | 1MB | ★ |
| 59 | `vbmeta_vendor_a` | 1MB | ★ |
| 60 | `vbmeta_vendor_b` | 1MB | ★ |
| 61-66 | `vbmeta_system_ext/product/odm_*` | 各1MB | ★ |
| 67 | `avbmeta_rs_a` | 1MB | ★ |
| 68 | `avbmeta_rs_b` | 1MB | ★ |
| 69 | `common_rs1_a` | 8MB | ★ |
| 70 | `common_rs1_b` | 8MB | ★ |
| 71 | `common_rs2_a` | 16MB | ★ |
| 72 | `common_rs2_b` | 16MB | ★ |

### boot 系（Root ターゲット）

| # | パーティション | サイズ | 重要度 |
|---|---|---|---|
| 40 | `boot_a` | 64MB | ★★ |
| 41 | `boot_b` | 64MB | ★★★ |
| 42 | `vendor_boot_a` | 100MB | ★★ |
| 43 | `vendor_boot_b` | 100MB | ★★★ |
| 44 | `init_boot_a` | 8MB | ★★ |
| 45 | `init_boot_b` | 8MB | ★★★ |
| 46 | `dtb_a` | 8MB | ★ |
| 47 | `dtb_b` | 8MB | ★ |
| 48 | `dtbo_a` | 8MB | ★★ |
| 49 | `dtbo_b` | 8MB | ★★★ |

### 個体識別・通信系（IMEI 等）

| # | パーティション | サイズ | 重要度 |
|---|---|---|---|
| 1 | `prodnv` | 64MB | ★★★ |
| 21 | `persist` | 2MB | ★★★ |
| 22 | `ztecfg` | 8MB | ★★ |
| 23 | `ztepersist` | 32MB | ★★★ |
| 18 | `calinv` | 48MB | ★★ |
| 14-17 | `nr_fixnv1/2_a/b` | 各50MB | ★★★ |
| 19-20 | `nr_runtimenv1/2` | 各55MB | ★★★ |
| 24-25 | `nr_modem_a/b` | 各50MB | ★★★ |
| 26-27 | `nr_deltanv_a/b` | 各1MB | ★★ |
| 28-29 | `nr_phy_a/b` | 各50MB | ★★★ |
| 30-31 | `l_agdsp_a/b` | 各6MB | ★★ |
| 32-33 | `pm_sys_a/b` | 各1MB | ★ |
| 34-35 | `ch_sys_a/b` | 各16MB | ★ |

### その他

| # | パーティション | サイズ | 重要度 |
|---|---|---|---|
| 2 | `miscdata` | 1MB | ★★★ |
| 3 | `misc` | 1MB | ★★ |
| 10 | `uboot_log` | 21MB | ★ |
| 11 | `logo_a` | 60MB | ★ |
| 12 | `logo_b` | 60MB | ★ |
| 13 | `fbootlogo` | 8MB | ★ |
| 50 | `super` | 6368MB | ★（大容量） |
| 51 | `cache` | 500MB | ★ |
| 52 | `blackbox` | 500MB | ★ |
| 55 | `metadata` | 64MB | ★ |
| 56 | `sysdumpdb` | 10MB | ★ |
| 73 | `ise_a` | 4MB | ★ |
| 74 | `ise_b` | 4MB | ★ |
| 75 | `isedata` | 34MB | ★ |
| 76 | `userdata` | 110966MB | — |

---

## 緊急時のフローチャート

```
端末が起動しない
       │
       ▼
BootROM モードに入れるか？
       │
       ├─ No ──▶ BootROM に入る方法 を再試行
       │          ・USB ケーブルを変える
       │          ・USB ポートを変える（背面優先）
       │          ・ドライバを再インストール
       │
       └─ Yes
              │
              ▼
        どの症状か？
              │
              ├─ NO VALID OS FOUND!!! ──▶ パターンA
              ├─ 再起動ループ          ──▶ パターンA
              ├─ 画面が真っ暗          ──▶ パターンC
              ├─ カーネルパニック      ──▶ パターンA
              └─ その他                ──▶ パターンC（完全純正）
```

---

## 復旧コマンドが失敗する場合

### `Write Part Done` が表示されない

- ファイルサイズが正しいか確認（`dir <ファイル名>`）
- `spd_dump` のログに `FDL2: incompatible partition` が出ていても
  **正常**（警告のみ）
- `Connection failed` が出た場合は BootROM モードに入れていない

### `Permission denied` や `File not found`

- コマンドプロンプトのカレントディレクトリが `C:\ums9620_ZTE_universal`
  になっているか確認
- ファイル名の打ち間違い（特に `uboot_b.bin` と `uboot_bak.bin` の区別）

### 書き込み後も起動しない

- 書き込んだファイルのサイズと `target` が一致しているか確認
- `vbmeta_b` も純正に戻す（パターンC）
- `splloader` が壊れている可能性 → パターンC に加えて `splloader` も書き戻す

---

## OTA 更新についての注意（再掲）

**OTA 更新は推奨しません**。理由:

1. `uboot_b` の magic64 パッチが上書きされ、起動不能になる可能性
2. OTA 適用前に ZTE の整合性チェックで弾かれる可能性
3. 更新後、再度 Root 化する場合は**新しいファームウェアで
   オフセットを再検証**する必要がある

どうしても OTA を適用したい場合は、**パターンC（完全純正復旧）** を
実行してから OTA を適用し、その後で `docs/02` の手順を
**新しいファームウェア向けに再検証**してください。

---

## 参考

- [TomKing062/CVE-2022-38694_unlock_bootloader](https://github.com/TomKing062/CVE-2022-38694_unlock_bootloader) — BLU パッケージ（`docs/01` で使用）
- [TheGammaSqueeze/UnisocBypass](https://github.com/TheGammaSqueeze/UnisocBypass) — magic64 パッケージャー（`docs/02` で使用）
- [KernelSU-Next/KernelSU-Next](https://github.com/KernelSU-Next/KernelSU-Next) — LKM Root

