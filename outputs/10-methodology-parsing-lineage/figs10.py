# -*- coding: utf-8 -*-
"""#10 圖：解析引擎流程、解析範例疊圖、版面範本疊圖、商品血緣圖、04 圖切分"""
import io, os, sys, glob, re, subprocess, sqlite3, collections, hashlib, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import cairocffi as cairo
sys.path.insert(0, "/home/claude/t12")
from figbase import text, rbox, arrow, NAVY, BLUE, GREY, LIGHT, ORANGE, RED
os.environ.setdefault("TII_DB", "/home/claude/t3/tii_review.db")
import rate_parser as rp

GREEN = (0.20, 0.55, 0.30)
DB = sqlite3.connect("/home/claude/t3/tii_review.db")
q = lambda s, *a: DB.execute(s, a).fetchall()
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
OUT = "/home/claude/t12/img"; os.makedirs(OUT, exist_ok=True)
PAL = [(214, 39, 40), (31, 119, 180), (44, 160, 44), (148, 103, 189), (255, 127, 14), (23, 190, 207), (140, 86, 75), (227, 119, 194),
       (127, 127, 127), (188, 189, 34), (57, 59, 121), (173, 73, 74)]


def font(sz): return ImageFont.truetype(FONT, sz, index=3 if "Bold" in FONT else 0)


def render(tii, page, dpi=200):
    pdf = q("select pdf from SWL_PREMIUM_FORM where tii_code=?", tii)[0][0]
    with tempfile.TemporaryDirectory() as d:
        open(f"{d}/a.pdf", "wb").write(pdf)
        subprocess.run(["pdftoppm", "-r", str(dpi), "-f", str(page), "-l", str(page), "-png", f"{d}/a.pdf", f"{d}/p"], check=True)
        f = sorted(glob.glob(f"{d}/p*.png"))[0]
        return Image.open(f).convert("RGB"), pdf


def overlay(tii, page, template, out, dpi=200, crop=None, title=None):
    """以解析引擎實際解析結果疊圖：綠框＝年齡欄；彩色帶＝範本欄位；上方標示欄位代號。"""
    im, pdf = render(tii, page, dpi); s = dpi / 72
    import pdfplumber
    doc = pdfplumber.open(io.BytesIO(pdf)); pg = doc.pages[page - 1]
    sx, sy = im.width / float(pg.width), im.height / float(pg.height)
    ox, oy = -float(pg.bbox[0]), -float(pg.bbox[1])
    sig = template["pages"].get(page, template["pages"].get("*"))
    vt = [t for t in sig.split() if t != "A"]
    ws = rp.words(pg, template.get("x_tol", 3), template.get("drop_space", True))
    ages = rp.age_runs(ws) or rp.age_runs(ws, 2); agei = {id(w) for w in ages}
    rv = []
    for w in ws:
        if id(w) in agei: continue
        v = rp.num(w["t"])
        if v is None: continue
        same = [a for a in ages if abs(a["cy"] - w["cy"]) < 2.5]
        if not same: continue
        rv.append(w)
    b = rp.cluster([w["cx"] for w in rv], len(vt))
    dr = ImageDraw.Draw(im, "RGBA")
    for a in ages:
        dr.rectangle([(a["x0"] + ox) * sx - 2, (a["top"] + oy) * sy - 2, (a["x1"] + ox) * sx + 2, (a["bottom"] + oy) * sy + 2], outline=(44, 160, 44, 255), width=3)
    colw = {}
    for i, tok in enumerate(vt):
        mem = [w for w in rv if b[i][0] - 0.01 <= w["cx"] <= b[i][1] + 0.01]
        if not mem: continue
        x0 = (min(w["x0"] for w in mem) + ox) * sx - 4; x1 = (max(w["x1"] for w in mem) + ox) * sx + 4
        y0 = (min(w["top"] for w in mem) + oy) * sy - 4; y1 = (max(w["bottom"] for w in mem) + oy) * sy + 4
        col = PAL[i % len(PAL)] if tok != "x" else (150, 150, 150)
        dr.rectangle([x0, y0, x1, y1], fill=col + (40,), outline=col + (255,), width=3)
        lab = tok.replace("@", "\n@") if tok != "x" else "略過"
        fz = 30 if len(tok) <= 4 else 20
        f = font(fz); bb = dr.multiline_textbbox((0, 0), lab, font=f)
        tw, th = bb[2] - bb[0], bb[3] - bb[1]
        cx = (x0 + x1) / 2
        dr.rounded_rectangle([cx - tw / 2 - 8, y0 - th - 22, cx + tw / 2 + 8, y0 - 6], 8, fill=col + (235,))
        dr.multiline_text((cx - tw / 2, y0 - th - 16), lab, font=f, fill=(255, 255, 255), align="center")
    if crop: im = im.crop([int(v * s) for v in crop])
    # 白邊裁切
    arr = np.asarray(im.convert("L")); ys, xs = np.where(arr < 245)
    if len(xs):
        pad = 20; im = im.crop((max(0, xs.min() - pad), max(0, ys.min() - pad), min(im.width, xs.max() + pad), min(im.height, ys.max() + pad)))
    im.save(out)
    got, log = rp.parse(pdf, template)
    tr = rp.truth(DB, tii)
    return dict(words=len(ws), ages=len(ages), values=len(rv), cols=len(vt), cells=len(got),
                match=sum(1 for k, v in got.items() if tr.get(k) == v), truth=len(tr))


