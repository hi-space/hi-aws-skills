"""The generator, its checks and its files. Offline, without a browser."""
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace

import pytest

from motiondiagram import cards, checks, glyphs, parts as p, raster, scene, scenes, smil
from motiondiagram.film import CLEARS, GLOW_OUT, HOLD, Film
from motiondiagram.layout import arrange
from motiondiagram.spec import PLAN, SpecError, build, load

pytestmark = pytest.mark.draws
SKILL = Path(__file__).resolve().parents[1] / "skills" / "motion-diagram"
TOOL = SKILL / "scripts" / "motion_diagram.py"
GRID = Path(__file__).resolve().parent / "diagrams"          # cards in rows, with nothing left out
READY = ["documents_to_pieces", "pieces_to_vectors", "nearest_search", "answer_with_sources", "request_queue", "tool_call",
         "agent_loop", "scale_servers", "context_window"]


@scene(seconds=2, still=1.5, backdrop=p.DESK)
def dot(c):
    return p.circle(160 + 40 * c.swing(), 80, 20, p.SKY)


def diagram(cards=None, plan=True, **more):
    given = cards or [dict(id="ask", name="질문", line="질문 입력", scene=dot), dict(id="find", name="검색", line="가까운 조각을 찾는다", scene=dot),
                      dict(id="tell", name="답변", line="검색한 원문으로 답변 생성", scene=dot)]
    base = dict(id="demo", title="예시 도표", zones=[dict(name="구역", cards=given)],
                connectors=[dict(source=a["id"], target=b["id"], label="질문 벡터") for a, b in zip(given, given[1:])])
    return build({**base, **more}, dict.fromkeys(PLAN, "x") if plan else None)


def told(found, level="error"):
    return "\n".join(str(f) for f in found if f.level == level)


@pytest.fixture(scope="module")
def robot():
    return load(GRID / "robot-grid")


# --- what is shipped passes ----------------------------------------------------
EXAMPLES = sorted(f.parent.name for f in (SKILL / "examples").glob("*/diagram.py"))


@pytest.mark.parametrize("name", EXAMPLES)
def test_the_examples_have_no_findings(name):
    made = load(SKILL / "examples" / name)
    assert checks.findings(made) == []
    assert 30 <= Film(made).seconds <= 50 and all(made.plan.values())


def test_the_examples_differ_in_form_and_page():
    """An example is copied more than it is read, so no two of them may look the same."""
    made = [load(SKILL / "examples" / name) for name in EXAMPLES]
    pages = [one.page for one in made]
    assert {page.light for page in pages} == {True, False} and len({page.canvas for page in pages}) >= 4
    forms = {name: (one.canvas is None, bool(one.zones), bool(one.ground), *sorted({card.shape for card in one.cards.values()}), any(c.source is None for c in one.connectors),
                    any("data-aws-icon" in card.scene.at(card.scene.still, card.scene.look, "t") for card in one.cards.values()))
             for name, one in zip(EXAMPLES, made)}
    assert len(set(forms.values())) == len(EXAMPLES) >= 5, forms
    assert len({len(one.cards) for one in made}) >= 3 and sum(form[0] for form in forms.values()) == 1        # cards in rows are one form of several


@pytest.mark.parametrize("name", READY)
def test_ready_scenes_pass(name):
    found = checks.findings(diagram([dict(id="one", name="한 칸", line="한 줄", scene=getattr(scenes, name)())]))
    assert found == []


def test_every_ready_scene_is_documented():
    text = (SKILL / "references" / "scenes.md").read_text(encoding="utf-8")
    assert re.findall(r"^\| `(\w+)\(", text, re.M) == [*READY, "aws_service"]       # that one needs a name: tests/test_aws_icons.py


def test_the_documented_scene_works():
    text = (SKILL / "references" / "scenes.md").read_text(encoding="utf-8")
    space = {}
    exec(re.search(r"```python\n(.*?)```", text, re.S)[1], space)
    assert checks.findings(diagram([dict(id="one", name="캐시", line="한 줄", scene=space["cache_hit"])])) == []


# --- each fault is caught --------------------------------------------------------
def test_overlapping_labels():
    made = diagram()
    layout = arrange(made)
    assert checks._labels(made, layout) == []
    first, second = layout.labels
    layout.labels[second] = layout.labels[first]
    assert "lies on the label" in told(checks._labels(made, layout))


