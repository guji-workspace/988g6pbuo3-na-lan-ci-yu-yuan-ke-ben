# 172:6 对位回退（cv v0.12.32 → v0.12.36 试跑，12-25）

**现象**：同一份切分（172 页第 6 列，框逐格同），换 cv 后 char_decide 变了：
- v0.12.32（g4cuts8 包，中心库 `cv0.12.32-c2-g3-g4cuts8-1225`）：4 天、6 莫 match_ref 放行，对图正确（图上格 3 憤、4 天、5 涯、6 莫、7 浪、8 愁…）。
- v0.12.36 试跑：3 天（p_ref）、7 愁（context）放行，都在错格；4、6 不再放行。

**对比图**：`对比图.png`（左 v0.12.32，右 v0.12.36；格号标在框右，字后带「?」＝未放行）。

**目录**：
- `cv0.12.32-g4cuts8/`、`cv0.12.36-试跑/`：这一页的 align_ref、context_decide、char_decide、cell_state、cell_shrink 产物（文件名去掉了页号 p0172）。切分（cell_shrink）两版框逐格相同。
- `配置/`：当时的册 yaml（books-01.yaml）、page_switches.jsonl、corpus 钉子账（corpus-pins-01.json；`legacy_token` 只是旧钉标记，不是凭据）。

**复现**（书仓根目录、册 01、数据目录 `/root/.guji-data/main/988g6pbuo3/`，要先 `guji decision pull 988g6pbuo3 -w .` 刷人裁缓存）：
- 环境：`GUJI_ACTOR=<你>`、`GUJI_WORKSPACE=$PWD`、`GUJI_GLYPH_DB=$PWD/output/glyph.db`、`GUJI_DEBRIS_ORIG=1`、`GUJI_AUTO_BACKFILL=0`、`PYTHONPATH=<manager 0.8.153>:<cv 检出>:/tmp/skl_site`（sklearn 1.9.1 解到 /tmp/skl_site）、`OMP_NUM_THREADS=1`；v0.12.36 试跑额外 `GUJI_CORPUS_DRIFT=warn`（本机没有底库 b49，册仍钉 b48，警告只剩 `repo:config/near_groups/wenyi.json`）；**不要设 `GUJI_FEEDBACK_DIR`**。
- 产物目录：拿 g4cuts8 包当底（`guji products pack list 01` 找标签 `cv0.12.32-c2-g3-g4cuts8-1225`，再 `guji products pack fetch 01 …  --to /tmp/prodX`，具体参数以 `guji products -h` 为准，我没在这里重新试过）；`GUJI_PRODUCTS_DIR=/tmp/prodX`，`products/01` 软链指向它。
- 只重跑 char_decide 一带：`python tools/align_gap_patch.py pipeline guji_default 01 --pages 172 --from align_ref --to char_decide --no-pack --jobs 1 --no-isolate-steps -w .`（cv 检出换成 v0.12.36 即得试跑结果；172 页不在 edge_expand 页表里，不会 StaleRender）。全册当时的差异只有这一列：全册放行 28349＝28349，框全同。
- 本册没有 AI 级判字；这列 g4cuts8 里的放行通道：4 天、6 莫 match_ref。
- 我试过只改切线（把前三格界线按墨隙调正）想绕开，对位更乱，已撤销，没有留在任何钉子里。
