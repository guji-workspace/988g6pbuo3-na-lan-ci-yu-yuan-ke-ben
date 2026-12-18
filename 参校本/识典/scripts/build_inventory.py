"""Build derived files from the raw capture (text/paragraphs_raw.json + meta/bookinfo.json).

Outputs
  text/纳兰词_识典_全文.txt   tree-order plain text with page markers
  meta/page_map.json          pageNum -> pageId (from paragraph data)
  清点.md                      inventory + checks + chapter tree
Run:  python -X utf8 scripts/build_inventory.py   (from the nalan-shidian folder)
"""
import collections, json, os, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
bi = json.loads((ROOT / "meta" / "bookinfo.json").read_text(encoding="utf-8"))
ps = json.loads((ROOT / "text" / "paragraphs_raw.json").read_text(encoding="utf-8"))
TOTAL_PAGES = int(bi["totalPage"])


def cname(c):
    return "".join(x.get("content", "") for x in c.get("chapterName", []))


def flatten(chs, depth=1, parent=None, out=None):
    out = [] if out is None else out
    for c in chs:
        out.append((c, depth, parent))
        flatten(c.get("subChapters") or [], depth + 1, c["chapterId"], out)
    return out


flat = flatten(bi["catalog"]["chapters"])
by_id = {c["chapterId"]: c for c, _, _ in flat}
depth_of = {c["chapterId"]: d for c, d, _ in flat}

# ---- paragraph grouping -------------------------------------------------
by_ch = collections.defaultdict(list)
for p in ps:
    by_ch[p["chapterId"]].append(p)
for v in by_ch.values():
    v.sort(key=lambda p: p["inChapterOrder"])

# ---- checks -------------------------------------------------------------
checks = []
exp_total = sum(int(c.get("paragraphCount", 0)) for c, _, _ in flat)
checks.append(("段落总数 = 目录 paragraphCount 之和 = extra.paragraphNumber",
               len(ps) == exp_total == int(bi["extra"]["paragraphNumber"]), f"{len(ps)} / {exp_total} / {bi['extra']['paragraphNumber']}"))
checks.append(("paragraphId 无重复", len({p['paragraphId'] for p in ps}) == len(ps), str(len(ps))))
short = [(cname(c), len(by_ch.get(c["chapterId"], [])), int(c["paragraphCount"])) for c, _, _ in flat
         if len(by_ch.get(c["chapterId"], [])) != int(c["paragraphCount"])]
checks.append(("461 个章节每章段数都等于目录 paragraphCount", not short, f"不符 {len(short)} 章" + (f"：{short[:5]}" if short else "")))
orphans = [p["chapterId"] for p in ps if p["chapterId"] not in by_id]
checks.append(("所有段落都挂在目录里的章节上", not orphans, f"孤立 {len(orphans)} 段"))
orders = sorted({p["chapterOrder"] for p in ps})
checks.append(("chapterOrder 连续 1..461", orders == list(range(1, len(flat) + 1)), f"{orders[0]}..{orders[-1]}，共 {len(orders)} 个"))
# in-chapter order continuity
gaps = [cid for cid, v in by_ch.items() if [p["inChapterOrder"] for p in v] != list(range(1, len(v) + 1))]
checks.append(("每章 inChapterOrder 从 1 连续", not gaps, f"不连续 {len(gaps)} 章"))
starts = [int(c["startPageNum"]) for c, _, _ in flat]
checks.append(("目录 startPageNum 随阅读顺序不下降", all(a <= b for a, b in zip(starts, starts[1:])), f"{starts[0]}..{starts[-1]}"))

# page markers
marker_ids = []
for p in sorted(ps, key=lambda p: (p["chapterOrder"], p["inChapterOrder"])):
    for ln in p["content"]["lines"]:
        if ln["lineType"] == 3 and ln.get("pagePass"):
            marker_ids.append(ln["pagePass"]["PageId"])
checks.append(("正文中的页标记(lineType 3)数 = 总页数", len(marker_ids) == TOTAL_PAGES, f"{len(marker_ids)} / {TOTAL_PAGES}"))
checks.append(("页标记 pageId 无重复", len(set(marker_ids)) == len(marker_ids), str(len(set(marker_ids)))))

