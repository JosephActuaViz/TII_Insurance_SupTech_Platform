# -*- coding: utf-8 -*-
"""範本式解析器（Template Parser）：不讀資料庫，只依每家公司的版面範本從 PDF 擷取費率，再與 SWL_RATE 比對。
範本以「由左至右的欄位順序」描述每一頁：A＝年齡欄、M6＝男性 6 年期、F10＝女性 10 年期、x＝略過（例如半年繳／季繳／月繳）。"""
import sys, io, re, collections, unicodedata, json
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import pdfplumber
from locate import con, num

STD = "A M6 M10 M15 M20 A F6 F10 F15 F20"
TEMPLATES = {
    "201": {"*": STD},
    "202": {"*": "A M6 F6 M10 F10 M15 F15 M20 F20"},
    "203": {1: "A M10 A F10", 2: "A M20 A F20", 3: "A M25 A F25"},
    "204": {"*": "A M10 M20 F10 F20"},
    "205": {"*": STD},
    "206": {1: "A M6 A M6 A F6 A F6", 2: "A M20 A M20 A F20 A F20"},
    "208": {"*": STD},
    "209": {1: "A M6 F6", 2: "A M10 F10", 3: "A M15 F15", 4: "A M20 F20"},
    "211": {1: "M6 F6 A M10 F10", 2: "M15 F15 A M20 F20"},
    "216": {"*": "A M6 F6 M10 F10 M15 F15 M20 F20 A"},
    "217": {"*": "A M10 F10 A M15 F15 A M20 F20"},
    "220": {**{p: "A M6 x x x F6 x x x" for p in (1, 2, 3)}, **{p: "A M10 x x x F10 x x x" for p in (4, 5, 6)},
            **{p: "A M15 x x x F15 x x x" for p in (7, 8)}, **{p: "A M20 x x x F20 x x x" for p in (9, 10)}},
    "221": {"*": STD},
    "222": {"*": STD},
    "261": {1: "A M6 M10 M20", 2: "A F6 F10 F20"},
    "264": {"*": "A M10 M12 M15 M20 A F10 F12 F15 F20"},
    "267": {"*": "A M10 F10 M20 F20"},
}

def norm(t):
    t = unicodedata.normalize("NFKC", t)
    return t

def words(page):
    ws = page.extract_words()
    for w in ws:
        w["t"] = norm(w["text"]); w["cx"] = (w["x0"] + w["x1"]) / 2; w["cy"] = (w["top"] + w["bottom"]) / 2
        m = re.fullmatch(r"(\d{1,3})\s*歲?", w["t"])
        w["age"] = int(m.group(1)) if m and int(m.group(1)) <= 110 else None
    return ws

def age_runs(ws, minlen=5):
    cols = collections.defaultdict(list)
    for w in ws:
        if w["age"] is not None: cols[round(w["cx"] / 6)].append(w)
    runs = []
    for lst in cols.values():
        lst.sort(key=lambda w: w["top"]); v = [w["age"] for w in lst]
        inc = sum(1 for a, b in zip(v, v[1:]) if b == a + 1)
        if len(lst) >= minlen and inc >= 0.8 * (len(lst) - 1): runs += lst
    # 「10」「歲」分開的情形：歲字獨立成詞，數字仍可辨識
    return runs

def cluster(xs, k):
    xs = sorted(xs)
    if len(xs) < k: return None
    gaps = sorted(((xs[i + 1] - xs[i], i) for i in range(len(xs) - 1)), reverse=True)[:k - 1]
    cuts = sorted(i for _, i in gaps)
    bounds = []; start = 0
    for c in cuts: bounds.append((xs[start], xs[c])); start = c + 1
    bounds.append((xs[start], xs[-1]))
    return bounds

def parse(code, pdfbytes, template):
    doc = pdfplumber.open(io.BytesIO(pdfbytes)); got = {}; log = []
    for pi, page in enumerate(doc.pages, 1):
        sig = template.get(pi, template.get("*"))
        if sig is None: continue
        toks = sig.split(); vt = [t for t in toks if t != "A"]
        ws = words(page); ages = age_runs(ws) or age_runs(ws, 2)
        if not ages: log.append(f"p{pi}: 找不到年齡欄"); continue
        agei = {id(w) for w in ages}
        rowvals = []
        for w in ws:
            if id(w) in agei: continue
            v = num(w["t"])
            if v is None: continue
            same = [a for a in ages if abs(a["cy"] - w["cy"]) < 2.5]
            if not same: continue
            left = [a for a in same if a["cx"] < w["cx"]]
            rowvals.append((w, v, min(left or same, key=lambda a: abs(a["cx"] - w["cx"]))["age"]))
        b = cluster([w["cx"] for w, _, _ in rowvals], len(vt))
        if b is None: log.append(f"p{pi}: 欄數不足"); continue
        for w, v, age in rowvals:
            ci = next(i for i, (lo, hi) in enumerate(b) if lo - 0.01 <= w["cx"] <= hi + 0.01)
            tok = vt[ci]
            if tok == "x": continue
            g, t = tok[0], int(tok[1:])
            got.setdefault(("", g, t, age), v)
    return got, log

def evaluate(tii, template):
    pdf = con.execute("select pdf from SWL_PREMIUM_FORM where tii_code=?", (tii,)).fetchone()[0]
    rates = {(sc, g, t, a): float(p) for sc, g, t, a, p in con.execute("select scenario,gender,pay_term,issue_age,premium from SWL_RATE where tii_code=?", (tii,))}
    got, log = parse(tii[:3], pdf, template)
    ok = sum(1 for k, v in got.items() if k in rates and abs(rates[k] - v) < 1e-9)
    wrong = sum(1 for k, v in got.items() if not (k in rates and abs(rates[k] - v) < 1e-9))
    return ok, wrong, len(rates), log

if __name__ == "__main__":
    out = {}
    for tii in [l.strip() for l in open("case_list.txt") if l.strip()]:
        c = tii[:3]
        own = evaluate(tii, TEMPLATES[c])
        fixed = evaluate(tii, {"*": STD})
        out[c] = {"own": own[:3], "own_log": own[3], "fixed": fixed[:3]}
        print(c, "own", own[:3], own[3][:3], "| fixed(205 範本)", fixed[:3])
    json.dump(out, open("template_results.json", "w"), ensure_ascii=False, indent=1)
