#!/usr/bin/env python3
"""在 Actions 里从 Commons 下载娛園本的 4 份 PDF，核 sha1，写 commons.json（imageinfo），放到 out/ 当 artifact 传回。
间隔 ≥10 秒，带 User-Agent。"""
import hashlib, json, os, sys, time, urllib.parse, urllib.request
UA = "guji-workspace-book-repo/1.0 (https://github.com/guji-workspace/988g6pbuo3-na-lan-ci-yu-yuan-ke-ben)"
API = "https://commons.wikimedia.org/w/api.php"
TITLES = ["File:NLC892-GBZX0301011625-282420 榆園叢刻 一百九十七卷 第13冊.pdf",
          "File:NCPSSD-70026409 榆園叢刻二十種 第五册.pdf",
          "File:NCPSSD-71020763 榆園叢刻二十種 第五册.pdf",
          "File:SSID-12387064 榆園叢刻 5.pdf"]
os.makedirs("out", exist_ok=True)
meta = {}
def get(url):
    for i in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=600)
        except Exception as e:
            print("retry", i, repr(e)[:200], flush=True); time.sleep(30 * (i + 1))
    raise SystemExit("failed " + url)
for t in TITLES:
    q = API + "?" + urllib.parse.urlencode({"action": "query", "titles": t, "prop": "imageinfo", "iiprop": "url|size|sha1|timestamp|mime|extmetadata", "format": "json", "formatversion": "2"})
    ii = json.load(get(q))["query"]["pages"][0]["imageinfo"][0]
    ii["title"] = t
    name = t[5:].split(" ")[0] + ".pdf"
    h = hashlib.sha1()
    with get(ii["url"]) as r, open("out/" + name, "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b: break
            f.write(b); h.update(b)
    ok = h.hexdigest() == ii["sha1"]
    print(name, os.path.getsize("out/" + name), "sha1", "ok" if ok else "MISMATCH", flush=True)
    if not ok: raise SystemExit("sha1 mismatch " + name)
    em = ii.pop("extmetadata", {})
    ii["description"] = em.get("ImageDescription", {}).get("value", "")
    meta[name] = ii
    time.sleep(10)
json.dump(meta, open("out/commons.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