def test_words_wider_than_the_card():
    assert "the name is" in told(checks.findings(diagram([dict(id="one", name="칸보다 훨씬 더 길어서 들어갈 수 없는 이름", line="한 줄", scene=dot)])))
    assert "the line is" in told(checks.findings(diagram([dict(id="one", name="이름", line="칸보다 훨씬 더 길어서 두 줄로 나누어야만 겨우 들어갈 수 있는 설명 문장", scene=dot)])))
    assert "no glyph" in told(checks.findings(diagram(title="예시 \U0001F600")))


def test_a_connector_through_a_card():
    found = checks.findings(diagram(connectors=[dict(source="ask", target="tell", label="질문", leave="top")]), motion=False)
    assert "runs through the card 'ask'" in told(found)


def test_a_card_that_never_lights():
    found = checks.findings(diagram(steps=[dict(light="ask", say="질문이 와요"), dict(light="find", say="찾아요"), dict(light="all", say="끝나요")]), motion=False)
    assert "card tell: no step lights it" in told(found)
    lost = checks.findings(diagram(steps=[dict(light="ask", say="가"), dict(light=["find", "tell"], say="나"), dict(light="ask", say="다"), dict(light="all", say="라")]), motion=False)
    assert "step 3: goes back to 'ask', but no connector leads there" in told(lost, "warning") and told(lost) == ""


def test_a_connector_that_is_never_drawn():
    steps = [dict(light=["ask", "find", "tell"], say="모두", draw=["ask-to-find"]), dict(light="all", say="끝", draw=[])]
    assert "connector find-to-tell: no step draws it" in told(checks.findings(diagram(steps=steps), motion=False))


def test_a_step_that_is_too_short():
    steps = [dict(light="ask", say="가"), dict(light="find", say="나", seconds=.8), dict(light="tell", say="다"), dict(light="all", say="라")]
    assert "step 2: 0.8 s is too short" in told(checks.findings(diagram(steps=steps), motion=False))


def test_a_card_that_jumps():
    @scene(seconds=2, still=.5)
    def runs_away(c):
        return p.circle(20 + 100 * c.t, 80, 20, p.SKY)
    assert "the loop of runs_away jumps" in told(checks.findings(diagram([dict(id="one", name="이름", line="줄", scene=runs_away)])))


def test_a_film_that_jumps(monkeypatch):
    monkeypatch.setattr(Film, "shows", lambda self, key, t: (t * .97 % 2, 0, 0, 0))      # as if the scenes ran on over the seam
    assert "film: the last moment does not lead back" in told(checks.findings(diagram()))


@pytest.mark.parametrize("draw, message", [
    (lambda c: p.text(300, 80, "그림 밖으로 나가는 말"), "run out of the picture"),
    (lambda c: p.text(160, 80, "겹치는 말") + p.text(170, 84, "다른 말"), "lie on each other"),
    (lambda c: '<g id="mine"/>', "could clash with another card"),
    (lambda c: '<image href="https://example.com/a.png"/>', "must stand alone"),
    (lambda c: 1 / 0, "ZeroDivisionError"),
    (lambda c: "<g>", "does not return valid SVG"),
])
def test_faults_inside_a_scene(draw, message):
    draw.__name__ = "faulty"
    found = checks.findings(diagram([dict(id="one", name="이름", line="줄", scene=scene(seconds=2, still=1)(draw))]))
    assert message in told(found)


def test_a_scene_that_fails_in_the_middle_only():
    @scene(seconds=2, still=.5)
    def halfway(c):
        return p.circle(160, 80, 20 / (0 if .9 < c.t < 1.1 else 1), p.SKY)
    found = checks.findings(diagram([dict(id="one", name="이름", line="줄", scene=halfway)]))
    assert "the scene halfway fails at 0.92 s: ZeroDivisionError" in told(found)


def test_a_step_that_ends_before_its_scene_makes_its_point():
    slow = dot.but(seconds=6, still=5)
    cards_ = [dict(id="ask", name="질문", line="질문 입력", scene=dot), dict(id="tell", name="답변", line="검색한 원문으로 답변 생성", scene=slow)]
    steps = [dict(light="ask", say="가"), dict(light="tell", say="나", seconds=4), dict(light="all", say="다")]
    text = told(checks.findings(diagram(cards_, steps=steps), motion=False), "warning")
    assert "step 2: ends before the scene of 'tell' reaches its best moment" in text and "give it 6.5 s" in text and "step 1" not in text
    del steps[1]["seconds"]                                     # left out, the length is worked out so that every check passes
    steps[0]["say"] = "길이를 적지 않으면 자막을 읽을 시간과 장면이 끝날 시간을 함께 계산해요"
    made = diagram(cards_, steps=steps)
    assert checks.findings(made, motion=False) == []
    assert [slot.end - slot.start for slot in Film(made).slots][1] >= 6.5


