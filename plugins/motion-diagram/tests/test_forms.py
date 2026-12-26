"""Pages of any colour, and pictures that are placed by hand: discs, open pictures, curves, a picture under everything."""
import math
import re
import subprocess
import sys
from pathlib import Path

import pytest

from motiondiagram import cards, checks, parts as p, raster, scene, scenes
from motiondiagram.colors import CANVAS, INK, NAMES, OWN, SUB, Page, contrast
from motiondiagram.film import HOLD, Film
from motiondiagram.layout import Box, arrange
from motiondiagram.spec import PLAN, SpecError, build, load

pytestmark = pytest.mark.draws
SKILL = Path(__file__).resolve().parents[1] / "skills" / "motion-diagram"
TOOL = SKILL / "scripts" / "motion_diagram.py"
GRID = Path(__file__).resolve().parent / "diagrams"


@scene(seconds=3, still=2, backdrop=p.MIND, size=(200, 200))
def dot(c):
    return p.circle(100 + 40 * c.swing(), 100, 30, p.SKY)


@scene(seconds=3, still=2, backdrop=None, size=(200, 120))
def bare(c):
    return p.circle(100 + 40 * c.swing(), 60, 30, p.MINT)


def told(found, level="error"):
    return "\n".join(str(f) for f in found if f.level == level)


def ring(pieces=None, lines=None, steps=None, **more):
    """Three pieces on a ring: two discs and an open picture."""
    given = pieces or [dict(id="ask", name="질문", term="Ask", at=(640, 230), width=160, shape="round", words="right", scene=dot),
                       dict(id="find", name="검색", term="Find", at=(940, 560), width=160, shape="round", words="right", scene=dot),
                       dict(id="tell", name="답변", term="Tell", at=(340, 560), width=200, shape="open", words="below", scene=bare)]
    links = lines if lines is not None else [dict(source=a, target=b, label="값", bend=.2) for a, b in (("ask", "find"), ("find", "tell"), ("tell", "ask"))]
    base = dict(id="ring", title="예시 고리", canvas=(1280, 860), cards=given, connectors=links)
    return build({**base, **({"steps": steps} if steps else {}), **more}, dict.fromkeys(PLAN, "x"))


def grid(**more):
    """Three cards in a row, placed by the generator."""
    given = [dict(id=key, name=name, line="줄", scene=dot.but(size=(320, 160))) for key, name in (("ask", "질문"), ("find", "검색"), ("tell", "답변"))]
    return build({**dict(id="demo", title="예시 도표", cards=given, connectors=[dict(source="ask", target="find", label="값"), dict(source="find", target="tell", label="값")]), **more},
                 dict.fromkeys(PLAN, "x"))


# --- the page ----------------------------------------------------------------
def test_the_usual_page_leaves_every_colour():
    svg = f'<rect fill="{p.GOLD}"/><path d="M0 0" stroke="{INK}"/>'
    assert Page("dark").paint(svg) == Page(CANVAS).paint(svg) == svg and Page("dark").canvas == CANVAS


@pytest.mark.parametrize("value", ["light", "#faf5ea", "#e8eef5", "#0c1d36", "#1f3b2d", "black"])
def test_words_can_be_read_on_a_page_of_any_colour(value):
    page = Page(value)
    assert page.turn(CANVAS) == page.canvas == {"light": "#ffffff", "black": "#000000"}.get(value, value)
    for tint in (INK, SUB):
        assert contrast(page.turn(tint), page.canvas) >= 4.5
    for name in ("gold", "sky", "violet", "mint", "rose", "amber", "green", "grey"):
        assert contrast(page.turn(NAMES[name]), page.canvas) >= 3.9, name
    assert len({page.turn(NAMES[name]) for name in NAMES if name != "black"}) == len(NAMES) - 1       # still told apart


def test_a_page_between_light_and_dark_is_refused():
    with pytest.raises(SpecError, match="page: #808080 is neither light nor dark enough"):
        grid(page="#808080")
    with pytest.raises(SpecError, match="page: unknown colour 'sunny'"):
        grid(page="sunny")


