# -*- coding: utf-8 -*-
"""量測 17 家小額終身壽險費率表的版面特徵，並以兩種簡易解析器與調適型解析器比較準確率。"""
import sys, io, re, json, collections, unicodedata, subprocess
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import pdfplumber
from locate import locate, con, num

TIIS = [l.strip() for l in open("case_list.txt") if l.strip()]
q = lambda s, *a: con.execute(s, a).fetchall()

def features(tii):
    R = locate(tii)
    pdf = R["pdf"]; doc = pdfplumber.open(io.BytesIO(pdf))
    src = q("select company_code, doc_name, prem_unit, currency from SWL_SOURCE where tii_code=?", tii)[0]
    ins = q("select name from INSURER where code=?", src[0])[0][0]
    cells = R["cells"]; rates = R["rates"]
    f = {"tii": tii, "code": src[0], "insurer": ins, "name": src[1], "prem_unit": src[2], "currency": src[3],
         "pages": len(doc.pages), "page_size": [round(doc.pages[0].width), round(doc.pages[0].height)],
         "cells_db": len(rates), "cells_found": len(cells), "terms": R["terms"], "age_min": min(R["ages_db"]), "age_max": max(R["ages_db"])}
    # 字元層級特徵
    raw = "".join(c["text"] for p in doc.pages for c in p.chars)
    f["compat_chars"] = sum(1 for ch in raw if 0xF900 <= ord(ch) <= 0xFAFF or 0x2F00 <= ord(ch) <= 0x2FDF)
    dup = 0
    for p in doc.pages:
        cs = sorted(p.chars, key=lambda c: (round(c["top"]), c["x0"]))
        for a, b in zip(cs, cs[1:]):
            if a["text"] == b["text"] and abs(a["x0"] - b["x0"]) < 0.8 and abs(a["top"] - b["top"]) < 0.8: dup += 1
    f["overprint_chars"] = dup
    fonts = collections.Counter(c["fontname"].split("+")[-1] for p in doc.pages for c in p.chars)
    f["fonts"] = [k for k, _ in fonts.most_common(3)]
    text = "\n".join((p.extract_text() or "") for p in doc.pages)
    textn = unicodedata.normalize("NFKC", text)
    f["age_suffix_歲"] = bool(re.search(r"\d+\s*歲", textn))
    f["modal_columns"] = bool(re.search(r"半年繳", textn) and re.search(r"月繳", textn) and re.search(r"季繳", textn) and "年繳" in textn and bool(re.search(r"半年繳\s+季繳", textn)))
    f["modal_note"] = bool(re.search(r"(半年繳|月繳).{0,20}(0\.52|0\.088|×|x)", textn))
    f["chinese_numeral_term"] = bool(re.search(r"(六|十|二十)\s*年(繳|期)", textn))
    f["product_code_in_header"] = bool(re.search(r"[A-Z]{3,}\d{2}\s*\(", textn))
    f["thousands_sep"] = any("," in w.get("text", "") for w in cells.values())
    f["decimals"] = any(v != int(v) for v in rates.values())
    # 每頁之性別與年期分布
    per = collections.defaultdict(lambda: {"g": set(), "t": set(), "n": 0})
    for k, w in cells.items():
        per[w["p"]]["g"].add(k[1]); per[w["p"]]["t"].add(k[2]); per[w["p"]]["n"] += 1
    f["per_page"] = {p + 1: {"genders": sorted(v["g"]), "terms": sorted(v["t"]), "cells": v["n"]} for p, v in sorted(per.items())}
    f["gender_split"] = "same_page" if any(len(v["g"]) == 2 for v in per.values()) else "separate_pages"
    f["term_split"] = "per_page" if all(len(v["t"]) == 1 for v in per.values()) and len(R["terms"]) > 1 else "columns"
    # 年齡欄：每頁幾欄、是否夾在中間
    agecols = collections.defaultdict(set)
    for w in R["ages"]: agecols[w["p"]].add(round(w["cx"] / 6))
    f["age_columns_per_page"] = max(len(v) for v in agecols.values()) if agecols else 0
    # 年齡欄是否位於費率格之間（非最左）
    mid = False
    for p, keys in agecols.items():
        xs = sorted(k * 6 for k in keys)
        cx = [w["cx"] for w in cells.values() if w["p"] == p]
        if cx and any(min(cx) < x < max(cx) for x in xs[1:] if True) and len(xs) >= 1:
            # 年齡欄右側與左側皆有費率格者
            for x in xs:
                if any(c < x - 5 for c in cx) and any(c > x + 5 for c in cx): mid = True
    f["age_column_in_middle"] = mid
    # 同頁是否有多個表區塊（同一性別年期在同頁出現於兩個以上 x 區）
    blocks = collections.defaultdict(set)
    for k, w in cells.items(): blocks[(w["p"], k[1], k[2])].add(round(w["cx"] / 25))
    f["wrapped_blocks"] = any(len(v) > 1 for v in blocks.values())
    # 年齡起點與缺格
    full = len(R["ages_db"]) * len(R["terms"]) * 2
    f["ragged"] = len(rates) < full
    # 非費率之數字（雜訊）
    numeric = 0
    for p in doc.pages:
        for w in p.extract_words():
            if num(unicodedata.normalize("NFKC", w["text"])) is not None: numeric += 1
    f["numeric_words"] = numeric
    f["noise_numbers"] = numeric - len(cells) - len(R["ages"])
    # 單位文字
    um = re.search(r"(單位[^\n]{0,24}|每\s*\d*\s*[十百千仟萬]+元?[^\n]{0,10}|保額[:：][^\n]{0,10}|保險金額[:：][^\n]{0,10})", textn)
    f["unit_text"] = um.group(0).strip() if um else None
    return f, R