def test_a_scene_that_stops_too_soon():
    """In the film a scene runs up to its best moment, so an early one leaves nothing to see."""
    def said(**changes):
        cards_ = [dict(id="ask", name="질문", line="질문 입력", scene=dot), dict(id="tell", name="답변", line="검색한 원문으로 답변 생성", scene=dot.but(**changes))]
        return told(checks.findings(diagram(cards_), motion=False), "warning")
    assert "step 2: the scene of 'tell' stops after 1 s" in said(seconds=6, still=1) and "still=" in said(seconds=6, still=1)
    assert said(seconds=6, still=3) == said(seconds=1, still=.5) == ""            # a short loop goes round again until the step is over


def test_a_number_drawn_in_a_scene_needs_a_source():
    @scene(seconds=2, still=1.5)
    def counts(c):
        return p.text(80, 60, "7") + p.text(200, 60, "응답 42초") if c.words else p.tick(80, 60)       # a digit alone is a mark, not a claim
    card = [dict(id="one", name="이름", line="줄", scene=counts)]
    text = told(checks.findings(diagram(card), motion=False), "warning")
    assert "card one: the number 42 has no source" in text and "number 7" not in text
    assert checks.findings(build(dict(id="demo", title="예시", zones=[dict(cards=card)]), {**dict.fromkeys(PLAN, "x"), "facts": "42초는 예시"}), motion=False) == []


def test_a_zone_name_in_the_way_is_to_be_shortened():
    two = [dict(name="위", cards=[dict(id="a", name="가", line="줄", scene=dot), dict(id="d", name="라", line="줄", scene=dot)]),
           dict(name="카드 한 장보다 훨씬 더 길게 적은 구역의 이름", cards=[dict(id="b", name="나", line="줄", scene=dot), dict(id="c", name="다", line="줄", scene=dot)])]
    def crossing(**end):
        return told(checks.findings(diagram(zones=two, connectors=[dict(source="a", target="b", label="값", **end)]), motion=False))
    assert "runs through the zone name" in crossing(enter=("top", .2)) and "shorten the name" in crossing(enter=("top", .2))
    assert crossing() == ""                     # left to itself, the line keeps clear of the name


def test_warnings():
    bare = diagram(connectors=[dict(source="ask", target="find")], plan=False, title="응답 3배", steps=[
        dict(light="ask", seconds=3, say="읽는 데 걸리는 시간보다 훨씬 짧은 동안만 보이는 아주 긴 설명 문장이에요"), dict(light=["find", "tell"], say="나"), dict(light="all", say="다")])
    found = checks.findings(bare, motion=False)
    text = told(found, "warning")
    assert "connector ask-to-find: has no label" in text
    assert "'limit' is missing" in text
    assert "the number 3 has no source" in text
    assert "hard to read" in text
    assert not checks.errors(found)


def test_mistakes_in_the_file_are_named():
    with pytest.raises(SpecError, match="unknown entry 'nmae'"):
        diagram([dict(id="one", nmae="이름", scene=dot)])
    with pytest.raises(SpecError, match="no card called 'x'; the cards are ask, find, tell"):
        diagram(connectors=[dict(source="ask", target="x")])


def test_a_pill_is_as_wide_as_its_words():
    wide = lambda words, shown=True: float(re.search(r'width="([\d.]+)"', p.pill(SimpleNamespace(words=shown), 0, 0, words, p.ROSE))[1])
    assert wide("보상") == wide("추가 학습 필요", False) == 54
    assert all(wide(words) >= glyphs.width(words, 17, 700) + 20 for words in ("보상", "페널티", "추가 학습 필요"))


# --- the film --------------------------------------------------------------------
def test_the_film_starts_and_ends_finished(robot):
    film = Film(robot)
    assert film.finished().replace(film._words(), "") == film.frame(0)          # any preview shows the whole diagram
    assert all(film.lit(key, 0) == 1 for key in robot.cards)
    for slot, step in zip(film.slots, robot.steps):
        for key, at in slot.lights.items():
            assert film.lit(key, at) == 0 and film.lit(key, slot.end - .5) == 1 and film.glow(key, slot.end - .6) > .9


