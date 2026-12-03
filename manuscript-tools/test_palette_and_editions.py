"""Tests for palette.py and editions.py: the colour tables and the repair maths."""
import pytest

import editions
import palette


# palette ---------------------------------------------------------------------------------------

def test_palette_maps_and_contrast():
    assert palette.colour_map(palette.ROLES, "dark")["1C1C1C"] == "ECE6D6"
    assert palette.colour_map(palette.ROLES, "kdp")["1C1C1C"] == "000000"
    assert palette.colour_map(palette.FILLS, "kdp")[palette.LIGHT_PAGE] is None
    assert round(palette.contrast("000000", "FFFFFF"), 1) == 21.0
    assert palette.contrast("FFFFFF", "000000") == palette.contrast("000000", "FFFFFF")


@pytest.mark.parametrize("edition,bg", [("dark", palette.DARK_PAGE), ("kdp", palette.PAPER)])
def test_every_role_meets_target(edition, bg):
    for light, colour in palette.colour_map(palette.ROLES, edition).items():
        assert palette.contrast(colour, bg) >= palette.TEXT_TARGET
        assert palette.contrast(light, palette.LIGHT_PAGE) >= palette.TEXT_TARGET


# colour helpers --------------------------------------------------------------------------------

def test_shift_until_already_ok_and_directions():
    assert editions.shift_until("abcdef", lambda c: True, 0.02) == "ABCDEF"
    lighter = editions.shift_until("2255AA", lambda c: palette.contrast(c, "0A0A0A") >= 7, 0.02)
    assert palette.contrast(lighter, "0A0A0A") >= 7
    darker = editions.shift_until("FFCC00", lambda c: palette.contrast(c, "FFFFFF") >= 7, -0.02)
    assert palette.contrast(darker, "FFFFFF") >= 7


def test_shift_until_falls_back_when_impossible():
    assert editions.shift_until("808080", lambda c: False, 0.02) == "FFFFFF"
    assert editions.shift_until("808080", lambda c: False, -0.02) == "000000"
    # starting at the extremes and moving inward still terminates
    assert editions.shift_until("000000", lambda c: False, 0.5) == "FFFFFF"
    assert editions.shift_until("FFFFFF", lambda c: False, -0.5) == "000000"
    # extremes moving outward cannot change, so fall back immediately
    assert editions.shift_until("FFFFFF", lambda c: False, 0.5) == "FFFFFF"


def test_edition_fix_fill_targets():
    dark, kdp = editions.Edition("dark"), editions.Edition("kdp")
    assert palette.contrast(dark.auto_text, dark.fix_fill("EEEEEE")) >= 7
    assert palette.contrast("000000", kdp.fix_fill("333333")) >= 7
