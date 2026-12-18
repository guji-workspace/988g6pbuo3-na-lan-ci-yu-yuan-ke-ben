# 988g6pbuo3-na-lan-ci-yu-yuan-ke-ben

納蘭詞（清光緒六年許增娛園刊榆園叢刻本）整理书仓。仓根即工作区，工作区 id＝Book ID `988g6pbuo3`。

- Work：`d59f2mxg5iip` 納蘭詞（納蘭性德，清）；Book：`988g6pbuo3`（book-index，故宮藏 贈善026679）。
- 内容：納蘭性德词集，五卷＋補遺一卷，序跋（楊序、吳序、趙序、周序等）在前。识典站标「光緒六年娛園刻本」，全书约 3.4 万字。
- 流程：照 `open-guji/guji-agent` 的新书流程（`plugins/guji/knowledge/1-新书启动/主流程.md`）；当前状态看 `开书进度.yaml`，决定看 `经验/决定记录.md`。

## 目录

| 路径 | 内容 |
|---|---|
| `开书进度.yaml` | 开书各小步状态、授权、等人的事 |
| `参校本/识典/` | 识典古籍（book 7439006827880120357，version 2）取得的 OCR 粗校文本、书页图、清点与采集脚本，见该目录 README |
| `经验/` | 开书经验、决定记录、实验记录（规范见 guji-agent `书仓目录规范.md`） |
| `tools/` | 本书专用脚本 |

## 新会话怎么起

1. 读 guji-agent 的 `knowledge/主流程.md`、`总则.md`、`1-新书启动/主流程.md`。
2. 读本仓 `开书进度.yaml`、`经验/开书经验.md`、`经验/决定记录.md`。
3. 原图在 R2（`guji source pull`），整理本与册配置在中心库（`guji db pull`）；令牌不进仓。

## 经验

见 [经验/README.md](经验/README.md)。