def pipeline(path):
    W, H = 1600, 1500
    sfc = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(sfc)
    c.set_source_rgb(1, 1, 1); c.paint()
    text(c, "費率表解析引擎：由 PDF 到五欄主鍵之費率格", W / 2, 46, 28, NAVY, True, "c")
    steps = [
        ("1 讀取文字層", "pdfplumber 取得每個字元及其座標（x0、x1、top、bottom）", "字元 1,960 個（範例）"),
        ("2 移除空白字元", "刪除文字層中與數字重疊之空白字元，避免「601」被拆成「6」「01」", "空白字元 37 個"),
        ("3 組字與正規化", "依字距（x_tol=3pt）組成詞；NFKC 正規化相容表意字及全形字", "詞 618 個"),
        ("4 辨識年齡欄", "同一 x 位置、至少 5 列、八成以上逐列加 1 之整數欄；容許「歲」「足歲」", "年齡格 138 個（2 欄、16–84 歲）"),
        ("5 收集費率值", "與某一年齡同列（垂直距離 < 2.5pt）之數字；對應左側最近之年齡欄", "費率值 460 個"),
        ("6 欄位分群", "依費率值之水平位置排序，以最大之 k−1 個間隙切成 k 欄（k＝範本欄數）", "8 欄"),
        ("7 套用範本", "範本給每一欄性別、繳費年期及繳費情境（版本 → 商品 → 公司範本）", "M6 M10 M15 M20 F6 F10 F15 F20"),
        ("8 寫入費率格", "以 tii_code＋scenario＋gender＋pay_term＋issue_age 為主鍵", "460 格"),
        ("9 驗證", "與 POC 分析結果逐格比對；年齡連續、保費隨年齡遞增等檢核", "460／460 一致"),
    ]
    y = 90
    for i, (t1, t2, t3) in enumerate(steps):
        fill = (0.90, 0.96, 0.91) if i in (6,) else LIGHT
        rbox(c, 60, y, 1480, 128, fill, NAVY if i != 6 else GREEN, lw=2)
        text(c, t1, 90, y + 50, 25, NAVY if i != 6 else GREEN, True)
        text(c, t2, 90, y + 95, 19, GREY)
        text(c, t3, 1510, y + 50, 19, ORANGE, True, "r")
        if i < len(steps) - 1: arrow(c, 800, y + 128, 800, y + 152, GREY, 2)
        y += 154
    sfc.write_to_png(path)


