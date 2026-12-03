"""Page colour and the full-page dark panel that makes dark pages print dark."""
import re

from palette import DARK_PAGE
from recolour import HEX

PANEL_ID = "recruited-dark-page"
VML_NS = ('xmlns:v="urn:schemas-microsoft-com:vml"', 'xmlns:o="urn:schemas-microsoft-com:office:office"')


def set_page_colour(document_xml, page):
    """Set, add or (page=None) remove the document's page colour."""
    if page is None:
        return re.sub(r"<w:background\b[^>]*/>", "", document_xml)
    if "<w:background " in document_xml:
        return re.sub(rf'(<w:background\b[^>]*w:color=")({HEX})(")', rf"\g<1>{page}\g<3>", document_xml)
    return re.sub(r"(<w:document\b[^>]*>)", rf'\1<w:background w:color="{page}"/>', document_xml, count=1)


def page_size_pt(document_xml):
    m = re.search(r'<w:pgSz\b[^>]*w:w="(\d+)"[^>]*w:h="(\d+)"', document_xml)
    return (int(m.group(1)) / 20, int(m.group(2)) / 20) if m else (612.0, 792.0)


def add_print_panel(header_xml, width, height):
    """Put a full-page dark rectangle behind the text, anchored in the header, so dark pages print dark."""
    if PANEL_ID in header_xml:
        return header_xml
    tag = re.search(r"<w:hdr\b[^>]*>", header_xml).group(0)
    new_tag = tag
    for ns in VML_NS:
        if ns.split("=")[0] not in tag:
            new_tag = new_tag[:-1] + " " + ns + ">"
    bleed = 9
    panel = (f'<w:r><w:pict><v:rect id="{PANEL_ID}" o:allowincell="f" stroked="f" fillcolor="#{DARK_PAGE}" '
             f'style="position:absolute;margin-left:{-bleed}pt;margin-top:{-bleed}pt;'
             f'width:{width + 2 * bleed}pt;height:{height + 2 * bleed}pt;z-index:-251660288;'
             f'mso-position-horizontal-relative:page;mso-position-vertical-relative:page"/></w:pict></w:r>')
    xml = header_xml.replace(tag, new_tag, 1)
    first = re.search(r"<w:p\b[^>]*?/>|<w:p\b[^>]*>", xml)
    if first is None:
        return xml.replace("</w:hdr>", f"<w:p>{panel}</w:p></w:hdr>")
    if first.group(0).endswith("/>"):
        opening = first.group(0)[:-2].rstrip() + ">"
        return xml[:first.start()] + opening + panel + "</w:p>" + xml[first.end():]
    at = first.end()
    ppr = re.match(r"\s*<w:pPr>.*?</w:pPr>", xml[at:], flags=re.S)
    if ppr:
        at += ppr.end()
    return xml[:at] + panel + xml[at:]


def remove_print_panel(header_xml):
    return re.sub(rf'<w:r><w:pict><v:rect id="{PANEL_ID}"[^>]*/></w:pict></w:r>', "", header_xml)
