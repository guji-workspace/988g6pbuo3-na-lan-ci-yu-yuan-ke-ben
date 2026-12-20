#!/usr/bin/env python3
"""等长空档补配（册级补丁，不改共用 cv）。用法同 guji：
    python tools/align_gap_patch.py pipeline guji_default 01 --pages all --from align_ref --to char_decide --force --no-pack -w .

问题：difflib 在「机器读错一大段」的地方，常被单字的假 equal（位置差很多）拆碎，等长空档配不上；
页尾／页首的空档又被窗口多留的 60 字拖成不等长。
做法：只信长度 ≥ MINRUN（缺省 2）的 equal 段当锚；两个相邻锚之间（含页首、页尾）如果载体格数 == 参校字数，
整段按位置一一对应，并成一个等长 replace（被 equal 夹住，过 replace_len_gate／edge 规则）；
不等长的空档保持 difflib 原样，只是把 >8 的 replace 拆成 delete+insert（不放宽原有闸）。
页尾参校字数取该页识典字数（语料页头），不是窗口长。留出验证（把长 ≥2 的 equal 段随机藏起再靠位置预测）99.9%。
配套册配置：params.align_ref.replace_max_len 要放大到 ≥ 单页格数（如 400），否则长空档过不了长度闸。
放行仍走库证据闸与 p_ref_admit，补配只给「整理本字」。
"""
import os, re, sys
from open_guji_cv.clustering import align_label as AL

MINRUN = int(os.environ.get("GAP_MINRUN", "2"))
CORPUS = os.environ.get("GAP_CORPUS", "/root/.guji-data/main/988g6pbuo3/corpus/shidian_nalan_page.txt")
PAGE_OFFSET = int(os.environ.get("GAP_PAGE_OFFSET", "1"))   # 我们的页 = 识典页 + 1

def _han(c):
    return "\u3400" <= c <= "\u9fff" or "\U00020000" <= c <= "\U0003134f" or "\uf900" <= c <= "\ufaff"

def _page_lens():
    out, cur = {}, None
    for line in open(CORPUS, encoding="utf-8").read().split("\n"):
        m = re.match(r"#@ \S+ (\d+) h0", line)
        if m:
            cur = int(m.group(1)) + PAGE_OFFSET
            out[cur] = 0
            continue
        if cur is not None:
            out[cur] += sum(1 for c in re.sub(r"[<>]", "", line) if _han(c))
    return out

PAGE_LEN = _page_lens()
_cur = {}
_orig_label, _orig_ops = AL.label_page, AL.align_ops

def _label_page(page, slots, *a, **k):
    """补配后的标签 ∪ 原 difflib 的标签；同一格两边不同时取补配（假 equal 被整段位置对应纠正，如 用→成、芉→菩）。"""
    _cur["p"] = int(page)
    new, ok = _orig_label(page, slots, *a, **k)
    # 页边段：本页格数＝识典该页字数（整页没有多格少格）时，页首尾空档的位置对应与中间一样可信，免去库证据佐证
    if PAGE_LEN.get(int(page)) == len(slots):
        import dataclasses
        new = [dataclasses.replace(l, edge=False) if getattr(l, "edge", False) else l for l in new]
    AL.align_ops = _orig_ops
    try:
        old, ok2 = _orig_label(page, slots, *a, **k)
    finally:
        AL.align_ops = _align_ops
    if not ok:
        return old, ok2
    have = {l.instance_id for l in new if not getattr(l, "edge", False)}
    old_ids = {l.instance_id for l in old}
    # 页边（edge）标签还要库证据佐证才收，原来已经按中间段收下的格不要被它顶掉
    new = [l for l in new if not (getattr(l, "edge", False) and l.instance_id in old_ids)]
    return list(new) + [l for l in old if l.instance_id not in have], ok

def _merge(ops, ncell, nref):
    tr = [o for o in ops if o[0] == "equal" and o[2] - o[1] >= MINRUN]
    out, prev_i, prev_j, rest = [], 0, 0, list(ops)
    def gap(i1, i2, j1, j2):
        if i2 <= i1 and j2 <= j1:
            return []
        # 空档里若有单字 equal 且偏离本空档的对角线 1～3 格，多半是真错位（缺一格、多一格），不并整段（172 页 天/涯）；
        # 偏离 ≥4 格的单字 equal 是假匹配（常用字撞上），照并
        near = [o for o in ops if o[0] == "equal" and o[1] >= i1 and o[2] <= i2 and o[3] >= j1 and o[4] <= j2
                and 1 <= abs((o[3] - o[1]) - (j1 - i1)) <= 3]
        if i2 - i1 == j2 - j1 and i2 > i1 and not near:
            return [("replace", i1, i2, j1, j2)]
        res = []
        for tag, a1, a2, b1, b2 in ops:                      # 原 ops 落在本空档里的部分
            if a1 >= i1 and a2 <= i2 and b1 >= j1 and b2 <= j2 and (a2 > a1 or b2 > b1):
                if tag == "replace" and a2 - a1 > 8:
                    res += [("delete", a1, a2, b1, b1), ("insert", a2, a2, b1, b2)]
                else:
                    res.append((tag, a1, a2, b1, b2))
        return res
    for t in tr:
        out += gap(prev_i, t[1], prev_j, t[3]) + [t]
        prev_i, prev_j = t[2], t[4]
    out += gap(prev_i, ncell, prev_j, nref)
    # 页尾窗口里 nref 之后的多余参校字：补成 insert，保持 ops 覆盖整个窗口（label_page 不依赖，但 edge 规则看最后一段）
    return out

def _align_ops(slots, corpus, idx, window_pad=AL.WINDOW_PAD, offset=None):
    r = _orig_ops(slots, corpus, idx, window_pad, offset)
    if r is None:
        return r
    norm, window, ops = r
    pl = PAGE_LEN.get(_cur.get("p", -1), 0)
    nref = min(len(window), pl) if pl else len(window)
    return norm, window, _merge(ops, len(norm), nref)

AL.label_page, AL.align_ops = _label_page, _align_ops

# ── 列端框渣闸只剥「薄片」（2026-12-20）：CV 的 strip_frame_debris 对列首尾各 2 格，把格界 0.18 格高带内、与字身（最大连通体）
# 有缝、墨量 ≤120px 的碎块一律当框渣抹白。本册没有内框细线（inner_frame_cut:false），倒数第二格、第二格里
# 「誌」的口与心、「灬」「心」的点这类与字身分离的部件被抹，只剩笔画边缘的灰痕。这里把它改成 thin_only（只剥高 < 0.10 格高的薄片，
# 真框渣是薄的；字的点画高 0.17–0.20）。要关：环境变量 GUJI_DEBRIS_ORIG=1。
import os as _os
if _os.environ.get("GUJI_DEBRIS_ORIG") != "1":
    import open_guji_cv.clustering.extractor as _EX
    _orig_debris = _EX.strip_frame_debris
    def _debris_thin(patch, cell_top, cell_bot, cell_h, line_bot=None, line_top=None, thin_only=False):
        return _orig_debris(patch, cell_top, cell_bot, cell_h, line_bot=line_bot, line_top=line_top, thin_only=True)
    _EX.strip_frame_debris = _debris_thin
from open_guji_cv.cli_v2 import main
sys.argv = ["guji"] + sys.argv[1:]
main()
