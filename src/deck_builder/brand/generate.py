"""`brand init`: generate template.potx and tokens.yaml from brand.yaml. Deterministic.

Starts from python-pptx's bundled template (one master, a theme, 11 stock 4:3 layouts), resizes it,
writes the brand's colors and fonts into the theme, replaces the stock layouts with the chosen
layout set, and optionally places a logo on the master.
"""
from __future__ import annotations

import colorsys
import io
import re
from dataclasses import replace
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

from lxml import etree
from PIL import Image as PILImage
from pptx import Presentation
from pptx.opc.constants import CONTENT_TYPE as CT
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.opc.packuri import PackURI
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.parts.slide import SlideLayoutPart
from pptx.util import Emu

from deck_builder.brand.inspect import estimate_chars
from deck_builder.brand.kit import contrast, luminance
from deck_builder.brand.layouts import (
    CODE_EM,
    CODE_PAD_Y,
    CODE_PITCH,
    PANEL_RADIUS,
    PH,
    Decor,
    LayoutDef,
    Scale,
    Style,
    layout_set,
)
from deck_builder.build.normalize import read_parts, rezip
from deck_builder.build.text import CODE_FONT_DEFAULT
from deck_builder.template import POTX_CT, PPTX_CT

EMU = 914400
SIZES_EMU = {"16:9": (12192000, 6858000), "4:3": (9144000, 6858000)}  # PowerPoint's exact sizes
NSDECL = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
          'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
          'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
SLOTS = ("dk1", "lt1", "dk2", "lt2", "accent1", "accent2", "accent3", "accent4", "accent5", "accent6", "hlink",
         "folHlink")
DEFAULT_SLOT_COLORS = {"dk1": "1B1B1B", "lt1": "FFFFFF", "dk2": "1F3A5F", "lt2": "F2F2F2", "accent1": "1F3A5F",
                       "accent2": "E07A2F", "accent3": "6B7280", "accent4": "9DB4C0", "accent5": "C8553D",
                       "accent6": "5B8C5A", "hlink": "1F5FBF", "folHlink": "6B7280"}
DARK_SLOT_COLORS = {"dk1": "F1F5F9", "lt1": "0F172A", "dk2": "38BDF8", "lt2": "1E293B", "accent1": "38BDF8",
                    "accent2": "F59E0B", "accent3": "94A3B8", "accent4": "A78BFA", "accent5": "FB7185",
                    "accent6": "34D399", "hlink": "60A5FA", "folHlink": "94A3B8"}
STATUS_COLORS = {"Green": "15803D", "Amber": "B45309", "Red": "B91C1C"}
# Slide furniture: a small number at the bottom left, then an optional footer text, centered on the
# logo's line in the footer band. Layout idx values sit above the layouts' own fields (up to 17).
LOGO_H, LOGO_BOTTOM = 0.42, 0.25  # the master logo's height and its gap to the slide's bottom edge
FURNITURE_PT, FURNITURE_H = 10, 0.3
NUMBER_W = 0.4  # a two-digit number at 10 pt is about 0.15 in, so the footer starts about 0.25 in after it
FOOTER_IDX, NUMBER_IDX = 20, 21
FURNITURE_KINDS = {"SLIDE_NUMBER": "sldNum", "FOOTER": "ftr", "DATE": "dt"}  # dt never gets a box
SLIDENUM_FIELD = "{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}"  # any fixed id keeps builds byte-identical
PH_TYPE = {"title": "title", "body": "body", "pic": "pic", "chart": "chart", "tbl": "tbl", "code": "body"}
KIND_FOR = {"pic": "image", "chart": "chart", "tbl": "table", "code": "code"}
PROMPT = {"title": "Title", "body": "Text", "pic": "Picture", "chart": "Chart", "tbl": "Table", "code": "Code"}


def emu(inches: float) -> int:
    return int(round(inches * EMU))


# ---------------------------------------------------------------- theme


def slot_colors(meta: dict[str, Any]) -> dict[str, str]:
    palette = {k: str(v).lstrip("#").upper() for k, v in (meta.get("palette") or {}).items()}
    mapping = meta.get("theme_colors") or {}
    is_dark = (meta.get("generate") or {}).get("theme") == "dark"
    out = dict(DARK_SLOT_COLORS if is_dark else DEFAULT_SLOT_COLORS)
    for role, slot in (("ink", "dk1"), ("background", "lt1"), ("primary", "dk2"), ("surface", "lt2"),
                       ("primary", "accent1"), ("accent", "accent2"), ("muted", "accent3")):
        if role in palette:
            out[slot] = palette[role]
    for slot, ref in mapping.items():
        ref = str(ref)
        out[slot] = palette.get(ref, ref.lstrip("#").upper())
    return out


