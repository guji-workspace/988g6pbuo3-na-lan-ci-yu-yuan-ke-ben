#!/usr/bin/env python3
"""把 参校本/识典/text/纳兰词_识典_全文.txt 做成页级整理本 corpus/shidian_nalan_page.txt 和页钉位 page_pins.jsonl。

整理本格式：每个识典页一段，`#@ SDGJ-7439006827880120357 <识典页号> h0` 开头，其后每个识典文本行一行
（不分列：识典只有页标记，没有列断）。〔注〕行写成 <…>；标题标记（# ## ### >）去掉。
页钉位：我们的页 p（1＝书衣，2..175＝174 个半叶，176＝封底）↔ 识典页 p-1；书衣、封底不钉。
用法：python3 tools/make_shidian_page_corpus.py <输出目录>（目录里写 shidian_nalan_page.txt、page_pins.jsonl）"""
import json, re, sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "参校本/识典/text/纳兰词_识典_全文.txt"
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
text = SRC.read_text(encoding="utf-8")
parts = re.split(r"〔頁(\d+)〕\n", text)
pages = {int(parts[i]): parts[i + 1] for i in range(1, len(parts), 2)}
assert sorted(pages) == list(range(1, 175)), "识典页应为 1..174"
SRCID = "SDGJ-7439006827880120357"
lines, pins = [], []
for k in range(1, 175):
    head = f"{SRCID} {k} h0"
    lines.append("#@ " + head)
    for ln in pages[k].split("\n"):
        ln = ln.rstrip()
        if not ln:
            continue
        if ln.startswith("〔注〕"):
            ln = "<" + ln[len("〔注〕"):].strip() + ">"
        else:
            ln = re.sub(r"^(#{1,3} |> )", "", ln)
        lines.append(ln)
    pins.append({"book": "01", "page": k + 1, "head": head})
(out / "shidian_nalan_page.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
(out / "page_pins.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in pins), encoding="utf-8")
print(len(lines), "行", len(pins), "钉")
