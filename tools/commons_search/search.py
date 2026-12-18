#!/usr/bin/env python3
"""在 Wikimedia Commons 找納蘭詞的扫描件（File/Category 命名空间）。在 GitHub Actions 里跑（云会话直连 Commons 会 429）。
结果写 tools/commons_search/result.json。请求间隔 ≥8 秒，带 User-Agent。"""
import json, sys, time, urllib.parse, urllib.request

UA = "guji-workspace-book-repo/1.0 (https://github.com/guji-workspace/988g6pbuo3-na-lan-ci-yu-yuan-ke-ben)"
API = "https://commons.wikimedia.org/w/api.php"
QUERIES = ["納蘭詞", "納蘭性德", "納蘭容若", "納蘭成德", "飲水詞", "側帽詞", "榆園叢刻", "娛園", "許增 榆園",
           "納蘭詞 光緒", "納蘭詞 五卷", "nalan ci", "Nalan Xingde", "納蘭詞 NLC", "納蘭詞 故宮", "納蘭詞 djvu"]


def get(params, tries=4):
    url = API + "?" + urllib.parse.urlencode(params)
    for i in range(tries):
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # noqa
            print("retry", i, repr(e)[:200], file=sys.stderr)
            time.sleep(20 * (i + 1))
    return {"error": "failed"}


out = {"search": {}, "categories": {}}
for q in QUERIES:
    d = get({"action": "query", "list": "search", "srsearch": q, "srnamespace": "6|14", "srlimit": "50",
             "format": "json", "formatversion": "2"})
    out["search"][q] = [(h["title"], h.get("size"), h.get("snippet", "")[:120]) for h in d.get("query", {}).get("search", [])] \
        if "query" in d else d
    print(q, len(out["search"][q]) if isinstance(out["search"][q], list) else out["search"][q], flush=True)
    time.sleep(8)
# 候选分类
for c in ["Category:納蘭性德", "Category:Nalan Xingde", "Category:納蘭詞", "Category:Nalan Ci", "Category:榆園叢刻"]:
    d = get({"action": "query", "list": "categorymembers", "cmtitle": c, "cmlimit": "100", "format": "json", "formatversion": "2"})
    out["categories"][c] = [m["title"] for m in d.get("query", {}).get("categorymembers", [])] if "query" in d else d
    time.sleep(8)
json.dump(out, open("tools/commons_search/result.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