def _on_primary(slots: dict[str, str]) -> tuple[str, str]:
    """(theme slot, DrawingML scheme name) for text/icons drawn on a primary-color (dk2) fill."""
    if contrast(slots["dk2"], slots["dk1"]) >= contrast(slots["dk2"], slots["lt1"]):
        return "dk1", "tx1"
    return "lt1", "bg1"


def _section_kicker(slots: dict[str, str], on_primary_theme: str, dark: bool) -> str:
    """Keep the kicker and rule at 3:1 or better on the divider canvas."""
    if dark:
        for slot, ref in (("accent2", "accent2"), ("dk2", "tx2")):
            if contrast(slots[slot], slots["lt1"]) >= 3.0:
                return ref
        return "tx1"
    return "accent2" if contrast(slots["accent2"], slots["dk2"]) >= 3.0 else on_primary_theme


def write_theme(theme_part: Any, colors: dict[str, str], fonts: dict[str, Any]) -> None:
    root = etree.fromstring(theme_part.blob)
    scheme = root.find(f".//{A}clrScheme")
    assert scheme is not None
    for slot in SLOTS:
        el = scheme.find(f"{A}{slot}")
        if el is None:
            continue
        for child in list(el):
            el.remove(child)
        etree.SubElement(el, f"{A}srgbClr", val=colors[slot])
    for role, tag in (("heading", "majorFont"), ("body", "minorFont")):
        fam = (fonts.get(role) or {}).get("family")
        latin = root.find(f".//{A}fontScheme/{A}{tag}/{A}latin")
        if fam and latin is not None:
            latin.set("typeface", fam)
    theme_part._blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)


# ---------------------------------------------------------------- layouts


def _rpr(ph: PH) -> str:
    attrs = ""
    if ph.size:
        attrs += f' sz="{int(ph.size * 100)}"'
    if ph.bold or ph.kind == "title":
        attrs += f' b="{int(ph.bold)}"'
    if ph.italic:
        attrs += ' i="1"'
    fill = f'<a:solidFill><a:schemeClr val="{ph.color}"/></a:solidFill>' if ph.color else ""
    return f"<a:defRPr{attrs}>{fill}</a:defRPr>" if attrs or fill else ""


def _code_body(ph: PH, code_font: str) -> str:
    """A code placeholder's text: the monospace font (marked fixed-pitch, so a machine without it substitutes
    another monospace font), exact line spacing, no bullets, no space between lines, and never wrapped."""
    size = ph.size or 18
    rpr = (f'<a:defRPr sz="{int(size * 100)}" b="0"><a:solidFill><a:schemeClr val="{ph.color or "tx1"}"/>'
           f'</a:solidFill><a:latin typeface="{escape(code_font)}" pitchFamily="49" charset="0"/></a:defRPr>')
    lvl1 = (f'<a:lvl1pPr marL="0" indent="0" algn="l"><a:lnSpc><a:spcPts val="{int(size * CODE_PITCH * 100)}"/>'
            f'</a:lnSpc><a:spcBef><a:spcPts val="0"/></a:spcBef><a:buNone/>{rpr}</a:lvl1pPr>')
    pad_x, pad_y = emu(ph.inset or 0.0), emu(CODE_PAD_Y)
    return (f'<p:txBody><a:bodyPr wrap="none" lIns="{pad_x}" tIns="{pad_y}" rIns="{pad_x}" bIns="{pad_y}" '
            f'anchor="t"><a:noAutofit/></a:bodyPr><a:lstStyle>{lvl1}</a:lstStyle><a:p><a:r><a:rPr lang="en-US"/>'
            f"<a:t>{PROMPT['code']}</a:t></a:r></a:p></p:txBody>")