def test_things_keep_the_colour_they_have():
    white = Page("light")
    assert "#e8c49a" in OWN and all(white.turn(tint) == tint for tint in OWN)       # skin, cardboard, the body of a robot
    assert "#e8c49a" in white.paint(p.person(0, 0))
    assert white.turn(p.MIND) != p.MIND and checks.raster is raster


def corner(svg, width=320):
    return "#%02x%02x%02x" % raster.image(svg, width).convert("RGB").getpixel((2, 2))


def test_the_whole_film_stands_on_its_page():
    for value, seen in ((None, CANVAS), ("light", "#ffffff"), ("#0c1d36", "#0c1d36")):
        film = Film(grid(**({"page": value} if value else {})))
        assert corner(film.frame(0)) == corner(film.frame(film.slots[1].start + 1)) == seen
    assert INK not in re.sub("<desc>.*</desc>", "", Film(grid(page="light")).frame(3)) and INK in Film(grid()).frame(3)


def test_a_picture_can_keep_its_colours():
    kept, light = dot.but(size=(320, 160), keep=True), dot.but(size=(320, 160), backdrop="#fdf6e3")
    for drawn, inside in ((kept, p.MIND), (light, "#fdf6e3"), (dot.but(size=(320, 160)), Page("light").turn(p.MIND))):
        made = grid(page="light", cards=[dict(id="one", name="하나", line="줄", scene=drawn)], connectors=[])
        assert inside in Film(made).frame(0)


def test_checks_look_at_the_page_that_is_shown():
    assert checks.findings(grid(page="light")) == checks.findings(ring(page="#faf5ea")) == []


# --- placed by hand ----------------------------------------------------------
def test_pieces_stand_where_they_are_put():
    made = ring()
    layout = arrange(made)
    assert (layout.width, layout.height) == (1280, 860)
    assert layout.cards["ask"] == Box(560, 150, 160, 160) and layout.cards["tell"] == Box(240, 500, 200, 120)     # at= is the middle, width= decides the height
    ask, tell = layout.names["ask"], layout.names["tell"]
    assert ask.x > layout.cards["ask"].right and abs(ask.y + ask.h / 2 - 230) < 6
    assert tell.y > layout.cards["tell"].bottom and abs(tell.x + tell.w / 2 - 340) < 1
    assert checks.findings(made) == []


def test_words_on_every_side_stay_clear_of_the_picture():
    for side in ("left", "right", "above", "below", (60, 640)):
        made = ring([dict(id="ask", name="질문", term="Ask", line="첫 줄\n둘째 줄", at=(640, 430), width=160, shape="round", words=side, scene=dot)], [])
        layout = arrange(made)
        block, picture = layout.names["ask"], layout.cards["ask"]
        assert not block.meets(picture) and checks.findings(made) == [], side
        assert {"left": block.right <= picture.x, "right": block.x >= picture.right, "above": block.bottom <= picture.y,
                "below": block.y >= picture.bottom}.get(side, (block.x, block.y) == (60, 640))
    hidden = ring([dict(id="ask", name="질문", at=(640, 430), width=160, shape="round", words="none", number=False, scene=dot)], [])
    assert arrange(hidden).names == {} and 'aria-label="질문"' not in Film(hidden).frame(0) and "질문" in Film(hidden).describe()


def in_a_disc(draw, **more):
    """What the checks say about a disc that shows this drawing."""
    look = scene(seconds=3, still=2, size=(200, 200), backdrop=p.MIND, **more)(draw)
    return told(checks.findings(ring(pieces=[dict(id="ask", name="질문", at=(640, 430), width=160, shape="round", words="right", scene=look)], lines=[])), "warning")


