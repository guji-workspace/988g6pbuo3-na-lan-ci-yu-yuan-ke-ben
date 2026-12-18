"""Resumable chapter-by-chapter collector for 识典古籍《納蘭詞》 (default version = 光緒六年娛園刻本).

Technique = bookget's shidianguji adapter: Playwright, record the page's OWN responses and
requests; no forged signatures. Differences from the (stale) adapter: navigate by chapter URL
using the chapter tree from bookInfo.catalog (subChapters), verify each chapter's paragraph
count against the catalog's paragraphCount, and download each page image right after its
signed URL is seen (URLs stay in memory only; nothing secret is written to disk).

Pacing: >= GAP seconds between any two navigation/scroll/download steps; single process;
stops on any API error code.
Usage: collect2.py OUTDIR
"""
import asyncio, json, re, sys, time
from pathlib import Path
from playwright.async_api import async_playwright

BOOK = "7439006827880120357"
BASE = "https://www.shidianguji.com"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
GAP = 2.2
OUT = Path(sys.argv[1])
(OUT / "text").mkdir(parents=True, exist_ok=True)
(OUT / "images").mkdir(parents=True, exist_ok=True)
(OUT / "meta").mkdir(parents=True, exist_ok=True)
PARA_FILE = OUT / "text" / "paragraphs_raw.json"

paras = {}
if PARA_FILE.exists():
    for p in json.loads(PARA_FILE.read_text(encoding="utf-8")):
        paras[p["paragraphId"]] = p
chinfo = {}
pages = {}          # pageNum -> {pageId, uri, volumeId}
pic_mem = {}        # pageNum -> picUrl  (memory only)
req_mem = {}        # uri -> signed CDN request url (memory only)
bookinfo = {}
errors = []
log_lines = []
last_net = [0.0]


def log(msg):
    line = f"{time.strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    log_lines.append(line)


async def pace():
    dt = time.time() - last_net[0]
    if dt < GAP:
        await asyncio.sleep(GAP - dt)
    last_net[0] = time.time()


def flatten(chs, out=None):
    out = [] if out is None else out
    for c in chs:
        out.append(c)
        flatten(c.get("subChapters") or [], out)
    return out


SCROLL = """() => {
  const els = Array.from(document.querySelectorAll('*')).filter(e => e.scrollHeight > e.clientHeight + 100 && e.clientHeight > 150);
  let moved = false;
  for (const e of els) { const b = e.scrollTop; e.scrollTop = b + e.clientHeight * 0.85; if (e.scrollTop !== b) moved = true; }
  return moved;
}"""
URI_RE = re.compile(r"/tos-cn-i-[^/]+/(.+?)(?:~|$|\?)")