def moving(film, t, later):
    """The pieces that are drawn differently at two moments."""
    drawn = lambda key, at: film._card(key, film.shows(key, at), film.lit(key, at), film.glow(key, at))
    return {key for key in film.diagram.cards if drawn(key, t) != drawn(key, later)}


def differs_outside(film, t, later):
    """Does anything change between two moments that is neither a piece nor its words?"""
    from PIL import Image, ImageChops
    width = 900
    one, two = (raster.image(film.frame(at), width).convert("RGB") for at in (t, later))
    apart, k = ImageChops.difference(one, two), width / float(film.layout.width)
    for box in (*film.layout.cards.values(), *film.layout.names.values()):
        left, top, right, bottom = (round(float(v) * k) for v in (box.x - 1, box.y - 1, box.right + 1, box.bottom + 1))
        apart.paste(Image.new("RGB", (right - left, bottom - top)), (left, top))
    return apart.getbbox() is not None


@pytest.mark.parametrize("folder", [*(SKILL / "examples" / name for name in EXAMPLES), GRID / "agent-grid", GRID / "robot-grid"], ids=lambda folder: folder.name)
def test_only_what_is_explained_moves(folder):
    film = Film(load(folder))
    for slot in film.slots[:-1]:
        told, at = set(slot.lights), max(slot.lights.values())
        assert moving(film, at + 1, at + 1.4) <= told and all(key in moving(film, start + .3, slot.stops[key]) for key, start in slot.lights.items())
        assert not differs_outside(film, at + 1, at + 1.4)
        assert moving(film, max(slot.stops.values()), slot.end - GLOW_OUT) == set(), told       # it has come to rest before the next step
    last = film.slots[-1]
    late = last.end - .7
    assert moving(film, last.start + 1, late) == set() and differs_outside(film, last.start + 1, late)        # only the pulses


@scene(seconds=4, still=3, backdrop=p.DESK)
def clock(c):
    """Only the card called find: a dot at 60 that moves by 40 every second."""
    return p.circle(60 + round(40 * c.t), 80, 10, p.SKY) if "find" in c.key else p.tick(160, 80)


def dots(svg):
    return {int(x) for x in re.findall(r'cx="(\d+)" cy="80"', svg)}


def test_a_scene_runs_to_its_best_moment_and_stops_there():
    for last in (6, 9):                                         # the length of the film does not change its pace
        cards_ = [dict(id=key, name=key, line="줄", scene=clock) for key in ("ask", "find", "tell")]
        film = Film(diagram(cards_, steps=[*(dict(light=key, say="가") for key in ("ask", "find", "tell")), dict(light="all", say="나", seconds=last)]))
        at, stop = film.slots[1].lights["find"], film.slots[1].stops["find"]
        assert stop == at + 3 and stop + HOLD <= film.slots[1].end
        assert [dots(film.body(at + t)) for t in (.5, 1, 2)] == [{80}, {100}, {140}]
        assert all(dots(film.body(t)) == {180} for t in (0, .1, stop, stop + 1, film.slots[2].start + 2, film.seconds - .1))
        assert all(dots(film.body(t)) == set() for t in (CLEARS, 1, at - .1))                   # before its step it is not there


def test_in_a_long_step_a_scene_goes_round_again():
    cards_ = [dict(id="find", name="검색", line="줄", scene=clock)]
    film = Film(diagram(cards_, steps=[dict(light="find", say="가", seconds=11), dict(light="all", say="나")]))
    at = film.slots[0].lights["find"]
    assert film.slots[0].stops["find"] == at + 7                # a third time would not be over before the next step
    assert [dots(film.body(at + t)) for t in (3.5, 4.5, 7, 9)] == [{200}, {80}, {180}, {180}]


@scene(seconds=4, still=2, backdrop=p.DESK)
def says_its_round(c):
    return p.circle(100 + 60 * c.round, 80, 14 + 8 * c.swing(), p.SKY)


def in_a_ring(*more, scene=says_its_round, **entries):
    """ask -> find -> tell, and back to find; `more` steps follow."""
    first, second = ([dict(id=key, name=name, line="줄", scene=scene) for key, name in row] for row in ((("ask", "질문"), ("find", "검색")), (("tell", "판단"),)))
    return diagram(zones=[dict(name="위", cards=first), dict(name="아래", cards=second)],
                   connectors=[dict(source=a, target=b, label="값") for a, b in (("ask", "find"), ("find", "tell"), ("tell", "find"))],
                   steps=[dict(light="ask", say="가"), dict(light="find", say="나"), dict(light="tell", say="다"), dict(light="find", say="라"), *more, dict(light="all", say="마")], **entries)


