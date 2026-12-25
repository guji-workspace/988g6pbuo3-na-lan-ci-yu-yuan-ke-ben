# 172:6 对位「回退」——更正：不是 cv 版本回退，是试跑输入不对（12-25）

**结论先说**：v0.12.36 没有回退。我之前报的「172:6 回退」是试跑的输入和包里的不一致造成的，**用 v0.12.32 自己重算也会得到同样的错读**（见下，`cv0.12.32-旧切分重算glyph_match/`）。CV0 那条「先不落」的限制不该因此挂着。

## 原因
g4cuts8 包里 172 页的 row_segment／cell_shrink 是**旧切分**（第 6 列前几格 y：34–62、76–89、94–150、156–201…，首字「已」被劈成两格，格 3＝憤、格 4＝天）。而工作区共享的字图缓存 `cache/01/char_patch/` 里 172 页的字图是**另一次跑出来的新切分**的（格 1＝已、格 2＝慣、格 3＝天、格 4＝涯…；用 v0.12.32 现在从 row_segment 重切就是这个结果，`cv0.12.32-新切分重跑/`）。glyph_match 按格号去缓存取字图，于是旧格号 4 拿到的是「涯」的图（读成「薩」），格 3 拿到「天」，对位自然错开一格。包本身自洽（它的 glyph_match 当年读的是配套字图），所以 CV4 用包重算零差异；我的试跑是在本机缓存上从 glyph_match 起重算，读到了不配套的字图。
- 证据：prod48（g4cuts8 内容）只从 glyph_match 起、用 **v0.12.32** 重算 172 页：`3:天 4:薩? 5:草? 6:言? 7:愁`，与 v0.12.36 试跑逐格相同（`cv0.12.32-旧切分重算glyph_match/char_decide.json`）。
- 试跑的 cv 检出：v0.12.36，`git rev-parse HEAD` ＝ b83fb4f4433c47eab2e416dd51a96168243d8fb9。
- 试跑 172 页 glyph_match 的 db_fingerprint ＝ glyph-3616e239532664ff，与包里一致（库没问题）。
- 试跑做了什么：v0.12.35 从 align_ref 起、再 v0.12.36 从 glyph_match 起；**172 页没有重算 row_segment／cell_shrink**（框和包逐格相同）；强制从 column_warp 重跑的 15 页里没有 172。我后来在另一个产物目录里试过 172:6 切线钉（已撤，钉子账没留），那次跑把缓存里 172 页的字图又覆盖了一遍；试跑结果在那之前，不受影响，但缓存里 172 页字图现在是我后来重切后的（已按下面第 2 条重切回正常）。

## 现状与建议
1. 172 页新切分（`cv0.12.32-新切分重跑/`）：第 6 列 1 已？2 慣 3 天 4 涯 5 莫 6 浪 7 愁 8 寒 9 雲，除首字待审外全放行且对图；其余列同包。包里的旧切分是过期的，正式包重切 172 页即可（格号 1–8 左右会整体前移一格，要按框重挂人裁）。
2. 提醒：包里的「cell_shrink／字图」可能和工作区缓存不配套；换机或换缓存目录重算时，要先让 cell_shrink 重新出字图（`--from cell_shrink`）。本册全册 v0.12.36 试跑只有 172:6 一处读出差异，说明其他页是配套的。

## 目录
- `cv0.12.32-g4cuts8/`：包里的 172 页产物（旧切分，配套字图）。
- `cv0.12.36-试跑/`：试跑产物（含 glyph_match）。
- `cv0.12.32-旧切分重算glyph_match/`：g4cuts8 内容＋v0.12.32 从 glyph_match 起重算（复现错读，说明与版本无关）。
- `cv0.12.32-新切分重跑/`：v0.12.32 从 row_segment 起重切＋重算 172 页（读对）。
- `配置/`：册 yaml、page_switches、corpus 钉子账；`对比图.png`：左 g4cuts8，右 v0.12.36 试跑（旧）。
- 复现环境：`GUJI_DEBRIS_ORIG=1`、`GUJI_CORPUS_DRIFT=warn`（本机无 b49，册仍钉 b48）、不设 `GUJI_FEEDBACK_DIR`；`python tools/align_gap_patch.py pipeline guji_default 01 --pages 172 --from glyph_match --force --to char_decide --no-pack --jobs 1 --no-isolate-steps -w .`。

## 现场取证（12-25 07:10 LA 前后，CV4 要求；先说清哪些是现状、哪些是复现）

**重要局限：出错那一刻的现场已经没了。** 错读发生在 06:19–06:31 的试跑（cv v0.12.36）和我随后的 172:6 实验钉期间；07:03–07:04 我又用新一轮 row_segment 把共享缓存 `cache/01/char_patch` 里 172 页字图重写过一次，页戳也随之变了。以下文件都在 `现场取证/`：

| 文件 | 性质 | 内容 |
|---|---|---|
| `现状_stamps_p0172.json` | 现状（07:04 后） | 共享缓存页戳 p0172 = `4cee1cd7…(= g4cuts8 包 cell_shrink/p0172.json 的 sha256)+b4f98e1bba9e5f3c`，与包里 manifest 最后一行 `images.char_patch` 相符 |
| `现状_g4cuts8包_cell_shrink_manifest_p0172最后一行.json` | 现状 | p0172 在 manifest 里共 6 行（第 172/354/530/709/885/1025 行），最后一行 sha256 `4cee1cd7…`，images `{char_patch: b4f98e1bba9e5f3c}` |
| `现状_文件时间.txt` | 现状 | `_stamps.json` 与 172 页几张字图（p0172c01s1、c06s1、c06s4）的修改时间都是 07:04:36–38，即现缓存是 07:04 重写后的 |
| `cache-verify-172-full-现状.txt` | 现状 | `guji cache verify --book 01 --pages 172 --full`（GUJI_PRODUCTS_DIR=/tmp/prod48）：7 列抽查全部对得上，bad_columns 0。不带 `--full` 时是「页戳信任」，直接不抽查 |
| `试跑环境.txt` | 当时环境（凭记录） | 试跑未设 GUJI_CACHE_DIR（用工作区 `cache/`）；GUJI_PRODUCTS_DIR 指向各自的复制产物（/tmp/pc0..2），工作区 `products/01` 软链当时与现在都指向 /tmp/prod47/01（并非试跑所用目录，也不是 prod48） |
| `复现_cache-verify-旧包配新字图.txt` | 复现尝试（**不成立，勿当结论**） | 我在 /tmp/prodR（=prod48 旧包）+ /tmp/cacheR（放 cacheF 里新切出的 172 页字图）上跑 verify，仍报「页戳信任 1 页」、无坏列。但这份复现的页戳是我从 cacheF 复制的，它写的是旧包的 sha，等于人为让页戳对上，所以只能说明「页戳对得上就不抽查」，没复现出当时页戳与字图不配的状态 |

**我的判断（未证实）：** 当时共享缓存里 172 页字图是较新的切分写的，而试跑读的是旧包的 cell_shrink。页戳按「cell_shrink 的 sha＋字图哈希」记，若字图被另一次运行重写却没连带改页戳（或页戳被直接信任、不抽查），读字图时就拦不住。我没有证据说明当时页戳具体是什么值；若 CV4 想真复现，需要：旧包 + 缓存里放另一种切分写的字图 + 保留原页戳，再跑 glyph_match。全册强制重切（独立缓存 /tmp/cacheF）完成后，我会再用 172 页的新旧两版各做一次，把前后页戳一并存进这里。
