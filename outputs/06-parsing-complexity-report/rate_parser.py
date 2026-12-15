# -*- coding: utf-8 -*-
"""範本式費率表解析器（第二版）：共用解析引擎＋依商品系列／版本設定之範本。
解析時只讀 PDF，不讀資料庫；解析結果再與 POC 資料庫 SWL_RATE（POC 費率表頁面實際使用之分析結果）逐格比對。

範本格式：
  {"pages": {頁碼或 "*": "由左至右之欄位"}, "x_tol": 字元合併容許距離（預設 3）}
  欄位代號：A＝年齡欄；M6＝男性 6 年期；F10＝女性 10 年期；x＝略過；
           @情境＝繳費情境，多個情境以 + 連接（例如 M6@信用卡繳費+自動轉帳）。
"""
import io, re, collections, unicodedata, os, sqlite3, json, sys
import pdfplumber

DB = os.environ.get("TII_DB", "tii_review.db")

def num(t):
    t = t.replace(",", "").replace("，", "")
    try: return float(t)
    except ValueError: return None

STD = "A M6 M10 M15 M20 A F6 F10 F15 F20"
def per_term(terms, fmt, start=1):
    return {i: fmt.format(t=t) for i, t in enumerate(terms, start)}

# ── 第一輪：每家公司一個範本（依公司最新版本之版面撰寫） ──
COMPANY = {
    "201": {"pages": {"*": STD}},
    "202": {"pages": {"*": "A M6 F6 M10 F10 M15 F15 M20 F20"}},
    "203": {"pages": {1: "A M10 A F10", 2: "A M20 A F20", 3: "A M25 A F25"}},
    "204": {"pages": {"*": "A M10 M20 F10 F20"}},
    "205": {"pages": {"*": STD}},
    "206": {"pages": {1: "A M6 A M6 A F6 A F6", 2: "A M20 A M20 A F20 A F20"}},
    "208": {"pages": {"*": STD}},
    "209": {"pages": per_term([6, 10, 15, 20], "A M{t} F{t}")},
    "211": {"pages": {1: "M6 F6 A M10 F10", 2: "M15 F15 A M20 F20"}},
    "216": {"pages": {"*": "A M6 F6 M10 F10 M15 F15 M20 F20 A"}},
    "217": {"pages": {"*": "A M10 F10 A M15 F15 A M20 F20"}},
    "220": {"pages": {**{p: "A M6 x x x F6 x x x" for p in (1, 2, 3)}, **{p: "A M10 x x x F10 x x x" for p in (4, 5, 6)},
                      **{p: "A M15 x x x F15 x x x" for p in (7, 8)}, **{p: "A M20 x x x F20 x x x" for p in (9, 10)}}},
    "221": {"pages": {"*": STD}},
    "222": {"pages": {"*": STD}},
    "261": {"pages": {1: "A M6 M10 M20", 2: "A F6 F10 F20"}},
    "264": {"pages": {"*": "A M10 M12 M15 M20 A F10 F12 F15 F20"}},
    "267": {"pages": {"*": "A M10 F10 M20 F20"}},
}

