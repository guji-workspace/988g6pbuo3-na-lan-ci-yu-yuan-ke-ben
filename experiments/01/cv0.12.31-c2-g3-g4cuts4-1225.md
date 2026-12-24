# cv0.12.31-c2-g3-g4cuts4-1225

## 摘要

（存包时没给 `--summary`）

**各步运行**（产物 manifest，最近一轮先后）：

| 步 | 页 | cv | 最后一轮起 → 止（洛杉矶） | 耗时合计 |
|---|---|---|---|---|
| page_survey | 176 | 0.11.29 | 12-18 00:07 → 12-18 22:20 | 0.1 分 |
| invert_detect | 176 | 0.11.29 | 12-18 00:07 → 12-18 22:20 | 0.3 分 |
| glyph_candidate | 176 | 0.12.20.dev63+gc393fa85425b | 12-23 16:27 → 12-23 19:27 | 3.6 分 |
| border_detect | 176 | 0.11.29、0.12.20、0.12.20.dev63+gc393fa85425b | 12-18 00:07 → 12-24 03:39 | 6.5 分 |
| border_detect_gate | 176 | 0.11.29、0.12.20、0.12.20.dev63+gc393fa85425b | 12-18 00:09 → 12-24 03:39 | 0.6 分 |
| seal_detect | 176 | 0.11.29、0.12.20、0.12.20.dev63+gc393fa85425b | 12-18 00:09 → 12-24 03:39 | 0.8 分 |
| column_warp | 176 | 0.12.20、0.12.31 | 12-24 01:50 → 12-24 14:50 | 2.0 分 |
| column_band | 176 | 0.12.31 | 12-24 14:29 → 12-24 14:50 | 0.3 分 |
| column_end | 176 | 0.12.31 | 12-24 14:29 → 12-24 14:50 | 0.3 分 |
| column_geometry | 176 | 0.12.31 | 12-24 14:29 → 12-24 14:50 | 0.1 分 |
| row_segment | 176 | 0.12.31 | 12-24 14:29 → 12-24 14:50 | 3.9 分 |
| cell_shrink | 176 | 0.12.31 | 12-24 14:30 → 12-24 14:50 | 2.9 分 |
| cut_gate | 176 | 0.12.31 | 12-24 14:31 → 12-24 14:50 | 3.7 分 |
| glyph_match | 176 | 0.12.31 | 12-24 14:33 → 12-24 14:51 | 29.0 分 |
| glyph_near | 176 | 0.12.31 | 12-24 14:42 → 12-24 14:51 | 7.0 分 |
| rare_candidates | 176 | 0.12.31 | 12-24 14:44 → 12-24 14:51 | 4.7 分 |
| cell_traits | 176 | 0.12.31 | 12-24 14:45 → 12-24 14:51 | 0.8 分 |
| glyph_analyzer | 176 | 0.12.31 | 12-24 14:46 → 12-24 14:51 | 0.6 分 |
| align_ref | 176 | 0.12.31 | 12-24 14:46 → 12-24 14:51 | 0.0 分 |
| context_decide | 176 | 0.12.31 | 12-24 14:46 → 12-24 14:51 | 0.2 分 |
| cell_state | 176 | 0.12.31 | 12-24 14:46 → 12-24 14:51 | 0.5 分 |
| group_decision | 176 | 0.12.31 | 12-24 14:46 → 12-24 14:51 | 0.1 分 |
| char_decide | 176 | 0.12.31 | 12-24 14:46 → 12-24 14:51 | 5.5 分 |
| decide_gate | 176 | 0.12.31 | 12-24 14:48 → 12-24 14:51 | 0.1 分 |

## 基本信息

- 册：01
- 存包：2026-12-24T22:53:48Z；说明：v0.12.31 从 column_band 全册重跑（语料钉 v2 对不上新底库，GUJI_CORPUS_DRIFT=warn）；9/49/107/109/137 页从 column_warp 补跑；不标 main
- 基线（存包时该册的 main）：—
- 包：`products/988g6pbuo3/01/cv0.12.31-c2-g3-g4cuts4-1225`（4252 个文件，37.3 MB）；取回 `guji products pack fetch 01 --label cv0.12.31-c2-g3-g4cuts4-1225 --to <目录>`

## 版本

| cv | cv commit | 语料库 | 底库 | 字形库钉号 | 人裁指纹 | 中心库 rev（seed_admit 跑时） |
|---|---|---|---|---|---|---|
| 0.12.31 | 93767d09b63a | 2 | — | 3 | — | 988g6pbuo3@main:3673426 |

## 册配置（存包时）

```yaml
id: '01'
title: 納蘭詞（清光緒六年許增娛園刊榆園叢刻本）
edition: keben
raw_dir: data_full/01
raw_pattern: '{page}.png'
expected_cols: 12
chars_per_line: 23
glyph_pin: 3
top_band_frac: 0.4
period_prior: 49
dev_set: [3, 10, 35, 60, 100, 140, 170]
page_kinds:
  cover: [1, 2, 3, 176]
  body: [7, 13, 37]
ink: {}
references:
  - file: shidian_nalan_page.txt
    label: shidian
    form: text
    punct: modern
    script: trad
    accuracy: low
    accuracy_evidence: "识典站标粗校 OCR 稿，不分列、只有半叶页标记；只抽看第 118–120 页与第 2 页对图，牌记『八月』被录成『六月』，未逐页核"
reference_profile: text
corpus: 2
page_switches: page_switches.jsonl
params:
  border_detect:
    col_kind_pages: {39: {1: body}}
    expected_cols_pages: {5: 8, 23: 10, 137: 12, 159: 12}
    vline_overrides:
      5: [16, 88, 159, 231, 302, 374, 445, 517, 588]
      23: [28, 100, 170, 242, 312, 384, 454, 526, 596, 668, 738]
      97: [27.5, 98.8, 170.1, 241.2, 313.0, 384.6, 455.8, 526.5, 597.3, 668.0, 738.6, 809.1, 882]
      137: [26, 98, 170, 242, 314, 386, 458, 530, 602, 674, 746, 818, 890]
      159: [15, 87, 161, 228, 299, 371, 425, 514, 585, 647, 730, 793, 867]
  border_detect_gate:
    expected_cols_pages: {5: 8, 23: 10, 137: 12, 159: 12}
  column_geometry:   # 原写在旧名 column_gate: 下（开关清理 B0 12-23 改写）
    expected_cols_pages: {5: 8, 23: 10, 137: 12, 159: 12}
  cut_gate:
    expected_cols_pages: {5: 8, 23: 10, 137: 12, 159: 12}
  char_decide:
    p_ref_admit: true
    p_ref_adjacent: true
  align_ref:
    page_pins: page_pins.jsonl
    replace_max_len: 400
    replace_edge_relax: both
  cell_shrink:
    inner_frame_cut: false
```

## 前后对比

（存包时没给 `--report <diff 目录>`）

## 记事

