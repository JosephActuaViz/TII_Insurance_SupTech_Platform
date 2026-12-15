# -*- coding: utf-8 -*-
"""以 methodology-details.docx 原有段落格式產生 WordprocessingML 片段。"""
import re
from html import escape as _esc

FN = '<w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial" w:eastAsia="標楷體"/>'
def esc(t): return _esc(t, quote=False)

def runs(t, extra=""):
    out = []
    for i, seg in enumerate(re.split(r"\*\*", t)):
        if not seg: continue
        b = "<w:b/>" if i % 2 else ""
        out.append(f'<w:r><w:rPr>{FN}{b}{extra}</w:rPr><w:t xml:space="preserve">{esc(seg)}</w:t></w:r>')
    return "".join(out)

class Doc:
    def __init__(s, bid0=100, pic0=9500):
        s.x = []; s.bid = bid0; s.pic = pic0; s.heads = []; s.imgs = []
    def h1(s, t, pb=True):
        s.bid += 1; b = s.bid; s.heads.append((1, t, b))
        s.x.append(f'<w:p><w:pPr><w:pStyle w:val="1"/><w:keepNext/>{"<w:pageBreakBefore/>" if pb else ""}</w:pPr><w:bookmarkStart w:id="{b}" w:name="_Toc{b:04d}"/><w:r><w:rPr>{FN}</w:rPr><w:t>{esc(t)}</w:t></w:r><w:bookmarkEnd w:id="{b}"/></w:p>')
    def h2(s, t, pb=False):
        s.bid += 1; b = s.bid; s.heads.append((2, t, b))
        s.x.append(f'<w:p><w:pPr><w:pStyle w:val="2"/><w:keepNext/>{"<w:pageBreakBefore/>" if pb else ""}</w:pPr><w:bookmarkStart w:id="{b}" w:name="_Toc{b:04d}"/><w:r><w:rPr>{FN}</w:rPr><w:t>{esc(t)}</w:t></w:r><w:bookmarkEnd w:id="{b}"/></w:p>')
    def h3(s, t):
        s.x.append(f'<w:p><w:pPr><w:keepNext/><w:spacing w:before="200" w:after="100"/></w:pPr>{runs(t, "<w:b/><w:color w:val=\"1C3A6B\"/><w:sz w:val=\"25\"/>")}</w:p>')
    def p(s, t, keep=False):
        s.x.append(f'<w:p><w:pPr>{"<w:keepNext/>" if keep else ""}<w:spacing w:after="120"/><w:ind w:firstLine="480"/><w:jc w:val="both"/></w:pPr>{runs(t)}</w:p>')
    def center(s, t):
        s.x.append(f'<w:p><w:pPr><w:spacing w:after="120"/><w:jc w:val="center"/></w:pPr>{runs(t)}</w:p>')
    def item(s, t):
        m = re.match(r"^(（[一二三四五六七八九十]+）|[0-9]+\.\s?)(.*)$", t)
        pre, rest = (m.group(1), m.group(2)) if m else ("", t)
        s.x.append(f'<w:p><w:pPr><w:spacing w:after="80"/><w:ind w:left="1200" w:hanging="720"/><w:jc w:val="both"/></w:pPr>{runs(pre)}{runs(rest)}</w:p>')
    def note(s, t):
        s.x.append(f'<w:p><w:pPr><w:spacing w:after="120"/></w:pPr>{runs(t, "<w:color w:val=\"595959\"/><w:sz w:val=\"20\"/>")}</w:p>')
    def cap(s, t):
        s.x.append(f'<w:p><w:pPr><w:keepNext/><w:spacing w:before="120" w:after="80"/><w:jc w:val="center"/></w:pPr>{runs(t, "<w:b/><w:sz w:val=\"21\"/>")}</w:p>')
    def code(s, lines):
        CF = '<w:rFonts w:ascii="Consolas" w:eastAsia="標楷體" w:hAnsi="Consolas" w:cs="Consolas"/>'
        n = len(lines)
        for i, line in enumerate(lines):
            bd = '<w:pBdr>' + ('<w:top w:val="single" w:sz="4" w:space="4" w:color="999999"/>' if i == 0 else '') + '<w:left w:val="single" w:sz="4" w:space="4" w:color="999999"/>' + ('<w:bottom w:val="single" w:sz="4" w:space="4" w:color="999999"/>' if i == n - 1 else '') + '<w:right w:val="single" w:sz="4" w:space="4" w:color="999999"/></w:pBdr>'
            kn = '<w:keepNext/>' if i < n - 1 else ''
            s.x.append(f'<w:p><w:pPr>{kn}{bd}<w:shd w:val="clear" w:color="auto" w:fill="F2F4F7"/><w:spacing w:before="0" w:after="{120 if i == n-1 else 0}" w:line="260" w:lineRule="auto"/><w:ind w:left="240" w:right="240"/></w:pPr>'
                       f'<w:r><w:rPr>{CF}<w:sz w:val="18"/></w:rPr><w:t xml:space="preserve">{esc(line)}</w:t></w:r></w:p>')
    def pagebreak(s):
        s.x.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
    def table(s, widths, rows, right=()):
        tw = sum(widths)
        bd = '<w:tcBorders><w:top w:val="single" w:sz="4" w:space="0" w:color="999999"/><w:left w:val="single" w:sz="4" w:space="0" w:color="999999"/><w:bottom w:val="single" w:sz="4" w:space="0" w:color="999999"/><w:right w:val="single" w:sz="4" w:space="0" w:color="999999"/></w:tcBorders>'
        mar = '<w:tcMar><w:top w:w="50" w:type="dxa"/><w:left w:w="100" w:type="dxa"/><w:bottom w:w="50" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tcMar>'
        x = [f'<w:tbl><w:tblPr><w:tblW w:type="dxa" w:w="{tw}"/><w:tblLayout w:type="fixed"/><w:tblLook w:firstColumn="1" w:firstRow="1" w:lastColumn="0" w:lastRow="0" w:noHBand="0" w:noVBand="1" w:val="04A0"/></w:tblPr><w:tblGrid>' + "".join(f'<w:gridCol w:w="{w}"/>' for w in widths) + '</w:tblGrid>']
        for ri, row in enumerate(rows):
            hdr = ri == 0
            x.append('<w:tr><w:trPr><w:cantSplit/>' + ('<w:tblHeader/>' if hdr else '') + '</w:trPr>')
            for ci, (w, cell) in enumerate(zip(widths, row)):
                shd = '<w:shd w:val="clear" w:color="auto" w:fill="D9E2EA"/>' if hdr else ''
                jc = '<w:jc w:val="right"/>' if ci in right else ''
                paras = "".join(f'<w:p><w:pPr><w:spacing w:line="288" w:lineRule="auto" w:after="0"/>{jc}</w:pPr>{runs(line, ("<w:b/>" if hdr else "") + "<w:sz w:val=\"21\"/>")}</w:p>' for line in str(cell).split("\n"))
                x.append(f'<w:tc><w:tcPr><w:tcW w:type="dxa" w:w="{w}"/>{bd}{shd}{mar}</w:tcPr>{paras}</w:tc>')
            x.append('</w:tr>')
        x.append('</w:tbl>')
        s.x.append("".join(x))
        s.x.append('<w:p><w:pPr><w:spacing w:line="200" w:lineRule="exact" w:after="0"/></w:pPr></w:p>')
    def fig(s, path, caption, width_cm=16.0, max_h_cm=22.5, keep=True):
        from PIL import Image
        w, h = Image.open(path).size
        cx = int(width_cm * 360000); cy = int(cx * h / w)
        if cy > max_h_cm * 360000:
            cy = int(max_h_cm * 360000); cx = int(cy * w / h)
        s.pic += 1; rid = f"rIdN{s.pic}"; name = f"n{s.pic}.png"
        s.imgs.append((rid, name, path))
        s.x.append(f'<w:p><w:pPr>{"<w:keepNext/>" if keep else ""}<w:spacing w:line="240" w:lineRule="auto" w:before="60" w:after="0"/><w:jc w:val="center"/></w:pPr><w:r><w:drawing><wp:inline xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><wp:extent cx="{cx}" cy="{cy}"/><wp:docPr id="{s.pic}" name="{esc(caption)}" descr="{esc(caption)}"/><wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic><pic:nvPicPr><pic:cNvPr id="0" name="{name}"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"/></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')
        s.x.append(f'<w:p><w:pPr><w:spacing w:before="60" w:after="160"/><w:jc w:val="center"/></w:pPr>{runs(caption, "<w:b/><w:sz w:val=\"21\"/>")}</w:p>')
    def xml(s): return "".join(s.x)
