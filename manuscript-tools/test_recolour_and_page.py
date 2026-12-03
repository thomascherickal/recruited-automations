"""Tests for recolour.py and page.py: recolouring XML, page colour and the print panel."""
import pytest

import editions
import page
import palette
import recolour
from conftest import NS


# convert_xml -----------------------------------------------------------------------------------

RUNS = ('<w:color w:val="1C1C1C" w:themeColor="text1"/><w:color w:val="2255AA"/><w:color w:val="auto"/>'
        '<w:shd w:val="clear" w:fill="F2ECDD"/><w:shd w:val="clear" w:fill="FFFF99"/><w:shd w:fill="auto"/>'
        '<w:bottom w:val="single" w:color="9C7F35"/><w:top w:val="single" w:color="DDDDDD"/>'
        '<w:left w:val="single" w:color="auto"/><w:highlight w:val="yellow"/><w:highlight w:val="none"/>')


def test_convert_dark():
    r = editions.Report("dark")
    out = recolour.convert_xml(RUNS, editions.Edition("dark"), r)
    assert 'w:val="ECE6D6"' in out and "themeColor" not in out
    assert 'w:fill="1A1A1A"' in out and 'w:color="C9A84C"' in out
    assert 'w:val="darkYellow"' in out and 'w:val="none"' in out
    assert 'w:fill="auto"' in out and 'w:color="auto"' in out
    assert r.mapped == 3
    assert {"text auto", "text 2255AA", "fill FFFF99", "border DDDDDD"} == set(r.repaired)


def test_convert_kdp():
    r = editions.Report("kdp")
    out = recolour.convert_xml(RUNS, editions.Edition("kdp"), r)
    assert 'w:val="000000"' in out and 'w:val="auto"' in out
    assert 'w:fill="F2F2F2"' in out and 'w:color="000000"' in out
    assert 'w:val="yellow"' in out
    assert palette.contrast(r.repaired["text 2255AA"], "FFFFFF") >= 7
    assert palette.contrast(r.repaired["border DDDDDD"], "FFFFFF") >= 3
    assert palette.contrast("000000", r.repaired["fill FFFF99"]) >= 7
    assert "text auto" not in r.repaired


# page colour and panel -------------------------------------------------------------------------

def test_set_page_colour_all_paths():
    doc = f"<w:document {NS}><w:body/></w:document>"
    added = page.set_page_colour(doc, "0A0A0A")
    assert '<w:background w:color="0A0A0A"/>' in added
    assert page.set_page_colour(added.replace("0A0A0A", "FBF8F1"), "0A0A0A").count("0A0A0A") == 1
    assert "<w:background" not in page.set_page_colour(added, None)


def test_page_size_pt():
    assert page.page_size_pt('<w:pgSz w:w="8640" w:h="12960"/>') == (432.0, 648.0)
    assert page.page_size_pt("<w:body/>") == (612.0, 792.0)


@pytest.mark.parametrize("hdr", [
    f"<w:hdr {NS}></w:hdr>",
    f"<w:hdr {NS}><w:p/></w:hdr>",
    f'<w:hdr {NS}><w:p w:rsidR="1"><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:t>X</w:t></w:r></w:p></w:hdr>',
    f'<w:hdr {NS} xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office">'
    f"<w:p><w:r><w:t>X</w:t></w:r></w:p></w:hdr>",
])
def test_add_and_remove_print_panel(hdr):
    out = page.add_print_panel(hdr, 432, 648)
    assert out.count(page.PANEL_ID) == 1
    assert out.count('xmlns:v=') == 1 and out.count('xmlns:o=') == 1
    assert "width:450pt" in out
    assert page.add_print_panel(out, 432, 648) == out
    assert page.PANEL_ID not in page.remove_print_panel(out)