# ── 第二輪：依商品系列（tii_code 去除末 2 碼）或個別版本補充之範本 ──
SELF, CARD = "自行繳費", "信用卡繳費+自動轉帳"
PRODUCT = {
    # 同公司不同商品，版面不同
    "204131MZ1AKA023A11D100000": {"pages": {1: "A M6 M10 M15 M20 F6 F10 F15 F20", 2: "A M6 F6"}},
    "204131MZ1AKC323A11D100000": {"pages": {1: "A M6 M10 M15 M20 F6 F10 F15 F20", 2: "A M6 F6"}},
    "205131MZ1A00923A11D100000": {"pages": {"*": "A M10 M20 A F10 F20"}},
    "206131MZ1A30123A11D100000": {"pages": per_term([6, 10, 15, 20], "A M{t} A M{t} A F{t} A F{t}")},
    "206131MZ1A30423A11D100000": {"pages": {1: f"A M6@{SELF} F6@{SELF}", 2: f"A M6@{CARD} F6@{CARD}", 3: f"A M10@{SELF} F10@{SELF}",
                                            4: f"A M10@{CARD} F10@{CARD}", 5: f"A M20@{SELF} F20@{SELF}", 6: f"A M20@{CARD} F20@{CARD}"}},
    "208131MZ1A01423A11D100000": {"pages": {"*": "A M6 M10 M15 A F6 F10 F15"}},
    "209131MZ1A02823A11D100000": {"pages": {1: "A M8 F8", 2: "A M18 F18"}},
    "211136MZ1A11823A11D100000": {"pages": {"*": "A M8 F8"}},
    "216131MZ1A32323A11D100000": {"pages": {"*": "A M6 F6 M10 F10 A"}},
    "217131MZ1A00223A11D100000": {"pages": {"*": "A M6 F6 A M10 F10 A M15 F15 A M20 F20"}},
    "220131MZ1A02723A11D100000": {"pages": {"*": "A M6 F6 M10 F10 M15 F15 M20 F20"}},
    "222136MZ1A00123A11D100000": {"pages": {"*": STD}, "drop_space": True},
    "222136MZ1A00223A11D100000": {"pages": {"*": "A M10 M20 A F10 F20"}},
    "264131MZ1ALWL23A11D100000": {"pages": {"*": STD}},
}
VERSION = {
    # 同一商品不同版本，版面改變
    **{f"206131MZ1A30223A11D100000{v:02d}": {"pages": {**per_term([6, 10, 15, 20], f"A M{{t}}@{SELF} F{{t}}@{SELF} A M{{t}}@{SELF} F{{t}}@{SELF}"),
                                                       **per_term([6, 10, 15, 20], f"A M{{t}}@{CARD} F{{t}}@{CARD} A M{{t}}@{CARD} F{{t}}@{CARD}", 5)}} for v in (0, 1)},
    **{f"206131MZ1A30223A11D100000{v:02d}": {"pages": per_term([6, 10, 15, 20], "A M{t} F{t} A M{t} F{t}")} for v in (2, 3)},
    **{f"220131MZ1A02723A11D100000{v:02d}": {"pages": {"*": "A M6 F6 M10 F10 M15 F15 M20 F20"}, "drop_space": True} for v in (8, 9)},
    **{f"220131MZ1A02723A11D100000{v:02d}": {"pages": {**{p: "A M6 x x x F6 x x x" for p in (1, 2)}, **{p: "A M10 x x x F10 x x x" for p in (3, 4)},
                                                       **{p: "A M15 x x x F15 x x x" for p in (5, 6)}, **{p: "A M20 x x x F20 x x x" for p in (7, 8)}}, "drop_space": True} for v in (10, 11, 12, 13)},
    **{f"221131MZ1AWLC23A11D100000{v:02d}": {"pages": {1: "A M6 M10 M15 M20", 2: "A F6 F10 F15 F20"}} for v in (4, 5)},
}

def template_for(tii, rounds=2):
    if rounds >= 2:
        if tii in VERSION: return VERSION[tii], "版本範本"
        if tii[:-2] in PRODUCT: return PRODUCT[tii[:-2]], "商品範本"
    return COMPANY[tii[:3]], "公司範本"

def words(page, x_tol, drop_space=True):
    if drop_space:   # 部分 PDF 在數字之間插入重疊的空白字元，使數字被拆成多個詞
        page = page.filter(lambda o: not (o.get("object_type") == "char" and o.get("text", "").isspace()))
    ws = page.extract_words(x_tolerance=x_tol)
    for w in ws:
        w["t"] = unicodedata.normalize("NFKC", w["text"])
        w["cx"] = (w["x0"] + w["x1"]) / 2; w["cy"] = (w["top"] + w["bottom"]) / 2
        m = re.fullmatch(r"(\d{1,3})\s*(足?歲)?", w["t"])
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
    return runs

def cluster(xs, k):
    xs = sorted(xs)
    if len(xs) < k: return None
    gaps = sorted(((xs[i + 1] - xs[i], i) for i in range(len(xs) - 1)), reverse=True)[:k - 1]
    cuts = sorted(i for _, i in gaps); bounds = []; start = 0
    for c in cuts: bounds.append((xs[start], xs[c])); start = c + 1
    bounds.append((xs[start], xs[-1]))
    return bounds