def _sp(shape_id: int, ph: PH, code_font: str = CODE_FONT_DEFAULT) -> str:
    ph_el = (f'<p:ph type="{PH_TYPE[ph.kind]}"/>' if ph.kind == "title"
             else f'<p:ph type="{PH_TYPE[ph.kind]}" idx="{ph.idx}"/>')
    xfrm = (f'<a:xfrm><a:off x="{emu(ph.x)}" y="{emu(ph.y)}"/>'
            f'<a:ext cx="{emu(ph.w)}" cy="{emu(ph.h)}"/></a:xfrm>')
    if ph.kind == "code":
        body = _code_body(ph, code_font)
    elif ph.kind in ("title", "body"):
        algn = f' algn="{ph.align}"' if ph.align else ""
        if ph.bullets:  # air between items, and the bullet or number in the brand's primary color
            bullet = (f'<a:spcBef><a:spcPts val="{int((ph.size or 18) * 50)}"/></a:spcBef>'
                      '<a:buClr><a:schemeClr val="tx2"/></a:buClr>')
            if ph.numbered:
                bullet += '<a:buFont typeface="+mj-lt"/><a:buAutoNum type="arabicPeriod"/>'
        else:
            bullet = "" if ph.kind == "title" else "<a:buNone/>"
        indent = "" if ph.bullets or ph.kind == "title" else ' marL="0" indent="0"'
        if ph.numbered:  # room for "10." at the list's size, so numbers never touch the text
            hang = emu((ph.size or 18) * 1.6 / 72)
            indent = f' marL="{hang}" indent="-{hang}"'
        lvl1 = f"<a:lvl1pPr{indent}{algn}>{bullet}{_rpr(ph)}</a:lvl1pPr>"
        ins = f' lIns="{emu(ph.inset)}" rIns="{emu(ph.inset)}"' if ph.inset is not None else ""
        if ph.lift:  # centered text sits lift inches higher: the bottom inset exceeds the top by twice that
            ins += f' tIns="{emu(0.05)}" bIns="{emu(0.05 + 2 * ph.lift)}"'
        body = (f'<p:txBody><a:bodyPr{ins} anchor="{ph.anchor}"><a:noAutofit/></a:bodyPr><a:lstStyle>{lvl1}'
                f'</a:lstStyle><a:p><a:r><a:rPr lang="en-US"/><a:t>{escape(PROMPT[ph.kind])}</a:t></a:r></a:p>'
                "</p:txBody>")
    else:
        body = '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="en-US"/></a:p></p:txBody>'
    name = f"{PROMPT[ph.kind]} Placeholder {shape_id - 1}"
    fill = f"<a:solidFill>{_scheme(ph.fill)}</a:solidFill>" if ph.fill else ""
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{shape_id}" name="{escape(name)}"/>'
            f'<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr>{ph_el}</p:nvPr></p:nvSpPr>'
            f"<p:spPr>{xfrm}{fill}</p:spPr>{body}</p:sp>")


def _scheme(ref: str) -> str:
    """A theme color, a tint written "tx1@15" (15% of tx1 over the background), or a see-through shade written
    "tx1~65" (tx1 at 65% opacity)."""
    if "~" in ref:
        slot, _, opacity = ref.partition("~")
        return f'<a:schemeClr val="{slot}"><a:alpha val="{int(opacity) * 1000}"/></a:schemeClr>'
    slot, _, pct = ref.partition("@")
    if not pct:
        return f'<a:schemeClr val="{slot}"/>'
    keep = int(pct) * 1000
    return f'<a:schemeClr val="{slot}"><a:lumMod val="{keep}"/><a:lumOff val="{100000 - keep}"/></a:schemeClr>'


def _decor_sp(shape_id: int, dec: Decor) -> str:
    """A filled shape with no outline or text, drawn behind the layout's placeholders."""
    # Keep a constant corner radius across wide comparison panels and narrow cards.
    adjustment = ""
    if dec.geom == "roundRect":
        radius = round(100000 * PANEL_RADIUS / min(dec.w, dec.h))
        adjustment = f'<a:gd name="adj" fmla="val {radius}"/>'
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{shape_id}" name="Decoration {shape_id}"/><p:cNvSpPr/>'
            f'<p:nvPr userDrawn="1"/></p:nvSpPr><p:spPr><a:xfrm><a:off x="{emu(dec.x)}" y="{emu(dec.y)}"/>'
            f'<a:ext cx="{emu(dec.w)}" cy="{emu(dec.h)}"/></a:xfrm>'
            f'<a:prstGeom prst="{dec.geom}"><a:avLst>{adjustment}</a:avLst></a:prstGeom>'
            f"<a:solidFill>{_scheme(dec.fill)}</a:solidFill><a:ln><a:noFill/></a:ln></p:spPr>"
            '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="en-US"/></a:p></p:txBody></p:sp>')


def furniture_boxes(w_in: float, h_in: float, numbers: bool) -> dict[str, tuple[float, float, float]]:
    """kind -> (x, y, w) in inches: the number at the margin, the footer after it, centered on the logo's line."""
    y = h_in - LOGO_BOTTOM - LOGO_H / 2 - FURNITURE_H / 2
    footer_x = 0.6 + NUMBER_W if numbers else 0.6
    boxes = {"ftr": (footer_x, y, w_in / 2 - footer_x)}
    if numbers:
        boxes["sldNum"] = (0.6, y, NUMBER_W)
    return boxes