def baseline_lines(tii, R):
    """簡易解析器 A：pdftotext -layout 逐行，行首整數為年齡，其後數字依序對應 M 各年期、F 各年期。"""
    open("_tmp.pdf", "wb").write(R["pdf"])
    txt = subprocess.run(["pdftotext", "-layout", "_tmp.pdf", "-"], capture_output=True, text=True).stdout
    terms = R["terms"]; order = [("M", t) for t in terms] + [("F", t) for t in terms]
    got = {}
    for line in txt.splitlines():
        toks = line.split()
        if not toks or not re.fullmatch(r"\d{1,3}", toks[0]): continue
        age = int(toks[0]); vals = [num(t) for t in toks[1:] if num(t) is not None]
        for (g, t), v in zip(order, vals): got.setdefault(("", g, t, age), v)
    return got

def baseline_table(tii, R):
    """簡易解析器 B：pdfplumber extract_tables，第一欄為年齡，其餘欄依序對應 M 各年期、F 各年期。"""
    terms = R["terms"]; order = [("M", t) for t in terms] + [("F", t) for t in terms]
    got = {}
    doc = pdfplumber.open(io.BytesIO(R["pdf"]))
    for p in doc.pages:
        for tb in p.extract_tables():
            for row in tb:
                if not row or row[0] is None: continue
                a = re.fullmatch(r"\s*(\d{1,3})\s*", str(row[0]))
                if not a: continue
                vals = [num(str(c).strip()) for c in row[1:] if c not in (None, "") and num(str(c).strip()) is not None]
                for (g, t), v in zip(order, vals): got.setdefault(("", g, t, int(a.group(1))), v)
    return got

def score(got, rates):
    correct = sum(1 for k, v in got.items() if k in rates and abs(rates[k] - v) < 1e-9)
    return correct, len(got)

if __name__ == "__main__":
    out = []
    for tii in TIIS:
        f, R = features(tii)
        a_ok, a_n = score(baseline_lines(tii, R), R["rates"])
        b_ok, b_n = score(baseline_table(tii, R), R["rates"])
        f["baseline_lines"] = {"correct": a_ok, "extracted": a_n}
        f["baseline_table"] = {"correct": b_ok, "extracted": b_n}
        out.append(f)
        print(f["code"], f["insurer"], f["pages"], f["gender_split"], f["term_split"], "agecols", f["age_columns_per_page"], "mid", f["age_column_in_middle"],
              "wrap", f["wrapped_blocks"], "compat", f["compat_chars"], "dup", f["overprint_chars"], "歲", f["age_suffix_歲"], "modal", f["modal_columns"],
              "cn", f["chinese_numeral_term"], "dec", f["decimals"], "rag", f["ragged"], "noise", f["noise_numbers"],
              "A", a_ok, "/", len(R["rates"]), "B", b_ok, "adaptive", f["cells_found"], "unit", f["unit_text"])
    json.dump(out, open("features.json", "w"), ensure_ascii=False, indent=1, default=list)
