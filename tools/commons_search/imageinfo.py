#!/usr/bin/env python3
"""取候选文件的 imageinfo（sha1、大小、页数、描述）。在 GitHub Actions 里跑，间隔 ≥8 秒。结果 tools/commons_search/imageinfo.json。"""
import json, sys, time, urllib.parse, urllib.request
UA = "guji-workspace-book-repo/1.0 (https://github.com/guji-workspace/988g6pbuo3-na-lan-ci-yu-yuan-ke-ben)"
API = "https://commons.wikimedia.org/w/api.php"
cand = [l.strip() for l in open("tools/commons_search/candidates.txt", encoding="utf-8") if l.strip()]
out = {}
def get(params):
    url = API + "?" + urllib.parse.urlencode(params)
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                return json.load(r)
        except Exception as e:
            print("retry", i, repr(e)[:200], file=sys.stderr); time.sleep(20 * (i + 1))
    return {}
for t in cand:
    d = get({"action": "query", "titles": t, "prop": "imageinfo", "iiprop": "url|size|sha1|timestamp|extmetadata|mime",
             "iimetadataversion": "latest", "format": "json", "formatversion": "2"})
    for p in d.get("query", {}).get("pages", []):
        ii = (p.get("imageinfo") or [{}])[0]
        em = ii.get("extmetadata", {})
        out[t] = {"url": ii.get("url"), "size": ii.get("size"), "sha1": ii.get("sha1"), "timestamp": ii.get("timestamp"),
                  "mime": ii.get("mime"), "pagecount": ii.get("pagecount"),
                  "desc": (em.get("ImageDescription", {}).get("value", ""))[:1500],
                  "title_meta": em.get("ObjectName", {}).get("value", "")}
    print(t, flush=True); time.sleep(8)
json.dump(out, open("tools/commons_search/imageinfo.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