def _furniture_text(color: str) -> str:
    """Plain 10 pt text in one color: no box, fill, rule or bullet. The left inset matches the title's and
    body's, so the text lines up with theirs."""
    return ('<a:bodyPr lIns="91440" tIns="0" rIns="0" bIns="0" anchor="ctr" wrap="none"/><a:lstStyle>'
            f'<a:lvl1pPr algn="l"><a:buNone/><a:defRPr sz="{FURNITURE_PT * 100}" b="0"><a:solidFill>'
            f'<a:srgbClr val="{color}"/></a:solidFill></a:defRPr></a:lvl1pPr></a:lstStyle>')


def _furniture_sp(shape_id: int, kind: str, idx: int, box: tuple[float, float, float], color: str) -> str:
    """A layout's slide-number or footer placeholder, fully specified: LibreOffice doesn't inherit these
    from the master."""
    name = {"sldNum": "Slide Number Placeholder", "ftr": "Footer Placeholder"}[kind]
    para = (f'<a:fld id="{SLIDENUM_FIELD}" type="slidenum"><a:rPr lang="en-US"/><a:t>&#8249;#&#8250;</a:t></a:fld>'
            if kind == "sldNum" else '<a:endParaRPr lang="en-US"/>')
    x, y, w = box
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{shape_id}" name="{name} {shape_id - 1}"/>'
            f'<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="{kind}" sz="quarter" idx="{idx}"/>'
            f'</p:nvPr></p:nvSpPr><p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/>'
            f'<a:ext cx="{emu(w)}" cy="{emu(FURNITURE_H)}"/></a:xfrm></p:spPr>'
            f"<p:txBody>{_furniture_text(color)}<a:p>{para}</a:p></p:txBody></p:sp>")


def layout_xml(ld: LayoutDef, boxes: dict[str, tuple[float, float, float]] | None = None,
               color: str = "6B7280", code_font: str = CODE_FONT_DEFAULT) -> bytes:
    bg = ""
    if ld.background:
        bg = (f'<p:bg><p:bgPr><a:solidFill><a:schemeClr val="{ld.background}"/></a:solidFill>'
              "<a:effectLst/></p:bgPr></p:bg>")
    sps = "".join(_decor_sp(100 + i, dec) for i, dec in enumerate(ld.decor))  # first, so it sits behind
    sps += "".join(_sp(i + 2, ph, code_font) for i, ph in enumerate(ld.phs))
    if boxes and not ld.hide_master:  # title, section and closing slides get no furniture
        n = len(ld.phs) + 2
        sps += "".join(_furniture_sp(n + i, kind, {"ftr": FOOTER_IDX, "sldNum": NUMBER_IDX}[kind], box, color)
                       for i, (kind, box) in enumerate(boxes.items()))
    show = ' showMasterSp="0"' if ld.hide_master else ""
    return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<p:sldLayout {NSDECL} preserve="1"{show}>'
            f'<p:cSld name="{escape(ld.name)}">{bg}<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/>'
            "<p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x=\"0\" y=\"0\"/>"
            '<a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
            f"{sps}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>").encode()


def replace_layouts(prs: Any, defs: list[LayoutDef], boxes: dict[str, tuple[float, float, float]] | None = None,
                    color: str = "6B7280", code_font: str = CODE_FONT_DEFAULT) -> None:
    master = prs.slide_masters[0]
    for layout in list(master.slide_layouts):
        master.slide_layouts.remove(layout)
    master_part = master.part
    package = master_part.package
    lst = master._element.get_or_add_sldLayoutIdLst()
    next_id = 2147483649
    for n, ld in enumerate(defs, start=1):
        part = SlideLayoutPart(PackURI(f"/ppt/slideLayouts/slideLayout{n}.xml"), CT.PML_SLIDE_LAYOUT, package,
                               parse_xml(layout_xml(ld, boxes, color, code_font)))
        part.relate_to(master_part, RT.SLIDE_MASTER)
        rid = master_part.relate_to(part, RT.SLIDE_LAYOUT)
        el = etree.SubElement(lst, qn("p:sldLayoutId"))
        el.set("id", str(next_id + n))
        el.set(qn("r:id"), rid)


# ---------------------------------------------------------------- master


def furniture_color(meta: dict[str, Any]) -> tuple[str, str]:
    """(color ref, hex) for slide numbers and footers: muted, or ink when muted is under 4.5:1 on the background."""
    palette = {k: str(v).lstrip("#").upper() for k, v in (meta.get("palette") or {}).items()}
    slots = slot_colors(meta)
    muted = palette.get("muted")
    if muted and contrast(muted, slots["lt1"]) >= 4.5:
        return "muted", muted
    return ("ink" if "ink" in palette else slots["dk1"]), slots["dk1"]


