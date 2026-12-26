"""The picture is built up: every part is seen from its own step on, and with it its words, its line, its zone and its piece of the ground."""
import re

import pytest

from motiondiagram import checks, parts as p, raster, scene, smil
from motiondiagram.colors import CANVAS, rgb
from motiondiagram.film import CLEARS, LIGHT, RESET, Film
from motiondiagram.spec import PLAN, SpecError, build

pytestmark = pytest.mark.draws
NAMES = {"ask": "질문", "find": "검색", "tell": "답변"}


@scene(seconds=3, still=2, backdrop=None, size=(320, 160))
def bar(c):
    return p.rect(60, 50, 160 + 40 * c.swing(), 60, p.MINT, 8)


def told(found, level="error"):
    return "\n".join(str(f) for f in found if f.level == level)


def three(**more):
    links = [dict(source="ask", target="find", label="요청"), dict(source="find", target="tell", label="결과")]
    steps = [dict(light="ask", say="하나"), dict(light="find", say="둘"), dict(light="tell", say="셋"), dict(light="all", say="넷")]
    return build({**dict(id="three", title="예시 과정", connectors=links, steps=steps), **more}, dict.fromkeys(PLAN, "x"))


def by_hand(**more):
    given = [dict(id=key, name=name, at=(200 + 300 * i, 300), width=160, shape="open", words="below", scene=bar) for i, (key, name) in enumerate(NAMES.items())]
    return three(**{**dict(canvas=(1000, 640), cards=given), **more})


def in_rows(**more):
    first, *rest = [dict(id=key, name=name, line="줄", scene=bar) for key, name in NAMES.items()]
    return three(**{**dict(zones=[dict(name="준비 구역", color="sky", cards=[first]), dict(name="처리 구역", color="mint", cards=rest)]), **more})


def pixel(film, t, x, y):
    return raster.image(film.frame(t), int(film.layout.width)).convert("RGB").getpixel((round(x), round(y)))


@pytest.mark.parametrize("made", [by_hand, in_rows])
def test_a_part_is_drawn_from_its_own_step_on(made):
    film = Film(made())
    assert film.starts["ask"] < film.starts["find"] < film.starts["tell"]
    for key, name in NAMES.items():
        start = film.starts[key]
        assert not any(name in film.body(t) for t in [CLEARS + k * .2 for k in range(int(start * 5))] if t < start), key
        assert all(name in film.body(t) for t in (start + .1, start + 2, film.seconds - .1)), key
    for line, words in (("ask-to-find", "요청"), ("find-to-tell", "결과")):
        begin, end = film.drawn[line]
        assert words not in film.body(begin) and words in film.body(end) and words in film.body(film.seconds - .1)


@pytest.mark.parametrize("made", [by_hand, in_rows])
def test_the_finished_picture_at_the_beginning_leaves_before_the_first_step(made):
    film = Film(made())
    assert all(words in film.body(0) for words in (*NAMES.values(), "요청", "결과", "넷")) and film.body(0) == film.body(film.seconds)
    assert CLEARS <= .3 and film.starts["ask"] == RESET
    for t in (CLEARS, RESET - .02):                                             # the title and the caption bar are left, and nothing between them
        seen, k = raster.image(film.frame(t), 500).convert("RGB"), 500 / float(film.layout.width)
        between = seen.crop((0, round(100 * k), 500, int(float(film.layout.caption.y) * k) - 2))
        assert between.getcolors() == [(between.width * between.height, rgb(CANVAS))]
    assert "넷" not in film.body(CLEARS) and "하나" in film.body(1)


@pytest.mark.parametrize("made", [in_rows(), by_hand(zones=[dict(name="준비 구역", color="sky", box=(80, 180, 240, 300)), dict(name="처리 구역", color="mint", box=(360, 180, 580, 300))])],
                         ids=["rows", "by hand"])
def test_a_zone_comes_with_the_step_of_its_first_part(made):
    film = Film(made)
    for box, slot in zip(film.layout.zones, film.slots):
        x, y = box.x + 9, box.bottom - 9
        assert pixel(film, slot.start - .05 if slot.start else CLEARS, x, y) == rgb(CANVAS)
        assert pixel(film, slot.start + 1.2, x, y) == pixel(film, 0, x, y) != rgb(CANVAS)


def test_a_piece_of_the_ground_comes_with_its_part():
    stage = lambda g: p.rect(0, 150, g.width, 20, p.GOLD)
    under = lambda g: p.rect(g.box["find"].x, 480, 60, 20, p.ROSE)
    film = Film(by_hand(ground=[stage, ("find", under)]))
    x, start = film.layout.cards["find"].x + 9, film.slots[1].start
    assert all(pixel(film, t, 9, 160) == rgb(p.GOLD) for t in (0, .1, CLEARS, start + 1))
    assert pixel(film, start - .05, x, 490) == rgb(CANVAS) and pixel(film, start + LIGHT + .1, x, 490) == pixel(film, 0, x, 490) == rgb(p.ROSE)
    alone = Film(by_hand(ground=stage))
    assert pixel(alone, CLEARS, 9, 160) == rgb(p.GOLD)


@pytest.mark.parametrize("ground, message", [
    ("floor", "DIAGRAM: ground must be a function that takes g and returns SVG text, or a list of such functions and (card id, function)"),
    ([("find", "floor")], "ground[0]: ground must be a function"),
    ([lambda g: "", ("nobody", lambda g: "")], "ground[1]: no card called 'nobody'; the cards are ask, find, tell"),
])
def test_a_wrong_ground_is_named(ground, message):
    with pytest.raises(SpecError, match=re.escape(message)):
        by_hand(ground=ground)


def test_every_piece_of_the_ground_is_checked():
    words = lambda g: p.text(g.box["find"].x + 80, 300, "바탕 글자", 20, p.INK)
    assert "the words '바탕 글자' lie under the picture of 'find'" in told(checks.findings(by_hand(ground=[lambda g: "", ("find", words)]), motion=False))


def test_a_line_to_a_part_that_is_not_there_yet_is_found():
    early = [dict(light="ask", say="하나", draw=["ask-to-find"]), dict(light="find", say="둘", draw=["find-to-tell"]), dict(light="tell", say="셋", draw=[]), dict(light="all", say="넷")]
    said = told(checks.findings(by_hand(steps=early), motion=False))
    assert "step 1: draws 'ask-to-find', but 'find' comes only in step 2" in said and "step 2: draws 'find-to-tell', but 'tell' comes only in step 3" in said
    assert "comes only" not in told(checks.findings(by_hand(), motion=False))


@pytest.mark.parametrize("made", [by_hand, in_rows])
def test_the_moving_svg_builds_up_in_the_same_way(made):
    from PIL import ImageChops, ImageStat
    film = Film(made())
    svg = film.moving()
    for t in (0, .1, .4, film.starts["find"] - .1, film.starts["find"] + 1, film.starts["tell"] - .1, film.seconds - 1):
        one, two = (raster.image(picture, 500).convert("RGB") for picture in (smil.frozen(svg, t), film.frame(t)))
        assert max(ImageStat.Stat(ImageChops.difference(one, two)).mean) < .6, t