def lineage(path):
    """臺銀人壽金福氣：各版本費率是否相同；以 v8 為例說明以前後版補上中間版本。"""
    rows = q("select version_no, sale_date, tii_code from SWL_SOURCE where tii_code like '201131MZ1A0F%' order by version_no")
    def rk(t): return hashlib.md5(repr(sorted(q("select scenario,gender,pay_term,issue_age,premium from SWL_RATE where tii_code=?", t))).encode()).hexdigest()
    def ph(t): return hashlib.sha256(q("select pdf from SWL_PREMIUM_FORM where tii_code=?", t)[0][0]).hexdigest()[:8]
    grp = {}; data = []
    for vn, sd, t in rows:
        g = grp.setdefault(rk(t), "ABCDEFGH"[len(grp)]); data.append((vn, sd, t, g, ph(t)))
    W, H = 1700, 800
    sfc = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(sfc)
    c.set_source_rgb(1, 1, 1); c.paint()
    text(c, "商品血緣：臺銀人壽金福氣小額終身壽險各版本之費率（依版本序號排列）", W / 2, 46, 26, NAVY, True, "c")
    GC = {"A": (0.85, 0.85, 0.85), "B": (0.75, 0.86, 0.95), "C": (0.99, 0.87, 0.70), "D": (0.80, 0.92, 0.80), "E": (0.95, 0.80, 0.85)}
    bw, gap, x0, y0 = 118, 18, 50, 200
    for i, (vn, sd, t, g, h) in enumerate(data):
        x = x0 + i * (bw + gap)
        scanned = vn == 8
        rbox(c, x, y0, bw, 190, (1, 1, 1) if scanned else GC[g], RED if scanned else GREY, lw=3 if scanned else 1.4)
        text(c, f"第 {vn} 版", x + bw / 2, y0 + 38, 20, NAVY, True, "c")
        text(c, sd, x + bw / 2, y0 + 70, 15, GREY, False, "c")
        text(c, "費率組", x + bw / 2, y0 + 112, 15, GREY, False, "c")
        text(c, "？" if scanned else g, x + bw / 2, y0 + 150, 30, RED if scanned else NAVY, True, "c")
        text(c, h, x + bw / 2, y0 + 220, 13, GREY, False, "c")
        if i: arrow(c, x - gap + 2, y0 + 95, x - 2, y0 + 95, GREY, 1.4)
    text(c, "PDF 雜湊值（前 8 碼）", x0, y0 + 250, 15, GREY)
    # 定價基礎變更日
    for d, lab in [("2020-01-01", "定價基礎變更：預定利率 2.25%→2%"), ("2021-07-01", "第六回生命表"), ("2026-01-01", "第七回生命表")]:
        i = next(k for k, r in enumerate(data) if r[1] >= d)
        x = x0 + i * (bw + gap) - gap / 2
        c.new_path(); c.set_source_rgb(*ORANGE); c.set_line_width(3); c.set_dash([10, 6]); c.move_to(x, y0 - 70); c.line_to(x, y0 + 270); c.stroke(); c.set_dash([])
        text(c, lab, x + 6, y0 - 78 + (0 if d != "2021-07-01" else 30), 15, ORANGE, True)
    # 說明
    xm = x0 + 8 * (bw + gap)
    arrow(c, xm - gap - bw / 2, y0 + 330, xm + bw / 2 - 30, y0 + 200, GREEN, 3)
    arrow(c, xm + bw + gap + bw / 2, y0 + 330, xm + bw / 2 + 30, y0 + 200, GREEN, 3)
    rbox(c, 380, y0 + 340, 940, 170, (0.90, 0.96, 0.91), GREEN, lw=2)
    text(c, "假設第 8 版為掃描檔：前一版（第 7 版）與後一版（第 9 版）均為費率組 D，", 850, y0 + 385, 19, GREEN, True, "c")
    text(c, "且三版之間未跨越定價基礎變更日 → 以 D 補上第 8 版，經人工抽查確認後註記「沿用自第 7 版」", 850, y0 + 420, 19, GREEN, True, "c")
    text(c, "實際第 8 版之費率即為 D（回測一致）；第 10 版之 PDF 雜湊值不同，但費率仍為 D", 850, y0 + 460, 17, GREY, False, "c")
    text(c, "同色＝費率完全相同（全部費率格之鍵與數值相同）；虛線＝定價基礎變更日", W / 2, H - 40, 16, GREY, False, "c")
    sfc.write_to_png(path)
    return data