def _style_furniture(ph: Any, box: tuple[float, float, float], color: str) -> None:
    x, y, w = box
    ph.left, ph.top, ph.width, ph.height = emu(x), emu(y), emu(w), emu(FURNITURE_H)
    body = ph.text_frame._txBody
    styled = parse_xml(f"<p:txBody {NSDECL}>{_furniture_text(color)}</p:txBody>")
    for tag in ("a:bodyPr", "a:lstStyle"):
        body.replace(body.find(qn(tag)), styled.find(qn(tag)))


def style_master(prs: Any, w_in: float, h_in: float, boxes: dict[str, tuple[float, float, float]] | None = None,
                 color: str = "6B7280", scale: Scale | None = None) -> None:
    """Fit the master's placeholders to the new size and set the type scale the layouts inherit."""
    master = prs.slide_masters[0]
    boxes = boxes or {}
    s = scale or Scale()
    for ph in list(master.placeholders):
        t = ph.placeholder_format.type
        name = t.name if t is not None else ""
        if name == "TITLE":
            ph.left, ph.top, ph.width, ph.height = emu(0.6), emu(0.45), emu(w_in - 1.2), emu(1.05)
        elif name == "BODY":
            ph.left, ph.top, ph.width, ph.height = emu(0.6), emu(1.7), emu(w_in - 1.2), emu(h_in - 2.5)
        elif name in FURNITURE_KINDS:
            box = boxes.get(FURNITURE_KINDS[name])
            if box:
                _style_furniture(ph, box, color)
            else:
                ph._element.getparent().remove(ph._element)  # no date, ever; no number when they're off
    tx = master._element.find(qn("p:txStyles"))
    if tx is None:
        return
    body = int(s.body * 100)
    sizes = {"titleStyle": [int(s.title * 100)],
             "bodyStyle": [body, body - 200, body - 400, body - 600, body - 600]}
    for style, szs in sizes.items():
        el = tx.find(qn(f"p:{style}"))
        if el is None:
            continue
        for lvl, sz in enumerate(szs, start=1):
            rpr = el.find(f"{qn(f'a:lvl{lvl}pPr')}/{qn('a:defRPr')}")
            if rpr is not None:
                rpr.set("sz", str(sz))
    title_ppr = tx.find(f"{qn('p:titleStyle')}/{qn('a:lvl1pPr')}")
    if title_ppr is not None:
        title_ppr.set("algn", "l")  # the stock master centers titles; body text is left-aligned
    title_rpr = tx.find(f"{qn('p:titleStyle')}/{qn('a:lvl1pPr')}/{qn('a:defRPr')}")
    if title_rpr is not None:
        title_rpr.set("b", "1" if s.title_bold else "0")
        for fill in title_rpr.findall(qn("a:solidFill")):
            title_rpr.remove(fill)
        fill = etree.SubElement(title_rpr, qn("a:solidFill"))
        etree.SubElement(fill, qn("a:schemeClr"), val="tx2")
        title_rpr.insert(0, fill)


def add_master_logo(prs: Any, logo: Path, w_in: float, h_in: float) -> None:
    master = prs.slide_masters[0]
    image_part, rid = master.part.get_or_add_image_part(str(logo))
    with PILImage.open(logo) as im:
        iw, ih = im.size
    h = LOGO_H
    w = h * iw / ih
    x, y = w_in - 0.6 - w, h_in - LOGO_BOTTOM - h
    pic = parse_xml(
        f'<p:pic {NSDECL}><p:nvPicPr><p:cNvPr id="900" name="Logo" descr="Logo"/>'
        '<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr userDrawn="1"/></p:nvPicPr>'
        f'<p:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
        f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{emu(w)}" cy="{emu(h)}"/></a:xfrm>'
        '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'
    )
    master.shapes._spTree.append(pic)


# ---------------------------------------------------------------- tokens


def tint(hex_color: str, pct: int) -> str:
    """A color lightened the way a "tx2@pct" fill draws it (DrawingML lumMod pct, lumOff 100 - pct): in
    HSL, lightness L becomes L * pct + (100 - pct)."""
    r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hue, lum, sat = colorsys.rgb_to_hls(r, g, b)
    lum = min(1.0, lum * pct / 100 + (100 - pct) / 100)
    return "".join(f"{round(c * 255):02X}" for c in colorsys.hls_to_rgb(hue, lum, sat))


RAMP_CONTRAST = 4.5  # white label text on every step of a card, chevron or band ramp


def ramp_floor(primary: str, label: str) -> int:
    """The lightest tint of the primary (60 to 100) that keeps the label color at RAMP_CONTRAST on it."""
    for pct in range(60, 100, 5):
        if contrast(tint(primary, pct), label) >= RAMP_CONTRAST:
            return pct
    return 100


