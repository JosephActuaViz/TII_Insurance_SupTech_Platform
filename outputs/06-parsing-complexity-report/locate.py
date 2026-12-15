# -*- coding: utf-8 -*-
"""通用定位：在任一小額終身壽險費率表 PDF 中，找出 SWL_RATE 各費率格、年齡欄、年期表頭、性別標示、保費單位與標題的位置。"""
import pdfplumber, sqlite3, re, io, collections, json, sys

import os
DB = os.environ.get("TII_DB", "tii_review.db")  # 由 POC/data/tii_review.db.js 解碼之 SQLite
con = sqlite3.connect(DB)

def num(t):
    t = t.replace(",", "").replace("，", "")
    try: return float(t)
    except ValueError: return None

import unicodedata
def dedup(t):
    t = unicodedata.normalize('NFKC', t)
    if re.fullmatch(r'[\d,.]+', t): return t
    # pdfplumber 對粗體字會重複字元（「中中中中國國國國」）
    for k in (4, 3, 2):
        if len(t) >= k and len(t) % k == 0 and all(t[i*k:(i+1)*k] == t[i*k] * k for i in range(len(t)//k)):
            return t[::k]
    return t

def locate(tii):
    pdf = con.execute("select pdf from SWL_PREMIUM_FORM where tii_code=?", (tii,)).fetchone()[0]
    rates = {}
    for sc, g, t, a, p in con.execute("select scenario,gender,pay_term,issue_age,premium from SWL_RATE where tii_code=?", (tii,)):
        rates[(sc, g, t, a)] = float(p)
    scen = sorted({k[0] for k in rates})
    terms = sorted({k[2] for k in rates}); ages = sorted({k[3] for k in rates})
    doc = pdfplumber.open(io.BytesIO(pdf))
    res = {"pages": [], "cells": {}, "ages": [], "heads": [], "genders": [], "units": [], "title": None, "title2": None}
    for pi, pg in enumerate(doc.pages):
        ws = pg.extract_words(keep_blank_chars=False, use_text_flow=False, extra_attrs=[])
        for w in ws: w["t"] = dedup(w["text"]); w["p"] = pi; w["cx"] = (w["x0"] + w["x1"]) / 2; w["cy"] = (w["top"] + w["bottom"]) / 2
        res["pages"].append({"w": pg.width, "h": pg.height, "n": len(ws)})
        # 年齡欄：整數且在年齡範圍內，x 中心相近者成欄，且值隨 y 遞增
        for w in ws:
            m = re.fullmatch(r"(\d{1,3})\s*歲", w["t"])
            w["age"] = int(m.group(1)) if m else (int(w["t"]) if re.fullmatch(r"\d{1,3}", w["t"]) else None)
        ints = [w for w in ws if w["age"] is not None and w["age"] in set(ages)]
        cols = collections.defaultdict(list)
        for w in ints: cols[round(w["cx"] / 6)].append(w)
        agecols = []
        for k, lst in cols.items():
            lst = sorted(lst, key=lambda w: w["top"])
            vals = [w["age"] for w in lst]
            inc = sum(1 for a, b in zip(vals, vals[1:]) if b == a + 1)
            if len(lst) >= 8 and inc >= 0.8 * (len(lst) - 1): agecols.append(lst)
        # 合併相鄰 key 的同一欄
        agerows = [w for col in agecols for w in col]
        res["ages"] += [w for w in agerows]
        agerows_by_id = {id(w) for w in agerows}
        nums = [w for w in ws if id(w) not in agerows_by_id and num(w["t"]) is not None]
        # 每個數字找同列最近的年齡
        votes = collections.defaultdict(collections.Counter)
        cand = []
        for w in nums:
            same = [a for a in agerows if abs(a["cy"] - w["cy"]) < max(2.0, (w["bottom"] - w["top"]) * 0.6)]
            if not same: continue
            a = min(same, key=lambda a: (0 if a["cx"] < w["cx"] else 1, abs(a["cx"] - w["cx"])))
            age = a["age"]; v = num(w["t"])
            keys = [k for k in rates if k[3] == age and abs(rates[k] - v) < 1e-9]
            colkey = (pi, round(w["cx"] / 8), round(a["cx"] / 6))
            for k in keys: votes[colkey][k[:3]] += 1
            cand.append((w, age, v, colkey))
        colmap = {ck: c.most_common(1)[0][0] for ck, c in votes.items() if c}
        for w, age, v, ck in cand:
            if ck in colmap:
                k = (*colmap[ck], age)
                if k in rates and abs(rates[k] - v) < 1e-9 and k not in res["cells"]:
                    res["cells"][k] = w
        # 表頭（年期）
        lines = collections.defaultdict(list)
        for w in ws: lines[round(w["top"])].append(w)
        for _, lw in sorted(lines.items()):
            lw.sort(key=lambda w: w["x0"])
            for i, w in enumerate(lw):
                m = re.search(r"(\d{1,2})\s*年", w["t"])
                if m and int(m.group(1)) in terms and ("期" in w["t"] or "繳" in w["t"] or w["t"].endswith("年")):
                    res["heads"].append((int(m.group(1)), w)); continue
                m = re.search(r"(\d{1,2})$", w["t"])
                if m and int(m.group(1)) in terms and i + 1 < len(lw) and lw[i+1]["t"].startswith("年") and lw[i+1]["x0"] - w["x1"] < 8:
                    u = dict(w); u["x1"] = lw[i+1]["x1"]; u["top"] = min(w["top"], lw[i+1]["top"]); u["bottom"] = max(w["bottom"], lw[i+1]["bottom"]); u["t"] = w["t"] + lw[i+1]["t"]
                    res["heads"].append((int(m.group(1)), u))
        for w in ws:
            if re.fullmatch(r"(男|女)(性|子)?(被保險人)?[:：]?", w["t"]) or w["t"] in ("男性", "女性", "男", "女"):
                res["genders"].append(("M" if "男" in w["t"] else "F", w))
            if re.search(r"(萬元|千元|仟元|佰元|百元)", w["t"]) and not re.search(r"(九十萬|90萬)", w["t"]):
                res["units"].append(w)
        if pi == 0:
            tops = sorted([w for w in ws if "小額" in w["t"]], key=lambda w: w["top"])
            if tops: res["title"] = tops[0]
    res["rates"] = rates; res["terms"] = terms; res["ages_db"] = ages; res["scen"] = scen
    res["pdf"] = pdf
    return res

if __name__ == "__main__":
    for tii in sys.argv[1:]:
        r = locate(tii)
        nmatch = len(r["cells"]); ntot = len(r["rates"])
        pages = collections.Counter(w["p"] for w in r["cells"].values())
        print(tii[:3], tii, f"cells {nmatch}/{ntot}", "pages", dict(pages), "heads", len(r["heads"]), "genders", [g for g, _ in r["genders"]][:6],
              "units", [w["t"] for w in r["units"]][:3], "title", r["title"]["t"] if r["title"] else None, "scen", r["scen"])