def test_a_step_can_go_back_to_a_card():
    made = in_a_ring()
    film = Film(made)
    first, back = film.slots[1].lights["find"], film.slots[3]
    again = back.lights["find"]
    assert made.steps[3].draw == ["tell-to-find"] and again == back.draws[0][2]                             # the line back is drawn, then the card starts
    assert [card.number for card in made.cards.values()] == [1, 2, 3]                                       # numbers belong to cards
    assert [step.badge for step in made.steps] == ["1", "2", "3", "2", "done"]                              # and the caption takes them
    assert all(film.lit("find", t) == 1 for t in (again - .1, again, again + .1))                           # it never goes dark
    assert film.glow("find", again - .1) == film.glow("tell", back.end - .6) == 0 and film.glow("find", back.end - .6) > .9
    assert back.stops["find"] == again + 2 and again + 2 + HOLD <= back.end                                 # its scene runs again, and is given its time
    assert 'cx="160"' in film.body(again + 1) and not any('cx="160"' in film.body(t) for t in (0, first + 1, again - 1))      # c.round is 1 then
    assert checks.findings(made) == []


def test_in_the_next_round_a_pulse_runs_along_the_line():
    made = in_a_ring(dict(light="tell", say="다시"))
    film = Film(made)
    slot = film.slots[4]
    assert made.steps[4].draw == ["find-to-tell"] and slot.draws == ()
    (key, begin, end), = slot.runs
    assert key == "find-to-tell" and slot.lights["tell"] == end
    assert all(film.line_progress(key, t) == (1, 1) for t in (begin, (begin + end) / 2, end))              # the line itself stays
    assert film._pulses(begin - .1) == film._pulses(end + .1) == "" != film._pulses((begin + end) / 2)
    assert checks.findings(made) == []


@scene(seconds=4, still=2, backdrop=p.DESK)
def counts_its_rounds(c):
    """Only the card called find: a dot at 60, 100, 140 in its first, second, third round."""
    return p.circle(60 + 40 * c.round, 80, 10, p.SKY) if "find" in c.key else p.tick(160, 80)


THREE_ROUNDS = (dict(light="tell", say="다시"), dict(light="find", say="또"))


def test_between_its_rounds_a_card_shows_the_one_just_seen():
    film = Film(in_a_ring(*THREE_ROUNDS, scene=counts_its_rounds))
    (first, _), (second, _), (third, stop) = film.tellings["find"]
    assert dots(film.body(first + .1)) == dots(film.body(second - .1)) == {60} and dots(film.body(second + .1)) == {60, 100}
    assert dots(film.body(third - .1)) == {100} and dots(film.body(third + .1)) == {100, 140}              # not the first round once more
    last = film.slots[-1].start
    assert stop < last and dots(film.body(stop)) == dots(film.body(last - .01)) == {140}
    assert dots(film.body(last + .2)) == {140, 60} and dots(film.body(film.seconds - .1)) == dots(film.body(0)) == {60}        # the last step shows the finished picture


def test_the_last_round_can_be_the_finished_picture():
    made = in_a_ring(*THREE_ROUNDS, scene=counts_its_rounds, still_round="last")
    film, find = Film(made), made.cards["find"]
    last = film.slots[-1].start
    assert dots(film.finished()) == {140} == dots(film.body(last - .01)) == dots(film.body(last + .2)) == dots(film.body(film.seconds - .1))
    assert dots(film.body(.1)) == {140} and dots(film.body(film.starts["find"] + .1)) == {60}                # it comes with its first round
    assert dots(cards.still(made, find, cards.Style())) == dots(cards.moving(made, find, cards.Style())) == {140}
    usual = in_a_ring(*THREE_ROUNDS, scene=counts_its_rounds)
    assert dots(cards.still(usual, usual.cards["find"], cards.Style())) == dots(Film(usual).finished()) == {60}
    with pytest.raises(SpecError, match='still_round must be "first" or "last"'):
        in_a_ring(still_round="second")