GRAPHIC_CONTRAST = 3.0  # bars, lines and slices against the background (WCAG 2.2 SC 1.4.11)


def legible(name: str, hex_color: str, backgrounds: list[str], need: float) -> str:
    """name when hex_color has `need` contrast against every background, or else the nearest shade of the
    same hue that does, as hex: darker on light backgrounds, lighter on dark ones. The brand's palette stays
    as it is, and what's drawn in the color stays readable."""
    def worst(c: str) -> float:
        return min(contrast(c, bg) for bg in backgrounds)

    if worst(hex_color) >= need:
        return name
    step = 0.01 if luminance(backgrounds[0]) < 0.18 else -0.01
    r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hue, lum, sat = colorsys.rgb_to_hls(r, g, b)
    shade = hex_color
    while (lum < 1 if step > 0 else lum > 0) and worst(shade) < need:
        lum = min(1.0, max(0.0, lum + step))
        shade = "".join(f"{round(c * 255):02X}" for c in colorsys.hls_to_rgb(hue, lum, sat))
    return shade


def chart_color(name: str, hex_color: str, background: str) -> str:
    """A chart color as tokens.yaml names it, or, under 3:1 against the background, a darker shade of it."""
    return legible(name, hex_color, [background], GRAPHIC_CONTRAST)


TEXT_CONTRAST = 4.5
# Each code role's palette source on a light panel, as (theme slot, palette name). Three hues and ink:
# the primary for structure (keywords bold), the accent for values, muted for comments (italic).
CODE_ROLES = {"keyword": ("dk2", "primary"), "type": ("dk2", "primary"), "function": ("dk2", "primary"),
              "string": ("accent2", "accent"), "number": ("accent2", "accent"), "comment": ("accent3", "muted"),
              "operator": ("dk1", "ink"), "plain": ("dk1", "ink")}
CODE_DARK = {"operator": ("lt1", "background"), "plain": ("lt1", "background")}  # light text on a dark panel
BAND_SHARE = 0.1  # the highlight band: this much of the primary over a light panel (of white, over a dark one)
TABLE_RULE_SHARE = 0.2  # the rule between table rows: this much ink over the background, visible but quiet


def code_tokens(meta: dict[str, Any], theme: str, name_for: Any) -> dict[str, Any]:
    """tokens.yaml `code`: the theme, the panel, the highlight band and one color per role, each at 4.5:1
    against both the panel and the band, darkened or lightened in its own hue where it isn't."""
    slots = slot_colors(meta)
    dark = theme == "dark"
    dark_bg = luminance(slots["lt1"]) < 0.18
    if dark and dark_bg:
        panel_slot, panel_name = "lt2", "surface"
        text_override: dict[str, tuple[str, str]] = {}  # dk1 is already light ink on dark kits
    elif dark:
        panel_slot, panel_name = "dk1", "ink"
        text_override = CODE_DARK
    else:
        panel_slot, panel_name = "lt2", "surface"
        text_override = {}
    panel = slots[panel_slot]
    band = _mix("FFFFFF" if dark else slots["dk2"], panel, BAND_SHARE)
    colors = {}
    for role, (slot, fallback) in {**CODE_ROLES, **text_override}.items():
        colors[role] = legible(name_for(slot, fallback), slots[slot], [panel, band], TEXT_CONTRAST)
    return {"theme": theme, "panel": name_for(panel_slot, panel_name), "highlight": band, "colors": colors}


def _mix(a: str, b: str, share: float) -> str:
    """share of color a over color b, as hex."""
    ca, cb = (tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in (a, b))
    return "".join(f"{round(x * share + y * (1 - share)):02X}" for x, y in zip(ca, cb, strict=True))


TABLE_ROW_FACTOR = 2.0  # row height as a multiple of the table's font size
GRIDLINE_SHARE = 0.12  # chart gridlines: this much ink over the background
LINE_EM = 0.47  # an average character's width in ems for running text, measured on rendered decks


