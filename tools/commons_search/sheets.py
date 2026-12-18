#!/usr/bin/env python3
"""下载候选 PDF，渲染前 8 页和抽样页成联系表（低分辨率），写 tools/commons_search/sheets/。在 Actions 里跑。
下载间隔 ≥10 秒，带 User-Agent；下载后核 sha1 与 imageinfo 一致。"""
import hashlib, json, os, subprocess, sys, time, urllib.request
from PIL import Image
UA = "guji-workspace-book-repo/1.0 (https://github.com/guji-workspace/988g6pbuo3-na-lan-ci-yu-yuan-ke-ben)"
info = json.load(open("tools/commons_search/imageinfo.json", encoding="utf-8"))
want = [l.strip() for l in open("tools/commons_search/sheet_candidates.txt", encoding="utf-8") if l.strip()]
os.makedirs("tools/commons_search/sheets", exist_ok=True)
os.makedirs("/tmp/pdf", exist_ok=True)
for t in want:
    v = info[t]; name = t[5:].split(" ")[0]
    path = f"/tmp/pdf/{name}.pdf"
    ok = False
    for i in range(4):
        try:
            h = hashlib.sha1()
            with urllib.request.urlopen(urllib.request.Request(v["url"], headers={"User-Agent": UA}), timeout=300) as r, open(path, "wb") as f:
                while True:
                    b = r.read(1 << 20)
                    if not b: break
                    f.write(b); h.update(b)
            ok = h.hexdigest() == v["sha1"]; print(name, "sha1 ok" if ok else "sha1 MISMATCH", flush=True); break
        except Exception as e:
            print("retry", name, i, repr(e)[:200], flush=True); time.sleep(30 * (i + 1))
    if not ok: continue
    n = int(v.get("pagecount") or 0)
    pages = sorted(set(list(range(1, min(n, 8) + 1)) + list(range(10, n + 1, max(1, n // 12))) + [n]))
    tiles = []
    for p in pages:
        out = f"/tmp/pdf/{name}-{p}"
        subprocess.run(["pdftoppm", "-f", str(p), "-l", str(p), "-r", "30", "-jpeg", path, out], check=False)
        for fn in os.listdir("/tmp/pdf"):
            if fn.startswith(f"{name}-{p}-") and fn.endswith(".jpg"):
                tiles.append((p, Image.open("/tmp/pdf/" + fn).convert("L")))
    if tiles:
        w = max(t[1].width for t in tiles); h = max(t[1].height for t in tiles)
        cols = 8; rows = (len(tiles) + cols - 1) // cols
        sheet = Image.new("L", (cols * w, rows * h), 255)
        for i, (p, im) in enumerate(tiles):
            sheet.paste(im, ((i % cols) * w, (i // cols) * h))
        sheet.save(f"tools/commons_search/sheets/{name}.jpg", quality=60)
        print(name, "pages", [p for p, _ in tiles], flush=True)
    # 前 3 页另存稍大图，便于看题名页
    subprocess.run(["pdftoppm", "-f", "1", "-l", "4", "-r", "45", "-jpeg", path, f"tools/commons_search/sheets/{name}-head"], check=False)
    os.remove(path); time.sleep(10)
