"""generic_icons.py: lookup order, search, and checks on drawn icons."""
import json
from xml.etree import ElementTree as ET

import pytest
from conftest import SCRIPTS, load_script

gi = load_script("generic_icons")
BOX = {"type": "rect", "x": 4, "y": 4, "width": 16, "height": 16, "rx": 2}


def source(*shapes, **icon):
    return {"icons": [{"name": "zz-part", "label": "Part", "searched": ["zzqqx"], "shapes": list(shapes), **icon}]}


def test_lookup_prefers_catalogue_then_falls_back_to_tabler():
    assert gi.lookup("laptop") == gi.catalogue()["laptop"]
    assert "mail" not in gi.catalogue() and 'stroke-width="1.5"' in gi.lookup("mail")
    with pytest.raises(KeyError, match="custom-icons.md"):
        gi.lookup("zz-part")


def test_every_bundled_icon_is_well_formed_and_uncoloured():
    for name in gi.tabler():
        svg = gi.lookup(name)
        ET.fromstring(svg)
        assert "#" not in svg, name
        assert not name.startswith("brand-")


def test_search_by_name_and_tag():
    assert gi.search(["mail"])[0] == "mail"
    assert "mail" in gi.search(["envelope"], 50)
    assert gi.search(["zzqqx"]) == [] and gi.search([" "]) == []


def test_drawn_icon_builds_clean():
    built, errors, warnings = gi.build(source(BOX, {"type": "line", "x1": 8, "y1": 12, "x2": 16, "y2": 12}, {"type": "circle", "cx": 12, "cy": 8, "r": 1, "solid": True}))
    assert errors == [] and warnings == []
    root = ET.fromstring(built["zz-part"])
    assert [child.get("fill") for child in root] == [None, None, "currentColor"]


@pytest.mark.parametrize("data, text", [
    (source({"type": "circle", "cx": 12, "cy": 12, "r": 9.5}), "leaves 2..22"),
    (source({"type": "path", "d": "M4 6C4 -6 20 -6 20 6"}), "leaves 2..22"),
    (source({**BOX, "fill": "#FF9900"}), "unsupported keys fill"),
    (source({**BOX, "width": "wide"}), "cannot read geometry"),
    (source({"type": "path", "d": "M"}), "cannot read geometry"),
    (source({"type": "path", "d": 5}), "cannot read geometry"),
    (source(BOX, name="mail"), "already exists"),
    (source(BOX, name="aws-lambda"), "never drawn"),
    (source(BOX, searched=[]), "searched"),
    ({"family": "tabler-filled", **source(BOX)}, "tabler-outline"),
    ([], "non-empty list"),
])
def test_bad_icons_are_reported(data, text):
    _, errors, _ = gi.build(data)
    assert any(text in e for e in errors), errors


def test_small_outlined_box_warns():
    _, errors, warnings = gi.build(source({"type": "rect", "x": 10, "y": 10, "width": 2.5, "height": 2.5}))
    assert errors == [] and "closes the opening" in warnings[0]


def test_drawn_icon_reaches_a_diagram(tmp_path, monkeypatch):
    path = tmp_path / "custom-icons.json"
    path.write_text(json.dumps(source({"type": "path", "d": "M5 12h14"})), encoding="utf-8")
    monkeypatch.syspath_prepend(str(SCRIPTS / "pygen"))
    import awsdiag
    monkeypatch.setattr(awsdiag, "_drawn", {})
    awsdiag.load_icons(path)
    assert "M5 12h14" in awsdiag._icon("zz-part", 10, 20, 32)
    assert 'x="10" y="20"' in awsdiag._icon("mail", 10, 20, 24)