def tokens_for(defs: list[LayoutDef], meta: dict[str, Any], scale: Scale | None = None) -> dict[str, Any]:
    s = scale or Scale()
    mapping = meta.get("theme_colors") or {}
    palette = meta.get("palette") or {}
    slots = slot_colors(meta)
    dark = (meta.get("generate") or {}).get("theme") == "dark"
    defaults = DARK_SLOT_COLORS if dark else DEFAULT_SLOT_COLORS
    on_prim_slot, _ = _on_primary(slots)

    def name_for(slot: str, fallback: str) -> str:
        ref = mapping.get(slot)
        if ref:
            return str(ref)
        return fallback if fallback in palette else defaults[slot]

    theme_names = {"tx1": ("dk1", "ink"), "bg1": ("lt1", "background"), "tx2": ("dk2", "primary")}

    def color_name(theme: str) -> str:  # a layout's theme color as the palette name (or hex) a build resolves
        return name_for(*theme_names[theme])

    layouts: dict[str, Any] = {}
    for ld in defs:
        fields: dict[str, Any] = {}
        for ph in ld.phs:
            kind = KIND_FOR.get(ph.kind) or ("bullets" if ph.bullets else "text")
            if ph.icon:
                kind = "icon"
            spec: dict[str, Any] = {"idx": ph.idx, "kind": kind}
            if kind in ("text", "bullets"):  # from the width text gets: less insets and a list's bullet hang
                spec["max_chars"] = estimate_chars(ph.text_w, ph.text_h, ph.size or 18)
            if kind in ("text", "bullets"):  # what check wraps the text against, line by line
                spec["line_chars"] = max(1, round(ph.text_w * 72 / ((ph.size or 18) * LINE_EM)))
                spec["max_lines"] = round(ph.text_h * 72 / ((ph.size or 18) * 1.2), 1)
            if kind == "bullets":
                spec["max_bullets"] = max(2, min(7, int(ph.text_h * 72 / ((ph.size or 18) * 1.2 * 1.5))))
                spec["max_bullet_chars"] = estimate_chars(ph.text_w, (ph.size or 18) * 2.4 / 72, ph.size or 18)
                spec["max_level"] = 1
            if kind == "table":  # rows that fit the placeholder at one line each, header included
                spec["max_rows"] = max(3, min(10, int(ph.h * 72 / (s.table * TABLE_ROW_FACTOR)) - 1))
                spec["max_cols"] = 6
            if kind == "code":  # monospace: characters a line holds and lines the panel holds, exactly
                size = ph.size or 18
                spec["max_cols"] = int(ph.text_w * 72 / (size * CODE_EM))
                spec["max_lines"] = int((ph.h - 2 * CODE_PAD_Y) * 72 / (size * CODE_PITCH))
            if ph.icon and ph.color:
                spec["color"] = color_name(ph.color)  # white on a tile or chevron
            if ph.emphasis:
                spec["emphasis"] = color_name(ph.emphasis)
            if ph.fit:
                spec["fit"] = True
            if ph.fit_max:
                spec["fit_max"] = ph.fit_max
            if ph.required:
                spec["required"] = True
            fields[ph.field] = spec
        entry: dict[str, Any] = {"template_layout": ld.name, "description": ld.description}
        if ld.heading != "title":
            entry["heading_field"] = ld.heading
        if ld.row:
            entry["row"] = True
        if ld.bleed:
            entry["bleed"] = True
        entry["fields"] = fields
        layouts[ld.key] = entry
    header_fill = name_for("dk2", "primary")
    header_text = name_for(on_prim_slot, "ink" if on_prim_slot == "dk1" else "background")
    if dark and contrast(slots["dk1"], slots["lt2"]) >= TEXT_CONTRAST:
        header_fill, header_text = name_for("lt2", "surface"), name_for("dk1", "ink")
    out: dict[str, Any] = {
        "spec_version": 1,
        "text": {"code_font": code_font(meta)},
        # Quiet chart furniture: axis labels and the legend in the muted color (ink when muted is too light
        # for 4.5:1), and gridlines a faint tint of ink.
        "chart": {"font_size": max(12, min(14, s.table)), "gap_width": 105,
                  "text_color": name_for("dk1", "ink"),
                  "axis_text_color": furniture_color(meta)[0],
                  "gridline_color": _mix(slots["dk1"], slots["lt1"], GRIDLINE_SHARE),
                  "colors": [chart_color(name_for(slot, role), slots[slot], slots["lt1"])
                             for slot, role in (("accent1", "primary"), ("accent2", "accent"),
                                                ("accent3", "muted"), ("accent4", "accent4"))]},
        # A dark header, then rows split by thin rules: no banding and no vertical lines.
        "table": {"font_size": s.table, "header_font_size": s.table, "row_height_factor": TABLE_ROW_FACTOR,
                  "max_row_height_factor": 2.65, "header_fill": header_fill, "header_text": header_text,
                  "row_fill": name_for("lt1", "background"), "text": name_for("dk1", "ink"),
                  "rule": _mix(slots["dk1"], slots["lt1"], TABLE_RULE_SHARE),
                  "status": {k: legible(v, v, [slots["lt1"]], TEXT_CONTRAST) for k, v in STATUS_COLORS.items()}},
        "layouts": layouts,
        "furniture": {"slide_numbers": bool((meta.get("generate") or {}).get("slide_numbers", True)),
                      "color": furniture_color(meta)[0]},  # decided here: muted, or ink when muted is too light
    }
    if any(fs["kind"] == "code" for ls in layouts.values() for fs in ls["fields"].values()):
        default_code = "dark" if ((meta.get("generate") or {}).get("theme") == "dark"
                                  or luminance(slots["lt1"]) < 0.18) else "light"
        code_cfg = (meta.get("generate") or {}).get("code") or {}
        out["code"] = code_tokens(meta, str(code_cfg.get("theme", default_code)), name_for)
    return out


