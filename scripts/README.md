# scripts/

このフォルダには、Root 化作業を安全に進めるための補助スクリプトが入っています。

## 一覧

| ファイル | 用途 | 実行タイミング |
|---|---|---|
| `verify_offsets.py` | `uboot_b.bin` のパッチオフセット妥当性チェック | `magic_pack_ums9620.py` を実行する**前** |

## verify_offsets.py

### これは何？

`magic64` でパッチを当てる**前**に、対象オフセットに
「期待通りの命令ワードが入っているか」を確認する安全チェック用スクリプトです。

- オフセットが正しい → `[OK]` → パッチ生成に進んでOK
- オフセットがずれている → `[MISMATCH]` → **パッチを当ててはいけない**
  （`docs/04_OFFSET_FINDING.md` で再特定）

### 使い方

`C:\ums9620_ZTE_universal`（`uboot_b.bin` があるフォルダ）で:

```cmd
python verify_offsets.py uboot_b.bin
