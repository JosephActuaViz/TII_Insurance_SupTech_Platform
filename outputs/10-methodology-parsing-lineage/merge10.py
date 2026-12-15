# -*- coding: utf-8 -*-
"""把 #10 新增內容併入 methodology-details.docx，並重建目錄頁碼。"""
import re, os, shutil, subprocess, sys, json, zipfile
import content10 as C

SRC = "/tmp/tiirepo/outputs/05-methodology-details/methodology-details.docx"
W = "/home/claude/t12/w"; OUT = "/home/claude/t12/methodology-details.docx"

def build(pages):
    if os.path.exists(W): shutil.rmtree(W)
    zipfile.ZipFile(SRC).extractall(W)
    d = open(f"{W}/word/document.xml", encoding="utf-8").read()
    A, B, Cc = C.part_a(), C.part_b(), C.part_c()
    # 插入點
    def at(text):
        m = re.search(r'<w:p><w:pPr><w:pStyle w:val="1"/>(?:(?!</w:p>).)*?' + re.escape(text), d, re.S)
        return m.start()
    i4 = at("第四章　掃描檔之處理")
    d = d[:i4] + A.xml() + d[i4:]
    i5 = at("第五章　商品分類（S6）")
    d = d[:i5] + B.xml() + d[i5:]
    last = d.rfind("<w:sectPr")
    d = d[:last] + Cc.xml() + d[last:]
    # 目錄：依文件中之標題重建
    heads = re.findall(r'<w:p><w:pPr><w:pStyle w:val="([12])"/>(?:(?!</w:p>).)*?<w:bookmarkStart w:id="\d+" w:name="(_Toc\d+)"/>(?:(?!</w:p>).)*?<w:t>([^<]*)</w:t>', d, re.S)
    FN = '<w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial" w:eastAsia="標楷體"/>'
    toc = []
    for lv, bm, t in heads:
        sty = '<w:pStyle w:val="11"/><w:spacing w:line="284" w:lineRule="exact" w:before="40" w:after="0"/>' if lv == "1" else '<w:pStyle w:val="20"/><w:spacing w:after="0" w:line="284" w:lineRule="exact" w:before="0"/>'
        pg = pages.get(t, "")
        toc.append(f'<w:p><w:pPr>{sty}</w:pPr><w:hyperlink w:anchor="{bm}" w:history="1"><w:r><w:rPr>{FN}</w:rPr><w:t>{t}</w:t></w:r><w:r><w:rPr>{FN}</w:rPr><w:tab/><w:t>{pg}</w:t></w:r></w:hyperlink></w:p>')
    # 取代原目錄段落（目錄標題之後、第一個非目錄段落之前）
    m = re.search(r'(<w:p><w:pPr><w:pStyle w:val="(?:11|20)"/>.*?</w:p>)(?=<w:p><w:pPr>(?!<w:pStyle w:val="(?:11|20)"/>))', d, re.S)
    s0 = d.find('<w:p><w:pPr><w:pStyle w:val="11"/>')
    s1 = s0
    while True:
        mm = re.match(r'<w:p><w:pPr><w:pStyle w:val="(?:11|20)"/>.*?</w:p>', d[s1:], re.S)
        if not mm: break
        s1 += mm.end()
    d = d[:s0] + "".join(toc) + d[s1:]
    open(f"{W}/word/document.xml", "w", encoding="utf-8").write(d)
    # 圖片
    rels = open(f"{W}/word/_rels/document.xml.rels", encoding="utf-8").read()
    add = []
    for doc in (A, B, Cc):
        for rid, name, path in doc.imgs:
            shutil.copy(path, f"{W}/word/media/{name}")
            add.append(f'<Relationship Id="{rid}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{name}"/>')
    rels = rels.replace("</Relationships>", "".join(add) + "</Relationships>")
    open(f"{W}/word/_rels/document.xml.rels", "w", encoding="utf-8").write(rels)
    if os.path.exists(OUT): os.remove(OUT)
    subprocess.run(f"cd {W} && zip -q -X -r {OUT} '[Content_Types].xml' _rels docProps word customXml 2>/dev/null; true", shell=True)
    subprocess.run(["zip", "-q", "-d", OUT, "*/"], capture_output=True)
    return [t for _, _, t in heads]

def page_map(heads):
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", "/home/claude/t12", OUT], capture_output=True, timeout=1200)
    pdf = OUT[:-5] + ".pdf"
    n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout).group(1))
    txt = subprocess.run(["pdftotext", "-layout", pdf, "-"], capture_output=True, text=True).stdout.split("\f")
    norm = lambda s: re.sub(r"\s+", "", s)
    pages = {}; start = 0
    # 目錄頁之後才找
    toc_end = max(i for i, t in enumerate(txt[:6]) if "目" in t and "錄" in t) if any("目" in t and "錄" in t for t in txt[:6]) else 1
    # 目錄可能跨頁：跳過含大量 ".....".
    k = toc_end
    while k + 1 < len(txt) and txt[k + 1].count("...") > 5: k += 1
    start = k + 1
    for h in heads:
        hn = norm(h)
        for i in range(start, len(txt)):
            lines = [norm(l) for l in txt[i].splitlines()]
            if any(l == hn or l.startswith(hn) and len(l) <= len(hn) + 2 for l in lines):
                nums = [l.strip() for l in txt[i].splitlines() if l.strip().isdigit()]
                pages[h] = nums[-1] if nums else str(i + 1); start = i; break
    return pages, n

if __name__ == "__main__":
    pages = {}
    for it in range(4):
        heads = build(pages)
        newp, n = page_map(heads)
        miss = [h for h in heads if h not in newp]
        print("iter", it, "pages", n, "heads", len(heads), "missing", miss[:5])
        if newp == pages: break
        pages = newp
    json.dump(pages, open("/home/claude/t12/pages10.json", "w"), ensure_ascii=False, indent=0)