@pytest.mark.parametrize("where, box", [("lower right", (109, 151, 64, 27)), ("lower left", (18, 150, 70, 30)), ("upper right", (120, 12, 60, 30)), ("right", (150, 80, 48, 60))])
@pytest.mark.parametrize("fill", ["none", "#3a2f63"])
def test_a_box_that_the_edge_of_a_disc_cuts_off_is_found(where, box, fill):
    said = in_a_disc(lambda c: p.rect(*box, fill, 7, stroke=p.MINT, sw=2))
    assert "is cut off by the edge of the disc" in said and f"({where})" in said


@pytest.mark.parametrize("draw", [
    lambda c: p.rect(86, 151, 64, 27, "#3a2f63", 7, stroke=p.MINT, sw=2),                          # well inside
    lambda c: p.line([(0, 150), (200, 150)], p.SKY, 2),                                            # a floor
    lambda c: p.rect(0, 178, 200, 22, "#123a4a"),      # the ground under it
    lambda c: p.rect(0, 0, 200, 200, "#204060") + p.circle(100, 100, 30, p.GOLD),                  # a picture that fills the disc
    lambda c: p.path("M-10 40C60 80 140 80 210 40", p.GOLD, 3),                                    # a road from edge to edge
])
def test_what_runs_from_edge_to_edge_or_stays_inside_is_left_alone(draw):
    assert "edge of the disc" not in in_a_disc(draw)


def test_the_edge_of_a_disc_is_looked_at_in_every_round():
    def later(c):
        return p.rect(109 if c.round else 80, 151, 64, 27, "none", 7, stroke=p.MINT, sw=2)
    look = scene(seconds=3, still=2, size=(200, 200), backdrop=p.MIND)(later)
    pieces = [dict(id=key, name=name, at=at, width=160, shape="round", words="right", scene=look if key == "ask" else dot) for key, name, at in
              (("ask", "질문", (420, 430)), ("find", "검색", (900, 430)))]
    lines = [dict(source="ask", target="find", label="값", bend=.2), dict(source="find", target="ask", label="답", bend=.2)]
    steps = [dict(light="ask", say="하나"), dict(light="find", say="둘"), dict(light="ask", say="셋"), dict(light="all", say="넷")]
    assert "is cut off by the edge of the disc (lower right) in round 2" in told(checks.findings(ring(pieces=pieces, lines=lines, steps=steps)), "warning")


def test_what_fades_on_an_open_picture_does_not_leap():
    @scene(seconds=4, still=2.4, backdrop=None, returns="fades", size=(256, 84))
    def says(c):
        return p.person(28, 80), p.bubble(64, 16, 184, 40, p.GOLD, opacity=p.fade(c.t, .2))
    made = ring([dict(id="ask", name="질문", at=(640, 430), width=256, shape="open", number=False, words="below", scene=says)], [])
    assert checks.findings(made) == []


def test_a_card_can_be_placed_and_sized_too():
    made = ring([dict(id="one", name="하나", line="줄", at=(300, 330), width=400, scene=dot.but(size=(320, 200))),
                 dict(id="two", name="둘", line="줄", at=(900, 500), width=240, scene=dot.but(size=(320, 160)))], [dict(source="one", target="two", label="값")])
    layout = arrange(made)
    one, two = layout.cards["one"], layout.cards["two"]
    assert one.w == 400 and abs(one.h - (200 + 92) * 400 / 320) < .01 and abs(two.h - 252 * 240 / 320) < .01       # a taller picture makes a taller card
    assert checks.findings(made) == []