def parse(pdfbytes, template):
    doc = pdfplumber.open(io.BytesIO(pdfbytes)); got = {}; log = []
    xt = template.get("x_tol", 3)
    for pi, page in enumerate(doc.pages, 1):
        sig = template["pages"].get(pi, template["pages"].get("*"))
        if sig is None: continue
        vt = [t for t in sig.split() if t != "A"]
        ws = words(page, xt, template.get("drop_space", True)); ages = age_runs(ws) or age_runs(ws, 2)
        if not ages: log.append(f"第 {pi} 頁找不到年齡欄"); continue
        agei = {id(w) for w in ages}; rowvals = []
        for w in ws:
            if id(w) in agei: continue
            v = num(w["t"])
            if v is None: continue
            same = [a for a in ages if abs(a["cy"] - w["cy"]) < 2.5]
            if not same: continue
            left = [a for a in same if a["cx"] < w["cx"]]
            rowvals.append((w, v, min(left or same, key=lambda a: abs(a["cx"] - w["cx"]))["age"]))
        b = cluster([w["cx"] for w, _, _ in rowvals], len(vt))
        if b is None: log.append(f"第 {pi} 頁欄數不足"); continue
        for w, v, age in rowvals:
            tok = vt[next(i for i, (lo, hi) in enumerate(b) if lo - 0.01 <= w["cx"] <= hi + 0.01)]
            if tok == "x": continue
            gt, _, sc = tok.partition("@")
            for s in (sc.split("+") if sc else [""]):
                got.setdefault((s, gt[0], int(gt[1:]), age), v)
    return got, log

def truth(con, tii):
    """POC 實際分析後之費率（與 POC 費率表頁面讀取相同之查詢）。"""
    return {(sc, g, t, a): float(p) for sc, g, t, a, p in
            con.execute("SELECT scenario, gender, pay_term, issue_age, premium FROM SWL_RATE WHERE tii_code = ? ORDER BY rowid", (tii,))}

def evaluate(con, tii, template):
    pdf = con.execute("SELECT pdf FROM SWL_PREMIUM_FORM WHERE tii_code = ?", (tii,)).fetchone()[0]
    rates = truth(con, tii); got, log = parse(pdf, template)
    ok = sum(1 for k, v in got.items() if k in rates and abs(rates[k] - v) < 1e-9)
    wrong = [(k, v, rates.get(k)) for k, v in got.items() if not (k in rates and abs(rates[k] - v) < 1e-9)]
    missing = [k for k in rates if k not in got]
    return {"ok": ok, "wrong": len(wrong), "missing": len(missing), "total": len(rates), "log": log,
            "wrong_ex": wrong[:3], "missing_ex": missing[:3]}

if __name__ == "__main__":
    con = sqlite3.connect(DB)
    tiis = [r[0] for r in con.execute("SELECT tii_code FROM SWL_SOURCE ORDER BY tii_code")]
    out = []
    for tii in tiis:
        r1 = evaluate(con, tii, COMPANY[tii[:3]])
        t2, kind = template_for(tii)
        r2 = evaluate(con, tii, t2)
        out.append({"tii": tii, "round1": r1, "round2": r2, "kind2": kind})
        if r2["ok"] != r2["total"] or r2["wrong"]:
            print(tii, kind, r2["ok"], "/", r2["total"], "wrong", r2["wrong"], r2["log"][:2], r2["wrong_ex"][:2], r2["missing_ex"][:3])
    p1 = sum(1 for o in out if o["round1"]["ok"] == o["round1"]["total"] and not o["round1"]["wrong"])
    p2 = sum(1 for o in out if o["round2"]["ok"] == o["round2"]["total"] and not o["round2"]["wrong"])
    # 註：本程式之引擎已含「足歲」及空白字元修正，故 p1 對應報告之第二輪（公司範本＋引擎修正），p2 對應第三輪（最終）
    print("versions", len(out), "company templates (report round 2) perfect", p1, "final templates (report round 3) perfect", p2)
    json.dump(out, open("all_results.json", "w"), ensure_ascii=False, indent=0, default=str)