def code_font(meta: dict[str, Any]) -> str:
    """brand.yaml fonts.code, or Menlo: it ships with macOS, and code runs are marked fixed-pitch, so
    PowerPoint on a machine without it substitutes another monospace font such as Consolas."""
    return str(((meta.get("fonts") or {}).get("code") or {}).get("family") or CODE_FONT_DEFAULT)


# ---------------------------------------------------------------- package


def _finish(blob: bytes) -> bytes:
    """Mark the package as a template, drop the stock thumbnail, fix every date and timestamp."""
    when = "2000-01-01T00:00:00Z"
    parts = []
    for name, data in read_parts(blob):
        if name == "docProps/thumbnail.jpeg":
            continue
        if name == "[Content_Types].xml":
            data = data.replace(PPTX_CT, POTX_CT)
        elif name == "_rels/.rels":
            data = re.sub(rb'<Relationship [^>]*thumbnail[^>]*/>', b"", data)
        elif name == "docProps/core.xml":
            data = re.sub(rb"(<dcterms:(?:created|modified)[^>]*>)[^<]*(</dcterms:(?:created|modified)>)",
                          lambda m: m.group(1) + when.encode() + m.group(2), data)
        parts.append((name, data))
    return rezip(parts)  # rewrites every entry with the fixed timestamp


def generate(meta: dict[str, Any], source_dir: Path) -> tuple[bytes, dict[str, Any]]:
    """brand.yaml -> (template.potx bytes, tokens.yaml data). Asset paths resolve against source_dir."""
    gen = meta.get("generate") or {}
    w_emu, h_emu = SIZES_EMU[gen.get("slide_size", "16:9")]
    w_in, h_in = w_emu / EMU, h_emu / EMU
    scale = Scale.from_meta(gen)
    mode = gen.get("mode", "projected")
    anchor = gen.get("body_anchor", "top" if mode == "read" else "middle")  # documents read from the top
    slots = slot_colors(meta)
    on_prim_slot, on_prim_theme = _on_primary(slots)
    style = Style.from_meta(gen)
    style = replace(style,
                    ramp_floor=ramp_floor(slots["dk2"], slots[on_prim_slot]),
                    on_primary=on_prim_theme,
                    section_kicker=_section_kicker(slots, on_prim_theme, style.dark))
    defs = layout_set(gen.get("layout_set", "standard"), w_in, h_in, scale, anchor, gen.get("big_number", "light"),
                      mode, style)

    for layout in defs:
        override = gen.get("layout_overrides", {}).get(layout.key)
        if override:
            layout.description = override.get("use", layout.description)
            heading = next(ph for ph in layout.phs if ph.field == layout.heading)
            heading.size = override.get("heading_size", heading.size)
            heading.bold = override.get("heading_bold", heading.bold)

    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(w_emu), Emu(h_emu)
    sld_sz = prs.part._element.find(qn("p:sldSz"))
    if sld_sz is not None and "type" in sld_sz.attrib:
        del sld_sz.attrib["type"]
    master = prs.slide_masters[0]
    theme_part = master.part.part_related_by(RT.THEME)
    write_theme(theme_part, slot_colors(meta), meta.get("fonts") or {})
    boxes = furniture_boxes(w_in, h_in, bool(gen.get("slide_numbers", True)))
    color = furniture_color(meta)[1]
    style_master(prs, w_in, h_in, boxes, color, scale)
    replace_layouts(prs, defs, boxes, color, code_font(meta))
    logo_id = gen.get("logo_on_master")
    if logo_id:
        rel = (meta.get("logos") or {}).get(logo_id)
        if rel:
            add_master_logo(prs, source_dir / rel, w_in, h_in)

    cp = prs.core_properties
    cp.title = str(meta.get("name", ""))
    cp.author = ""
    cp.last_modified_by = ""
    cp.comments = ""
    cp.revision = 1
    buf = io.BytesIO()
    prs.save(buf)
    return _finish(buf.getvalue()), tokens_for(defs, meta, scale)