async def main():
    async with async_playwright() as pw:
        b = await pw.chromium.launch(headless=True)
        ctx = await b.new_context(user_agent=UA, viewport={"width": 1280, "height": 900})
        page = await ctx.new_page()

        async def on_resp(r):
            u = r.url
            try:
                if "/api/ancientlib/read/reader-book/get/" in u:
                    d = await r.json()
                    if d.get("errorCode") == 0:
                        bookinfo.update(d["data"]["bookInfo"])
                elif "/api/ancientlib/read/book/paragraphs/v" in u:
                    d = await r.json()
                    if d.get("errorCode") != 0:
                        errors.append(("paragraphs", d.get("errorCode"), d.get("message")))
                        return
                    data = d["data"]
                    for p in data.get("paragraphs", []):
                        paras.setdefault(p["paragraphId"], p)
                    for ci in data.get("chapterInfos", []):
                        try:
                            c = json.loads(ci.get("chapterContent") or "{}")
                        except Exception:
                            c = {}
                        chinfo[ci["chapterId"]] = c.get("chapterName", "")
                elif "/api/ancientlib/read/book/pages/v" in u:
                    d = await r.json()
                    if d.get("errorCode") != 0:
                        errors.append(("pages", d.get("errorCode"), d.get("message")))
                        return
                    for p in d["data"].get("pages", []):
                        pages.setdefault(p["pageNum"], {"pageId": p.get("pageId"), "uri": p.get("uri"), "volumeId": p.get("volumeId")})
                        if p.get("picUrl"):
                            pic_mem[p["pageNum"]] = p["picUrl"]
            except Exception as e:
                log(f"on_resp exception {type(e).__name__}: {e}")

        def on_req(r):
            u = r.url
            if "byteimg.com" in u and "ancientlib" in u and ".webp" in u:
                m = URI_RE.search(u)
                if m:
                    req_mem.setdefault(m.group(1), u)

        page.on("response", on_resp)
        page.on("request", on_req)

        last_net[0] = time.time()
        await page.goto(f"{BASE}/zh/book/{BOOK}", wait_until="domcontentloaded", timeout=60000)
        await asyncio.sleep(7)
        if not bookinfo:
            log("no bookInfo captured; abort")
            await b.close()
            return
        tree = bookinfo["catalog"]["chapters"]
        flat = flatten(tree)
        total_pages = int(bookinfo.get("totalPage", 0))
        expected_total = sum(int(c.get("paragraphCount", 0)) for c in flat)
        log(f"tree nodes={len(flat)} top={len(tree)} expected paragraphs={expected_total} (extra.paragraphNumber={bookinfo.get('extra',{}).get('paragraphNumber')}) totalPage={total_pages}")
        (OUT / "meta" / "bookinfo.json").write_text(json.dumps(bookinfo, ensure_ascii=False, indent=1), encoding="utf-8")

        # page range each node is responsible for
        starts = [int(c.get("startPageNum", 1)) for c in flat]
        need_pages = []
        for i, c in enumerate(flat):
            nxt = starts[i + 1] if i + 1 < len(flat) else total_pages + 1
            lo = starts[i]
            hi = max(lo, nxt - 1) if nxt > lo else lo
            need_pages.append(list(range(lo, hi + 1)))

        def have_img(n):
            f = OUT / "images" / f"{n:04d}.webp"
            return f.exists() and f.stat().st_size > 1024

        attempts = {}

        async def try_download_images():
            n_ok = 0
            for n in sorted(pages):
                if have_img(n):
                    continue
                # only URLs the page itself requested (picUrl from pages/v3 is not directly fetchable)
                url = req_mem.get(pages[n]["uri"])
                if not url or attempts.get(n, 0) >= 3:
                    continue
                attempts[n] = attempts.get(n, 0) + 1
                await pace()
                try:
                    resp = await ctx.request.get(url, headers={"Referer": BASE + "/"}, timeout=60000)
                except Exception as e:
                    log(f"img {n}: request error {type(e).__name__}: {str(e)[:160]}")
                    continue
                if resp.status == 429:
                    log(f"img {n}: HTTP 429 -> back off 60s")
                    await asyncio.sleep(60)
                    continue
                if resp.status != 200:
                    log(f"img {n}: HTTP {resp.status}")
                    continue
                body = await resp.body()
                if len(body) < 1024:
                    log(f"img {n}: tiny body {len(body)}")
                    continue
                (OUT / "images" / f"{n:04d}.webp").write_bytes(body)
                n_ok += 1
            return n_ok

        def own_count(cid):
            return sum(1 for p in paras.values() if p["chapterId"] == cid)

        for idx, ch in enumerate(flat, 1):
            cid = ch["chapterId"]
            name = "".join(x.get("content", "") for x in ch.get("chapterName", []))
            exp = int(ch.get("paragraphCount", 0))
            text_ok = own_count(cid) >= exp
            img_ok = all(have_img(n) for n in need_pages[idx - 1]) if need_pages[idx - 1] else True
            if text_ok and img_ok:
                continue
            await pace()
            try:
                await page.goto(f"{BASE}/zh/book/{BOOK}/chapter/{cid}", wait_until="domcontentloaded", timeout=60000)
            except Exception as e:
                log(f"goto {name}: {type(e).__name__} {e}")
            await asyncio.sleep(4.5)
            def pending_pages():
                return [n for n in need_pages[idx - 1]
                        if not have_img(n) and not (n in pages and pages[n]["uri"] in req_mem)]
            for step in range(10):
                if own_count(cid) >= exp and not pending_pages():
                    break
                await pace()
                moved = await page.evaluate(SCROLL)
                await asyncio.sleep(0.5)
                await page.mouse.move(1000, 450)
                await page.mouse.wheel(0, 500)   # real wheel events are what lazy-loads later page images
                await asyncio.sleep(1.0)
                if not moved and step >= 6:
                    break
            # image viewer pager ("1/3 >"): advancing it loads the later pages of a chapter
            for _ in range(5):
                if not pending_pages():
                    break
                await pace()
                await page.mouse.click(530, 857)
                await asyncio.sleep(1.5)
            n_img = await try_download_images()
            got = own_count(cid)
            miss_pg = [n for n in need_pages[idx - 1] if not have_img(n)]
            flag = "" if got >= exp else f"  !! text short {got}/{exp}"
            flag += f"  !! pages missing {miss_pg}" if miss_pg else ""
            log(f"[{idx}/{len(flat)}] {name} ({cid}) paras {got}/{exp}, imgs+{n_img}, total paras={len(paras)}, imgs={sum(1 for n in range(1,total_pages+1) if have_img(n))}/{total_pages}{flag}")
            PARA_FILE.write_text(json.dumps(sorted(paras.values(), key=lambda p: (p.get("volumeStartIndex", 0), p.get("chapterOrder", 0), p.get("inChapterOrder", 0))), ensure_ascii=False), encoding="utf-8")
            if errors:
                log("API errors seen, stopping: " + json.dumps(errors, ensure_ascii=False))
                break

        # final pass for pages without image: try to download whatever is still known
        n_img = await try_download_images()
        (OUT / "text" / "chapterinfos.json").write_text(json.dumps(chinfo, ensure_ascii=False, indent=1), encoding="utf-8")
        (OUT / "meta" / "pages_list.json").write_text(json.dumps(pages, ensure_ascii=False, indent=1), encoding="utf-8")
        have = [n for n in range(1, total_pages + 1) if have_img(n)]
        log(f"DONE: paragraphs={len(paras)}/{expected_total}, images={len(have)}/{total_pages}, pages known={len(pages)}")
        with open(OUT / "meta" / "collect.log", "a", encoding="utf-8") as f:
            f.write("\n".join(log_lines) + "\n")
        await b.close()

asyncio.run(main())