def test_lines_lead_through_the_cards_in_the_order_of_light():
    film = Film(in_a_ring(dict(light="tell", say="다시"), dict(light=["find", "tell"], say="또")))
    assert [key for key, *_ in film.slots[5].runs] == ["tell-to-find", "find-to-tell"]                       # the file names them the other way round
    assert film.slots[5].lights["find"] < film.slots[5].lights["tell"]


def test_every_round_of_a_scene_is_checked():
    @scene(seconds=2, still=1)
    def only_once(c):
        return p.circle([100][c.round], 80, 20, p.SKY)

    @scene(seconds=2, still=1)
    def jumps_later(c):
        return p.circle(60 + 100 * c.t * c.round, 80, 20, p.SKY)

    @scene(seconds=2, still=1)
    def claims_later(c):
        return p.text(160, 80, "응답 42초") if c.words and c.round else p.tick(160, 80)
    assert "card find: the scene only_once fails at 0.00 s of round 2: IndexError" in told(checks.findings(in_a_ring(scene=only_once), motion=False))
    jumps = told(checks.findings(in_a_ring(scene=jumps_later)))
    assert "card find: the loop of jumps_later jumps in round 2" in jumps and "card tell" not in jumps
    assert "card find: the number 42 has no source" in told(checks.findings(in_a_ring(scene=claims_later), motion=False), "warning")


def test_pulses_wait_for_the_last_step():
    film = Film(diagram(steps=[dict(light="ask", say="가"), dict(light="find", say="나"), dict(light="tell", say="다", seconds=7), dict(light="all", say="라")]))
    start, rounds = film.pulse_window()
    assert start >= film.slots[-1].start and rounds >= 2
    assert film._pulses(start - .1) == "" != film._pulses(start + .5)


@pytest.mark.parametrize("kind", ["once", "again", "last"])
def test_the_moving_film_is_the_film(robot, kind):
    made = robot if kind == "once" else in_a_ring(*THREE_ROUNDS, still_round="last" if kind == "last" else "first")
    film = Film(made)
    svg, count = film.moving(4), round(film.seconds * 4)
    assert checks._changed(re.sub(r"<animate\w*[^>]*/>", "", svg), film.finished(), 640) == 0      # at rest: the finished diagram
    for slot in film.slots:
        for near in (*(at + 1.2 for at in slot.lights.values()), slot.end - 1):
            t = round(near / film.seconds * count) * film.seconds / count               # a moment the svg was built from
            assert checks._changed(smil.frozen(svg, t), film.frame(t), 640) < 200, t


def test_a_short_quick_move_in_a_long_film_stays_smooth():
    """Most of the time a scene stands still. That must not turn its movement into steps."""
    def x(i):
        return 10 + 12 * max(0, min(i - 100, 20))               # 100 pictures at rest, 20 quick ones, at rest again; then a leap back
    svg = smil.moving([f'<circle cx="{x(i)}" cy="5" r="2"/>' for i in range(400)], 20, "<svg>")
    at = lambda t: float(re.search(r'cx="([\d.]+)"', smil.frozen(svg, t))[1])
    assert abs(at(5.025) - 16) < .3 and abs(at(5.525) - 136) < .3                         # half way between two pictures
    assert at(4) == 10 and at(10) == at(19.99) == 250 and len(svg) < 400


# --- single cards ------------------------------------------------------------------
def test_names_sort_in_story_order(robot):
    names = [cards.file_name(card, "gif") for card in cards.in_order(robot)]
    assert names == ["01-randomize.gif", "02-learn.gif", "03-policy.gif", "04-test.gif", "05-deploy.gif", "06-record.gif"] == sorted(names)
    assert [card.id for card in cards.in_order(robot, ["deploy", "learn"])] == ["learn", "deploy"]
    with pytest.raises(SpecError, match="no card called 'lern'; the cards are randomize, learn"):
        cards.in_order(robot, ["lern"])


def test_all_files_can_share_a_page(robot):
    whole = [cards.still(robot, card, cards.Style()) for card in robot.cards.values()]
    bare = [cards.still(robot, card, cards.Style(picture_only=True)) for card in robot.cards.values()]
    ids = [name for svg in [*whole, *bare, Film(robot).finished()] for name in re.findall(r'\bid="([^"]+)"', svg)]
    assert ids and len(ids) == len(set(ids))
    for svg in [*whole, *bare]:
        assert ET.fromstring(svg).get("viewBox")
        assert not re.search(r"<(script|style|image|text)\b|href|url\((?!#)|@font-face", svg)