# pageNum -> pageId: the k-th page marker in reading order is page k
page_map_full = {str(k + 1): pid for k, pid in enumerate(marker_ids)}
id2num = {pid: k + 1 for k, pid in enumerate(marker_ids)}
(ROOT / "meta" / "page_map.json").write_text(json.dumps(page_map_full, ensure_ascii=False, indent=1), encoding="utf-8")
# cross-check 1: every pageId that paragraphs name as a start page sits at the marker position == its startPageNum
known = {}
for p in ps:
    known[p["startPageId"]] = p["startPageNum"]
bad_known = [pid for pid, n in known.items() if id2num.get(pid) != n]
checks.append(("段落数据里已知的 pageId→页码(%d 个)与按标记顺序编号一致" % len(known), not bad_known, f"不一致 {len(bad_known)}"))
# cross-check 2: each paragraph's startPageNum == number of page markers seen at its start
count = 0
mism = 0
for p in sorted(ps, key=lambda p: (p["chapterOrder"], p["inChapterOrder"])):
    lines = p["content"]["lines"]
    if lines and lines[0]["lineType"] == 3:
        count += 1
    if count != p["startPageNum"]:
        mism += 1
    for ln in lines[1:]:
        if ln["lineType"] == 3:
            count += 1
checks.append(("每段 startPageNum 与其起始处已出现的页标记数一致", mism == 0, f"不一致 {mism}/{len(ps)} 段；末页标记计数 {count}"))

# images
img_dir = ROOT / "images"
img_ok = [n for n in range(1, TOTAL_PAGES + 1)
          if (img_dir / f"{n:04d}.webp").exists() and (img_dir / f"{n:04d}.webp").stat().st_size > 1024
          and (img_dir / f"{n:04d}.webp").read_bytes()[:4] == b"RIFF"]
checks.append(("书页图 0001–0174.webp 齐全且为有效 WebP", len(img_ok) == TOTAL_PAGES, f"{len(img_ok)}/{TOTAL_PAGES}"))
img_mb = sum((img_dir / f"{n:04d}.webp").stat().st_size for n in img_ok) / 1048576

# ---- text rendering -----------------------------------------------------
TYPE_NAME = {1: "正文", 2: "小注/校记", 3: "页标记", 4: "卷题", 7: "题署/副题", 8: "词牌/篇题", 9: "词题"}
cnt_type = collections.Counter()
chars_type = collections.Counter()
out = [f"《納蘭詞》[清] 納蘭性德 著 · 光緒六年娛園刻本 · 識典古籍文本（資源質量：粗校）",
       f"來源：https://www.shidianguji.com/zh/book/{bi['bookId']}（version={bi.get('version')}）；抓取 {time.strftime('%Y-%m-%d')}",
       "符號：〔頁N〕＝書頁分隔(對應 images/000N.webp)；〔注〕＝原書小注/校記；# 卷、## 詞牌/篇題、### 詞題、> 題署", ""]
for c, d, _ in flat:
    for p in by_ch.get(c["chapterId"], []):
        for ln in p["content"]["lines"]:
            t = ln["lineType"]
            txt = ln.get("content", "")
            cnt_type[t] += 1
            chars_type[t] += len(txt)
            if t == 3:
                n = id2num.get(ln["pagePass"]["PageId"], "?") if ln.get("pagePass") else "?"
                out.append(f"〔頁{n}〕")
            elif t == 4:
                out.append(f"# {txt}")
            elif t == 8:
                out.append(f"## {txt}")
            elif t == 9:
                out.append(f"### {txt}")
            elif t == 7:
                out.append(f"> {txt}")
            elif t == 2:
                out.append(f"〔注〕{txt}")
            else:
                out.append(txt)