def test_entries_that_belong_to_the_other_way_of_placing_are_named():
    with pytest.raises(SpecError, match=r"cards\[0\]: 'at' needs canvas=\(width, height\)"):
        grid(cards=[dict(id="one", name="하나", line="줄", scene=dot.but(size=(320, 160)), at=(100, 100))], connectors=[])
    with pytest.raises(SpecError, match=r"cards\[0\]: 'at' is missing"):
        ring([dict(id="one", name="하나", scene=dot, width=100)], [])
    with pytest.raises(SpecError, match="picture 200 wide and 200 high does not fit into a row of cards"):
        grid(cards=[dict(id="one", name="하나", line="줄", scene=dot)], connectors=[])
    with pytest.raises(SpecError, match="shape must be"):
        ring([dict(id="one", name="하나", scene=dot, at=(300, 300), width=100, shape="star")], [])
    with pytest.raises(SpecError, match="flow"):
        ring(flow="columns")
    with pytest.raises(SpecError, match=r"connectors\[0\]: 'source' is missing"):
        ring(lines=[dict(target="ask", label="값")])


# --- lines -------------------------------------------------------------------
def test_a_line_runs_from_edge_to_edge():
    layout = arrange(ring(lines=[dict(source="ask", target="find", label="값"), dict(source="find", target="tell", label="값")]))
    first, second = layout.routes["ask-to-find"], layout.routes["find-to-tell"]
    assert len(first) == 2 and all(85 <= math.dist(end, middle) <= 90 for end, middle in ((first[0], (640, 230)), (first[-1], (940, 560))))
    assert 440 < second[-1][0] < 452                                            # the edge of the open picture, with a little air