def test_a_picture_alone_has_no_words(robot):
    for card in robot.cards.values():
        whole, bare = (cards.still(robot, card, cards.Style(picture_only=only)) for only in (False, True))
        assert f'aria-label="{card.name}"' in whole and "aria-label" not in bare
        assert f'aria-label="{card.number}"' in whole
        assert f'aria-label="{card.number}"' not in cards.still(robot, card, cards.Style(number=False))


def test_the_moving_svg_shows_the_card_and_loops(robot):
    card, style = robot.cards["record"], cards.Style(width=320)
    svg = cards.moving(robot, card, style)
    assert "<animate" in svg and "<script" not in svg and len(svg) < 200_000
    first = re.sub(r"<animate\w*[^>]*/>", "", svg)              # what a program without animation shows
    assert checks._changed(first, cards.still(robot, card, style), 320) == 0
    for t in (0, .7, 1.9):
        real = cards.head(robot, card, style) + cards.drawing(robot, card, style, card.scene.still + t) + "</svg>"
        assert checks._changed(smil.frozen(svg, t), real, 320) < 40
    assert checks._changed(smil.frozen(svg, 0), smil.frozen(svg, card.scene.seconds - .0002), 320) == 0


def test_a_gif_moves_loops_and_has_clear_corners(robot, tmp_path):
    from PIL import Image
    made, = cards.export(robot, tmp_path, ["record"], ["gif"], cards.Style(width=160), rate=10)
    with Image.open(made) as gif:
        assert made.name == "06-record.gif" and gif.n_frames == 30 and gif.info["loop"] == 0
        for k in (0, 17):
            gif.seek(k)
            picture = gif.convert("RGBA")
            assert picture.getpixel((0, 0))[3] == 0 and picture.getpixel((80, 60))[3] == 255


def test_a_right_answer_can_be_read_on_a_light_page():
    made = diagram([dict(id="one", name="답", line="줄", scene=scenes.answer_with_sources())])
    svg = cards.still(made, made.cards["one"], cards.Style(picture_only=True, background="transparent"))
    assert "#1d1a16" not in svg                                 # ink for a light page, on a bubble that stays dark


def test_what_was_found_keeps_its_colour():
    from motiondiagram.scene import Look
    found, cited = (make().at(4.6, Look(), "k") for make in (scenes.nearest_search, scenes.answer_with_sources))
    assert p.MINT in found and cited.count(p.MINT) > 6
    assert p.VIOLET not in scenes.TOPICS                        # violet is the model


def test_soft_timing_and_verdicts():
    assert [p.fade(t, 1, .5) for t in (0, 1, 1.25, 1.5, 9)] == [0, 0, .5, 1, 1]
    assert [round(p.between(t, 1, 2), 3) for t in (0, 1, 1.1, 1.2, 1.9, 2, 2.1, 2.2, 9)] == [0, 0, .5, 1, 1, 1, .5, 0, 0]
    right, wrong, open_ = (p.verdict(50, 50, good) for good in (True, False, None))
    assert p.MINT in right and p.ROSE in wrong and p.GOLD in open_ and len({right, wrong, open_}) == 3
    assert p.verdict(50, 50, True, opacity=0) == ""


# --- the command line ----------------------------------------------------------------
def run(*words):
    return subprocess.run([sys.executable, str(TOOL), *map(str, words)], capture_output=True, text=True, timeout=120)


def test_an_unknown_card_is_refused(tmp_path):
    done = run("cards", GRID / "robot-grid", "-o", tmp_path / "x", "--only", "lern")
    assert done.returncode == 2 and "no card called 'lern'; the cards are" in done.stderr and "Traceback" not in done.stderr
    assert not (tmp_path / "x").exists()


def test_parts_are_told_with_their_place():
    done = run("parts")
    assert done.returncode == 0, done.stderr
    for name in ("chip(x, y, size=54", "bubble(x, y, w, h", "robot(x, y, look", "nearest_search(found=3", "fade(t, start, length=0.3)", "between(t, start, end"):
        assert name in done.stdout
    assert "active" in run("parts", "tool").stdout.split("  ", 1)[1] and "spin" in run("parts", "tool").stdout.split("  ", 1)[1]    # said in words, not only as arguments
    lines = [line for line in done.stdout.splitlines() if re.match(r"p\.\w+\((\w+, )*x, y", line)]
    assert len(lines) > 20 and all("[" in line for line in lines)              # each says which point of the drawing x, y is
    assert "cylinder(" in run("parts", "chip", "cylinder").stdout and "robot(" not in run("parts", "chip", "cylinder").stdout