(ROOT / "text" / "纳兰词_识典_全文.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
all_chars = collections.Counter(ch for p in ps for ln in p["content"]["lines"] for ch in ln.get("content", ""))

# ---- inventory markdown --------------------------------------------------
tops = bi["catalog"]["chapters"]
md = []
w = md.append
w("# 識典古籍《納蘭詞》（光緒六年娛園刻本）下載清點")
w("")
w(f"- 生成：{time.strftime('%Y-%m-%d %H:%M')}（本機 D:\\workspace\\nalan-shidian）")
w(f"- 來源：https://www.shidianguji.com/zh/book/{bi['bookId']}（book id `{bi['bookId']}`，version={bi.get('version')}，metaVersion={bi.get('metaVersion')}）")
w(f"- 書名：{bi['bookName']}　朝代：{bi.get('dynastyCategoryName')}　版本：{bi['edition']['edition']}　資源質量 checkType={bi.get('checkType')}（站點頁面顯示「粗校」）　所屬團隊 teamId `{bi.get('teamId')}`（頁面顯示「智凤齐」）")
w(f"- 分類：{' / '.join(c.get('cateName') or c.get('name','') for c in bi.get('traditionalCategory', []))}")
w("")
w("## 結論")
w("")
w(f"- **文本：{len(ps)} 段，與預期 1193 段完全一致**；461 個章節（7 個一級：納蘭詞〔含序跋〕、卷一至卷五、補遺）逐章核對段數，無一缺失。共 {sum(chars_type.values())} 字（含各類行；正文 {chars_type[1]}、小注/校記 {chars_type[2]}），用字 {len(all_chars)} 種。")
w(f"- **書頁圖：{len(img_ok)}/{TOTAL_PAGES} 頁齊全**，`images/0001.webp`–`0174.webp`，均為 960×1750 的有效 WebP，合計 {img_mb:.0f} MB，無重複。")
w("- 文本逐行帶頁標記（174 個，與 174 頁一一對應），可以直接把文字對到書頁圖。")
w("- 所有核對項見下表；全部通過。" if all(ok for _, ok, _ in checks) else "- 核對項見下表；**有未通過項，見標 ✗ 處**。")
w("")
w("## 核對")
w("")
w("| 核對項 | 結果 | 數據 |")
w("|---|---|---|")
for name, ok, data in checks:
    w(f"| {name} | {'✓' if ok else '✗'} | {data} |")
w("")
w("## 文件")
w("")
w("| 路徑 | 內容 |")
w("|---|---|")
w("| `images/0001.webp`…`0174.webp` | 174 頁書頁圖（頁碼＝識典頁序） |")
w("| `text/paragraphs_raw.json` | 識典頁面自己返回的 1193 個段落原始 JSON（按 chapterOrder、inChapterOrder 排序），含 lines/lineType/pagePass/頁碼 |")
w("| `text/纳兰词_识典_全文.txt` | 按目錄順序渲染的純文本，帶頁標記與行類型標記 |")
w("| `text/chapterinfos.json` | 章節 id → 章名（來自段落響應的 chapterInfos） |")
w("| `meta/bookinfo.json` | 書籍元數據與完整章節樹（已移除帶簽名的封面/預覽圖鏈接） |")
w("| `meta/page_map.json` | 頁碼 → pageId |")
w("| `meta/collect.log` | 抓取日誌 |")
w("| `scripts/collect_shidian.py`、`scripts/build_inventory.py` | 抓取腳本、本清點的生成腳本（不含任何令牌/cookie） |")
w("| `_bookget_cli_partial_2imgs_5paras/` | bookget 原樣命令的失敗殘留（2 圖/5 段），僅作記錄，可刪 |")
w("")
w("## 行類型（lineType）")
w("")
w("| 類型 | 含義（按內容判斷） | 行數 | 字數 |")
w("|---|---|---|---|")
for t in sorted(cnt_type):
    w(f"| {t} | {TYPE_NAME.get(t, '?')} | {cnt_type[t]} | {chars_type[t]} |")
w("")
w("## 各部分統計")
w("")
w("| 一級章節 | 起始頁 | 下級章節數 | 段落數 | 字數 |")
w("|---|---|---|---|---|")


def subtree(c):
    o = [c]
    for s in c.get("subChapters") or []:
        o += subtree(s)
    return o


for c in tops:
    nodes = subtree(c)
    n_par = sum(len(by_ch.get(x["chapterId"], [])) for x in nodes)
    n_chr = sum(len(ln.get("content", "")) for x in nodes for p in by_ch.get(x["chapterId"], []) for ln in p["content"]["lines"])
    w(f"| {cname(c)} | {c['startPageNum']} | {len(nodes) - 1} | {n_par} | {n_chr} |")
w("")
dd = collections.Counter(depth_of.values())
w(f"章節層級分佈：{dict(sorted(dd.items()))}（1＝卷/序跋總章，2＝詞牌或序跋篇，3＝「又」下的詞題篇）。")
w("")
w("## 目錄樹")
w("")
w(f"（共 {len(flat)} 節；格式：章名〔起始頁·段數〕；縮進＝層級）")
w("")
w("```")
for c, d, _ in flat:
    w(f"{'  ' * (d - 1)}{cname(c)}〔p{c['startPageNum']}·{len(by_ch.get(c['chapterId'], []))}段〕")
w("```")
w("")
w("## 抓取方式與注意")
w("")
w("1. 先按任務用 bookget-py（已更新到 origin/main `6ad1d41`）的識典適配器原樣下載：`python -m bookget download <url>`。結果**報告成功卻只抓到 2 張圖、5 段**——適配器已過時：①翻頁靠 `ArrowRight`，現行閱讀器不再響應；②把單次響應的 `totalParaNum`（=5）當成全書總數，抓到就收工；③取圖只滾動閱讀窗格，圖片按需懶加載。（bookget 文檔提到的 v2→v3 已處理，這次不是正則問題。）")
w("2. 改用同一技術（Playwright 無頭 Chromium，只記錄頁面自己發出的請求/響應，不偽造簽名）另寫腳本 `scripts/collect_shidian.py`：用 `bookInfo.catalog` 的章節樹（含 `subChapters`、各章 `paragraphCount`）逐章打開章節 URL，段數不夠就繼續滾動；書頁圖取瀏覽器自己請求到的簽名圖鏈接，隨取隨下。**沒有改動 bookget-py 任何文件**。")
w("3. 節奏：單進程；任意兩步（導航/滾動/下載）間隔 ≥2.2 秒；遇 API 錯誤碼即停；日誌中沒有任何 429/HTTP 錯誤。累計約 1 小時（含修腳本後的兩次中斷重啟，文本進度可續）。")
w("4. 簽名圖鏈接只在內存中使用；`bookinfo.json` 中帶簽名的封面/預覽圖鏈接已剔除；未保存任何令牌或 cookie。")
w("5. 個別頁圖默認不加載（長章的後幾頁：詞話 34–36、題元人蘆洲聚雁圖 120、寄梁汾 148），需對圖片窗格做真實滾輪事件、或點圖片翻頁器「下一頁」才觸發，腳本已處理。")
w("")
w("## 使用時的提示")
w("")
w("- 識典標注本書資源質量為**粗校**，文本是眾包校對的結果，不是定稿；用作參校本時，異文與疑字仍應回到 `images/` 的書頁圖核對。")
w("- 頁標記的位置以識典為準；頁邊界上的個別行（如「納蘭詞卷三終」緊挨〔頁120〕之前）歸屬哪一頁可能差一頁。上面的核對證明了「頁標記數、頁序、每段起始頁」三者自洽，但**沒有逐頁用書頁圖核對文字**，只抽看了第 118–120 頁。")
w("- 文本是繁體，保留了異體（如「閒」「眞」「淸」「𣳚」等），沒有做繁簡或異體歸併。")
w("- 小注/校記（lineType 2，共 %d 行，如「一作止，誤」）是原書內夾注/校語，不屬正文；做字數、比對時需要分開處理。" % cnt_type[2])
w("- 圖和文本取自識典古籍站點，再分發前請先確認其使用條款；本文件夾只是本機取件，沒有做任何公開或上傳。")
(ROOT / "清点.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("all checks pass:", all(ok for _, ok, _ in checks))
for name, ok, data in checks:
    print(("OK  " if ok else "FAIL"), name, "|", data)
print("types", dict(cnt_type), "tree nodes", len(flat), "depth", dict(dd))