def test_a_line_can_bow_and_follow_a_ring():
    layout = arrange(ring())
    bowed = layout.routes["ask-to-find"]
    middle = bowed[len(bowed) // 2]
    assert len(bowed) > 10 and middle[0] > 790 + 40 and middle[1] < 395 - 40                 # to the left of its way: outside on a ring that runs clockwise
    round_ = p.arc(640, 480, 300, 250, -90, 0)
    assert round_[0] == pytest.approx((640, 230)) and round_[-1] == pytest.approx((940, 480))
    on_it = arrange(ring(lines=[dict(source="ask", target="find", label="값", points=p.arc(640, 560, 300, 330, -90, 0))])).routes["ask-to-find"]
    assert all(abs(((x - 640) / 300) ** 2 + ((y - 560) / 330) ** 2 - 1) < .01 for x, y in on_it[1:-1])
    assert p.around(0, 0, 10, 20, 4) == [pytest.approx(q, abs=1e-6) for q in ((0, -20), (10, 0), (0, 20), (-10, 0))]


def test_points_are_kept_or_made_smooth():
    way = [(720, 230), (1100, 230), (1100, 420), (940, 420), (940, 480)]
    kept, soft = (arrange(ring(lines=[dict(source="ask", target="find", label="값", points=way, smooth=smooth)])).routes["ask-to-find"] for smooth in (False, True))
    assert (1100, 230) in kept and (1100, 420) in kept and len(kept) == 5
    assert len(soft) > 30 and any(math.dist(q, (1100, 230)) < 1 for q in soft)


def test_one_corner_is_enough_between_two_named_ends():
    way = arrange(ring(lines=[dict(source="ask", target="find", label="값", leave="right", enter="top", points=[(1000, 230)])])).routes["ask-to-find"]
    assert (1000, 230) in [tuple(point) for point in way] and len(way) == 3
    with pytest.raises(SpecError, match="needs a start and an end"):
        ring(lines=[dict(source="ask", target="find", label="값", points=[(1000, 230)])])


def test_points_lead_on_to_the_sides_that_are_named():
    way = arrange(ring(lines=[dict(source="ask", target="find", label="값", leave="right", enter=("top", .5), points=[(1000, 230), (1000, 400)])])).routes["ask-to-find"]
    assert way[0] == pytest.approx((727, 230), abs=1.5) and (1000, 400) in way and way[-1][1] == pytest.approx(473, abs=2)
    with pytest.raises(SpecError, match=r"connectors\[0\]: leave names a side of the source, and this line has none"):
        ring(lines=[dict(target="ask", points=[(300, 230), (980, 230)], leave="right")])


def test_a_line_that_misses_its_piece_is_found():
    lines = [dict(source="ask", target="find", label="값", points=[(760, 240), (900, 330)]), dict(id="ride", target="tell", points=[(300, 700), (420, 700)])]
    found = told(checks.findings(ring(lines=lines), motion=False))
    assert "connector ask-to-find: starts 40 px away from 'ask'" in found and "connector ask-to-find: ends 153 px away from 'find'" in found
    assert "connector ride: passes 80 px away from 'tell', which should ride on it" in found


def test_a_line_can_start_at_one_thing_in_a_wide_picture():
    """The whole width of an open picture is its own, but a line may leave from the robot in it, not from its edge."""
    line = dict(source="tell", target="find", label="값")
    edge, there, led = (arrange(ring(lines=[{**line, **more}])).routes["tell-to-find"] for more in
                        ({}, dict(leave=(360, 540)), dict(leave=(360, 540), points=[(500, 420), (820, 420)], smooth=True)))
    assert edge[0][0] > 440 and there[0] == (360, 540) and 850 < there[-1][0] < 856          # the other end still stops at the edge
    assert led[0] == (360, 540) and any(math.dist(q, (500, 420)) < 1 for q in led) and led[-1][0] < 856
    ends = arrange(ring(lines=[{**line, "enter": (940, 540)}])).routes["tell-to-find"]
    assert ends[-1] == (940, 540)
    with pytest.raises(SpecError, match=r"connectors\[0\]: a place \(x, y\) needs canvas=\(width, height\)"):
        grid(connectors=[dict(source="ask", target="find", label="값", leave=(100, 100))])


def test_a_piece_can_ride_on_its_line():
    """A message between two lifelines: the line belongs to the piece and runs behind it."""
    made = ring([dict(id="ask", name="요청", at=(640, 330), width=150, shape="open", words="above", scene=dot.but(size=(200, 80))),
                 dict(id="reply", name="응답", at=(640, 560), width=150, shape="open", words="above", scene=dot.but(size=(200, 80)))],
                [dict(target="ask", points=[(300, 330), (980, 330)]), dict(target="reply", points=[(980, 560), (300, 560)], dashed=True)])
    film = Film(made)
    assert made.steps[0].draw == ["ask"] and made.steps[1].draw == ["reply"]
    assert film.layout.routes["ask"] == [(300, 330), (980, 330)] and film.slots[1].lights["reply"] == film.slots[1].draws[0][2]
    assert "stroke-dasharray" in film._connector(film.by_id["reply"], 1, 1) and "stroke-dasharray" not in film._connector(film.by_id["ask"], 1, 1)
    assert checks.findings(made) == []
    body = film.body(film.seconds - 1)
    assert body.index(film._pulses(film.seconds - 1)[:60]) < body.index("ring-all-ask")                     # the pulse passes behind the piece


def test_a_label_can_be_put_somewhere():
    made = ring(lines=[dict(source="ask", target="find", label="고른 값", label_at=(1000, 330))])
    label = arrange(made).labels["ask-to-find"]
    assert abs(label.box.x + label.box.w / 2 - 1000) < 1 and abs(label.box.y + label.box.h / 2 - 330) < 1.5


# --- what stands under everything ----------------------------------------------
def test_the_ground_is_drawn_once_under_everything():
    seen = []

    def floor(g):
        seen.append(g)
        return p.rect(0, g.height - 300, g.width, 100, p.SIM) + p.text(200, 700, "가상 세계", 20, g.ink)
    film = Film(ring(ground=floor, page="light"))
    body = film.body(3)
    assert len(seen) == 1 and seen[0].width == 1280 and Page("light").turn(p.SIM) in body
    assert body.index(Page("light").turn(p.SIM)) < body.index("<g ") and film.body(9).count('aria-label="가상 세계"') == 1


def test_a_zone_is_a_frame_with_a_name():
    made = ring(zones=[dict(name="구역", color="sky", box=(60, 130, 1160, 620))])
    layout = arrange(made)
    assert layout.zones == [Box(60, 130, 1160, 620)] and layout.zone_titles[0].x > 60 and checks.findings(made) == []
    with pytest.raises(SpecError, match=r"zones\[0\]: 'box' is missing"):
        ring(zones=[dict(name="구역")])


# --- what is wrong is found ------------------------------------------------------
def changed(which, **entries):
    base = [dict(id="ask", name="질문", term="Ask", at=(640, 230), width=160, shape="round", words="right", scene=dot),
            dict(id="find", name="검색", term="Find", at=(940, 560), width=160, shape="round", words="right", scene=dot),
            dict(id="tell", name="답변", term="Tell", at=(340, 560), width=200, shape="open", words="below", scene=bare)]
    return [{**card, **(entries if card["id"] == which else {})} for card in base]


@pytest.mark.parametrize("pieces, lines, message", [
    (changed("find", at=(700, 330)), [], "card ask: lies on the picture of 'find'"),
    (changed("find", at=(1180, 560)), [], "card find: its words run out of the picture"),
    (changed("tell", at=(60, 560)), [], "card tell: runs out of the picture"),
    (changed("ask", at=(120, 100), width=120), [], "card ask: lies on the title"),
    (changed("tell", at=(340, 690)), [], "card tell: its words lie on the caption bar"),
    (changed("tell", at=(790, 250)), [], "card tell: lies on the words of 'ask'"),
    (changed("tell", at=(640, 480)), [dict(source="ask", target="find", label="값", points=[(640, 310), (605, 420), (605, 560), (860, 560)])], "connector ask-to-find: runs through the picture of 'tell'"),
    (None, [dict(source="find", target="tell", label="값", points=[(860, 600), (340, 660), (340, 620)])], "connector find-to-tell: runs through the words of 'tell'"),
    (None, [dict(source="ask", target="find", label="값", label_at=(940, 560))], "connector ask-to-find: its label '값' lies on the picture of 'find'"),
    (None, [dict(source="ask", target="find", label="값", label_at=(780, 225))], "connector ask-to-find: its label '값' lies on the words of 'ask'"),
])
def test_faults_of_a_placed_picture(pieces, lines, message):
    assert message in told(checks.findings(ring(pieces, lines), motion=False))


def test_an_open_picture_is_only_what_is_seen_of_it():
    """Its corners are empty: a line may pass there, and so may another piece."""
    pieces = changed("find", at=(440, 380), width=100, words="none")
    lines = [dict(source="ask", target="find", label="값", points=[(560, 230), (260, 230), (260, 330), (384, 380)])]
    near = changed("tell", at=(505, 440), width=240, words="below")
    assert "'tell'" not in told(checks.findings(ring(changed("find", at=(640, 720), width=100, words="none"), []), motion=False))
    assert "lies on" not in told(checks.findings(ring([near[0], pieces[1], {**near[2], "at": (540, 470)}], lines), motion=False))


def test_words_of_the_ground_are_looked_at():
    ground = lambda g: p.text(640, 235, "가상 세계", 20, g.ink) + p.text(1100, 200, "멀리", 20, g.ink)
    found = told(checks.findings(ring(ground=ground), motion=False))
    assert "ground: the words '가상 세계' lie under the picture of 'ask'" in found and "멀리" not in found
    assert "ground: fails: ZeroDivisionError" in told(checks.findings(ring(ground=lambda g: 1 / 0), motion=False))


def test_words_have_to_stay_inside_a_disc():
    @scene(seconds=2, backdrop=p.MIND, size=(200, 200))
    def corner_words(c):
        return p.text(40, 30, "구석", 14) if c.words else p.tick(100, 100)
    found = told(checks.findings(ring([dict(id="ask", name="질문", at=(640, 430), width=160, shape="round", scene=corner_words)], []), motion=False))
    assert "card ask: the words '구석' in corner_words run out of the picture" in found


# --- the story --------------------------------------------------------------------
def test_pieces_without_a_number_are_not_counted():
    goal = dict(id="goal", name="목표", at=(170, 250), width=160, shape="open", words="none", number=False, scene=bare)
    made = ring([goal, *changed("")], steps=[dict(light="goal", say="가"), dict(light="ask", say="나"), dict(light=["find", "goal"], say="다"), dict(light="tell", say="라"), dict(light="all", say="마")])
    assert [card.number for card in made.cards.values()] == [0, 1, 2, 3]
    assert [step.badge for step in made.steps] == ["start", "1", "2", "3", "loop"]
    assert [cards.file_name(card, "gif") for card in cards.in_order(made)] == ["01-ask.gif", "02-find.gif", "03-tell.gif", "goal.gif"]
    assert "goal" in Film(made).body(1) and checks.findings(made) == []


def test_only_the_piece_that_is_explained_moves():
    from PIL import ImageChops
    film = Film(ring())
    picture = lambda t: raster.image(film.frame(t), 900).convert("RGB")
    for slot in film.slots[:-1]:
        (key, at), = slot.lights.items()
        box = film.layout.cards[key].grown(4)
        moved = ImageChops.difference(picture(at + 1), picture(at + 1.4)).getbbox()
        assert moved and all(low * 900 / 1280 - 2 <= v <= high * 900 / 1280 + 2 for v, low, high in zip(moved, (box.x, box.y, box.x, box.y), (box.right, box.bottom) * 2)), key
        assert ImageChops.difference(picture(slot.stops[key] + .05), picture(slot.end - HOLD + .05)).getbbox() is None, key


def test_a_placed_film_starts_and_ends_finished():
    film = Film(ring())
    assert film.finished().replace(film._words(), "") == film.frame(0)
    svg = film.moving(4)
    assert checks._changed(re.sub(r"<animate\w*[^>]*/>", "", svg), film.finished(), 640) == 0


def test_one_card_can_show_its_last_round():
    @scene(seconds=4, still=2, backdrop=p.DESK, size=(200, 200))
    def counts(c):
        return p.circle(60 + 40 * c.round, 100, 10, p.SKY)
    pieces = [{**card, "scene": counts} for card in changed("find", still_round="last", shape="round")]
    made = ring(pieces, steps=[dict(light="ask", say="가"), dict(light="find", say="나"), dict(light="tell", say="다"), dict(light="ask", say="라"),
                               dict(light="find", say="마"), dict(light="all", say="바")])
    shown = {int(x) for x in re.findall(r'cx="(\d+)" cy="100"', Film(made).finished())}
    assert shown == {60, 100} and made.cards["find"].shown == 1 and made.cards["ask"].shown == 0


# --- files of single pieces ----------------------------------------------------------
def test_a_disc_and_an_open_picture_as_files(tmp_path):
    made = ring()
    ask, tell = made.cards["ask"], made.cards["tell"]
    plain = raster.image(cards.still(made, ask, cards.Style()), 600)
    assert plain.getpixel((3, 3)) == (10, 10, 10, 255)                          # it brings its page along, or its words could not be read elsewhere
    assert 'aria-label="질문"' in cards.still(made, ask, cards.Style()) and 'aria-label="1"' not in cards.still(made, ask, cards.Style(number=False))
    clear = raster.image(cards.still(made, ask, cards.Style(background="transparent")), 600)
    assert clear.getpixel((3, 3))[3] == 0
    alone = raster.image(cards.still(made, ask, cards.Style(picture_only=True)), 400)
    assert alone.size == (400, 400) and alone.getpixel((3, 3))[3] == 0 and alone.getpixel((200, 200))[3] == 255                     # a disc, not a square
    assert raster.image(cards.still(made, tell, cards.Style(picture_only=True)), 400).size == (400, 240)
    one, two = cards.export(made, tmp_path, ["tell"], ["gif", "svg"], cards.Style(width=200), rate=5)
    assert one.stat().st_size > 1000 and "<animate" in two.read_text(encoding="utf-8")


def test_a_card_takes_the_page_it_is_made_for():
    made = grid()
    card = made.cards["ask"]
    dark, light = (cards.still(made, card, cards.Style(page=page)) for page in (None, "#ffffff"))
    assert INK in dark and INK not in light and Page("light").turn(p.MIND) in light
    assert cards.still(grid(page="light"), card, cards.Style()) == light.replace("ring-", "demo-")


# --- the command line -------------------------------------------------------------------
def run(*words):
    return subprocess.run([sys.executable, str(TOOL), *map(str, words)], capture_output=True, text=True, timeout=120)


def test_the_page_can_be_chosen_when_rendering(tmp_path):
    from PIL import Image
    for page, seen in (("light", (255, 255, 255)), ("#0c1d36", (12, 29, 54))):
        done = run("render", GRID / "robot-grid", "-o", tmp_path / "out", "--formats", "png", "--page", page)
        assert done.returncode == 0, done.stdout + done.stderr
        assert Image.open(tmp_path / "out" / "robot-sim-to-real.png").convert("RGB").getpixel((4, 4)) == seen
    assert "neither light nor dark enough" in run("render", GRID / "robot-grid", "-o", tmp_path / "x", "--page", "#808080").stderr


# --- the ring round the number that is being told ------------------------------
LONG = dict(name="검색", term="Amazon Bedrock Knowledge Bases, Retrieve", shape="open", width=200, scene=bare)


def rung(**more):
    """The ring in pixels, and every line of words but the number and its name, as the film draws them."""
    made = build(dict(id="long", title="예시 화면", canvas=(960, 600), cards=[dict(id="find", at=(480, 250), **{**LONG, **more})]))
    film = Film(made)
    svg = film.frame(film.slots[0].end - .5)
    rings = [tuple(map(float, one)) for one in re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)" r="17"', svg)]
    assert len(rings) == 1, "the part that is told has a ring round its number"
    return made, svg, (*rings[0], 17)


@pytest.mark.parametrize("side", ["below", "above", "left", "right"])
@pytest.mark.parametrize("term", ["Amazon Bedrock Knowledge Bases, Retrieve", "질문과 의미가 비슷한 문서 조각을 찾는 검색", "Find"])
def test_the_ring_never_lies_on_the_words_below_it(side, term):
    """Drawn once with the term and once without: where the ring is, the pictures have to be the same."""
    made, svg, (x, y, r) = rung(words=side, term=term)
    without = re.sub(rf'<path aria-label="{re.escape(term)}"[^>]*/>', "", svg)
    assert without != svg
    box = [round(v) for v in (x - r - 1.2, y - r - 1.2, x + r + 1.2, y + r + 1.2)]
    one, two = (raster.image(picture, 960).convert("RGB").crop(box) for picture in (svg, without))
    touched = [i for i, (a, b) in enumerate(zip(one.getdata(), two.getdata()))
               if a != b and math.dist((i % one.width + .5, i // one.width + .5), (one.width / 2, one.height / 2)) < r + 1.2]
    assert not touched, f"{len(touched)} pixels of the term lie under the ring"
    assert "ring" not in told(checks.findings(made, motion=False))


def test_check_finds_a_ring_on_words(monkeypatch):
    from motiondiagram import card
    made = rung()[0]
    monkeypatch.setattr(card, "RING_ROOM", 0)           # the term as near to the name as it used to be
    assert "the ring round its number lies on its own words 'Amazon Bedrock Knowledge Bases, Retrieve'" in told(checks.findings(made, motion=False))


def test_check_finds_a_ring_on_the_words_of_another_part():
    x, y, _ = rung()[2]
    made = build(dict(id="two", title="예시 화면", canvas=(960, 600), cards=[
        dict(id="find", at=(480, 250), **LONG), dict(id="near", at=(240, 480), **{**LONG, "name": "이웃", "term": ""}, words=(x - 30, y - 12), number=False)]))
    assert "the ring round its number lies on the words of 'near'" in told(checks.findings(made, motion=False))