def misorder(path):
    rows = q("select version_no, sale_date, tii_code from SWL_SOURCE where tii_code like '220131MZ1A027%' order by version_no")
    def rk(t): return hashlib.md5(repr(sorted(q("select scenario,gender,pay_term,issue_age,premium from SWL_RATE where tii_code=?", t))).encode()).hexdigest()
    grp = {}; data = []
    for vn, sd, t in rows:
        g = grp.setdefault(rk(t), "ABCDEFGH"[len(grp)]); data.append((vn, sd, g))
    W, H = 1700, 760
    sfc = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(sfc)
    c.set_source_rgb(1, 1, 1); c.paint()
    text(c, "排列方式之影響：郵政簡易人壽安心小額終身壽險（第 7–13 版）", W / 2, 46, 26, NAVY, True, "c")
    GC = {"E": (0.85, 0.85, 0.85), "F": (0.75, 0.86, 0.95), "G": (0.80, 0.92, 0.80)}
    sub = [d for d in data if d[0] >= 7]
    for row, (lab, seq) in enumerate([("依版本序號（商品血緣）", sorted(sub)), ("依保發銷售日（日期錯誤時）", sorted(sub, key=lambda d: d[1]))]):
        y = 130 + row * 260
        text(c, lab, 60, y + 20, 21, NAVY if row == 0 else RED, True)
        for i, (vn, sd, g) in enumerate(seq):
            x = 60 + i * 225
            hl = vn in (8, 9, 10, 12)
            rbox(c, x, y + 40, 200, 140, GC.get(g, (1, 1, 1)), RED if (row == 1 and vn == 10) else GREY, lw=3 if (row == 1 and vn == 10) else 1.4)
            text(c, f"第 {vn} 版　費率組 {g}", x + 100, y + 85, 19, NAVY, True, "c")
            text(c, sd, x + 100, y + 125, 17, RED if vn == 10 else GREY, row == 1 and vn == 10, "c")
            if i: arrow(c, x - 23, y + 110, x - 2, y + 110, GREY)
    text(c, "第 10 版保發銷售日 2023-03-20 早於第 9 版之 2023-12-01（應為 2024-03-20）。依日期排列時，第 8、9 版被夾在 G 與 G 之間，", W / 2, 690, 17, RED, False, "c")
    text(c, "會被誤以 G 補上，但第 8、9 版之實際費率為 F。依版本序號排列則無此錯誤。", W / 2, 722, 17, RED, False, "c")
    sfc.write_to_png(path)


def split04(src, dst_left, dst_right):
    im = Image.open(src).convert("RGB"); a = np.asarray(im.convert("L")); h, w = a.shape
    dark = (a < 245).sum(axis=0); lo, hi = int(w * .3), int(w * .6); best = (0, 0); s0 = None
    for x in range(lo, hi):
        if dark[x] == 0:
            s0 = x if s0 is None else s0
            if x - s0 > best[1] - best[0]: best = (s0, x)
        else: s0 = None
    L = im.crop((0, 0, best[0], h)); R = im.crop((best[1], 0, w, h))
    for part, dst in ((L, dst_left), (R, dst_right)):
        g = np.asarray(part.convert("L")); ys, xs = np.where(g < 245)
        part = part.crop((max(0, xs.min() - 12), max(0, ys.min() - 12), min(part.width, xs.max() + 12), min(part.height, ys.max() + 12)))
        part.convert("P", palette=Image.ADAPTIVE, colors=128).save(dst, optimize=False)
    return best


if __name__ == "__main__":
    pipeline(f"{OUT}/fig-pipeline.png")
    print(lineage(f"{OUT}/fig-lineage.png"))
    misorder(f"{OUT}/fig-misorder.png")