def test_a_sheet_looks_at_every_step(tmp_path):
    from PIL import Image
    done = run("sheet", GRID / "robot-grid", "-o", tmp_path / "s.png", "--width", 120)
    assert done.returncode == 0 and "15 moments" in done.stdout, done.stdout + done.stderr
    done = run("sheet", GRID / "robot-grid", "-o", tmp_path / "t.png", "--width", 120, "--count", 6)
    assert "6 moments" in done.stdout
    assert Image.open(tmp_path / "s.png").height > Image.open(tmp_path / "t.png").height


def test_a_sheet_of_a_card_shows_every_round(tmp_path):
    from PIL import Image, ImageChops
    once, twice = (run("sheet", GRID / "agent-grid", "--card", card, "-o", tmp_path / f"{card}.png", "--width", 120) for card in ("call", "decide"))
    assert "12 moments" in once.stdout and "24 moments" in twice.stdout, twice.stdout + twice.stderr
    page = Image.open(tmp_path / "decide.png")
    first, second = page.crop((0, 0, page.width, page.height // 2)), page.crop((0, page.height // 2, page.width, page.height // 2 * 2))
    assert ImageChops.difference(first, second).getbbox()


def test_a_film_keeps_the_colours_of_its_pictures(tmp_path):
    """Without these tags every player guesses. The macOS player then shows all colours lighter and blue as violet."""
    from PIL import Image
    drawn = [(31, 95, 214), (226, 115, 26), (128, 128, 128), (247, 243, 234)]
    picture = Image.new("RGB", (160, 40))
    for i, colour in enumerate(drawn):
        picture.paste(colour, (i * 40, 0, i * 40 + 40, 40))
    for i in range(3):
        picture.save(tmp_path / f"frame-{i:05d}.png")
    raster.to_mp4(tmp_path, 10, tmp_path / "film.mp4")
    look = [raster.ffmpeg(), "-nostdin", "-i", str(tmp_path / "film.mp4"), "-frames:v", "1", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"]
    seen = subprocess.run(look, capture_output=True)
    assert "yuv420p(tv, bt709/bt709/iec61966-2-1" in seen.stderr.decode(errors="replace")
    back = Image.frombytes("RGB", picture.size, seen.stdout)
    for i, colour in enumerate(drawn):
        assert max(abs(a - b) for a, b in zip(back.getpixel((i * 40 + 20, 20)), colour)) <= 3


def test_render_says_which_svg_moves(tmp_path):
    (tmp_path / "small").mkdir()
    shutil.copy(SKILL / "examples" / "tool-exchange" / "diagram.py", tmp_path / "small" / "diagram.py")
    lines = run("render", tmp_path / "small", "-o", tmp_path / "out", "--formats", "svg,moving-svg").stdout.splitlines()
    still, moving = [next(line for line in lines if f"tool-exchange{end}" in line) for end in (".svg", "-moving.svg")]
    assert "does not move" in still and "moves" in moving
    assert "does not move" in run("render", tmp_path / "small", "-o", tmp_path / "one", "--formats", "svg").stdout


def test_render_writes_every_format(tmp_path):
    (tmp_path / "small").mkdir()
    (tmp_path / "small" / "diagram.py").write_text(
        "from motiondiagram import scene, parts as p\n"
        "@scene(seconds=1)\n"
        "def dot(c):\n"
        "    return p.circle(160 + 40 * c.swing(), 80, 20, p.SKY)\n"
        "DIAGRAM = dict(title='작은 예시', zones=[dict(name='구역', cards=[\n"
        "    dict(id='split', name='문서 분할', line='조각으로 자른다', scene=dot),\n"
        "    dict(id='find', name='벡터 검색', line='가까운 조각을 찾는다', scene=dot)])],\n"
        "    connectors=[dict(source='split', target='find', label='문서 조각')])\n", encoding="utf-8")
    done = run("render", tmp_path / "small", "-o", tmp_path / "out", "--fps", 4, "--width", 320, "--gif-width", 320, "--gif-fps", 4)
    assert done.returncode == 0, done.stdout + done.stderr
    assert {f.name for f in (tmp_path / "out").iterdir()} == {"small.mp4", "small.gif", "small.png", "small.svg", "small-moving.svg"}
    assert all(f.stat().st_size > 2000 for f in (tmp_path / "out").iterdir())
