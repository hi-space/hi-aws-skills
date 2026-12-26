"""An AI agent at work, drawn as what it is: a ring that goes round until nothing is unknown.

Four stations stand on the ring. In its middle lies the one thing that grows with every round, the context. What goes in and
what comes out stand outside. Everything is placed by hand on a canvas: `p.around` gives the places on the ring, `p.arc` the
lines between them. The ring closes with the line that leads back, in the step that goes round again.

One small job runs through it: "세 명 회의 날짜 정해 줘". The LLM knows who, but not when. The day can only come out of the
calendars, so the LLM has to judge twice: first it asks for a tool, then, with the result, it answers. Two pieces are told
twice, the judgement and the context. Their scenes look at c.round and show what is different then.

Colours say where a thing comes from, in every scene:
  gold  the user and the goal          violet  the LLM and what it writes
  sky   the program and its tools      mint    a result that was looked up, and what is right
  rose  a guess that is wrong          grey    people and their calendars

Two things return, always in the same shape:
  three heads         who: the three people
  a strip of five     when: the days of one week, the chosen one lit
"""
import math

from motiondiagram import parts as p
from motiondiagram import scene

PLAN = dict(
    takeaway="LLM은 도구 호출을 텍스트로 출력하고 프로그램이 도구를 실행해 결과를 컨텍스트에 추가하기 때문에, LLM이 추측하지 않고 조회한 값으로 답변한다.",
    parts="컨텍스트(Context: 목표, 도구 정의, 지난 호출과 결과), 판단(Reasoning), 도구 호출(Tool Call), 도구 실행(Tool Execution), "
          "결과 추가(Tool Result), 최종 답변(Final Answer). 판단과 호출은 LLM이, 실행과 결과 추가는 에이전트 프로그램(Agent Runtime)이 한다.",
    steps="목표 + 도구 설명 -> 컨텍스트 / 컨텍스트 -> 모르는 값 확인 -> 도구 선택 / 선택한 도구 -> 도구 이름과 입력값 출력 -> 호출 요청 / "
          "호출 요청 -> 확인과 실행 -> 실행 결과 / 호출 + 실행 결과 -> 컨텍스트 끝에 추가 / 컨텍스트 전체 -> 다시 판단 / 모르는 값 없음 -> 답변 -> 반복 종료",
    moves="컨텍스트, 선택한 도구, 호출 요청(JSON), 실행 결과, 최종 답변",
    why="같은 LLM이라도 도구가 없으면 일정을 조회할 수 없어 요일을 추측하고, 그 요일은 세 명의 일정과 겹친다. 도구로 일정을 조회하면 세 명 모두 일정이 없는 날을 출력한다.",
    limit="도구 결과가 틀리면 다음 판단도 틀린다. 반복할 때마다 비용이 늘기 때문에 반복 횟수에 상한을 둔다.",
    example="사내 비서 에이전트에 '세 명 회의 날짜 정해 줘'라고 입력한다.",
    facts=[
        "모델은 도구를 직접 부르지 않는다. 요청을 받은 애플리케이션 코드가 도구를 실행하고 결과를 돌려준다: "
        "Amazon Bedrock User Guide, Use a tool to complete an Amazon Bedrock model response",
        "LLM은 질문과 도구 정보(이름, 설명, 입력 형식)를 프롬프트로 받아 가장 알맞은 도구를 고르고, 입력값을 채운 구조화된 호출을 내보낸다: "
        "AWS Prescriptive Guidance, Tool-based agents for calling functions",
        "결과에는 어느 호출의 답인지 알려 주는 식별자(toolUseId)를 함께 보낸다: Amazon Bedrock User Guide, Call a tool with the Converse API",
        "호출과 결과를 대화 목록 끝에 붙이고 그 목록 전체를 다시 보낸다. 응답이 도구 호출(tool_use)이 아니면 그것이 답이다: "
        "Amazon Nova User Guide, Building AI agents, Agent state management",
        "추론과 행동을 번갈아 하면 외부에서 확인한 내용 덕분에 지어낸 답과 오류가 줄지만, 쓸모없는 조회 결과는 다음 추론을 어긋나게 한다: "
        "Yao et al., 2022, arXiv:2210.03629",
        "에이전트는 오래 돌수록 비용이 늘기 때문에 멈추는 조건을 둔다: AWS Well-Architected, Generative AI Lens, GENCOST05-BP01",
        "예시: 세 명, 요일, 세 명의 일정, 달력과 메일과 계산기라는 도구 3개, 두 번의 판단.",
    ],
    form="원형. 같은 네 단계를 반복하고, 반복할 때마다 컨텍스트에 내용이 추가된다. 그래서 네 단계는 원 둘레에, 컨텍스트는 가운데에 둔다.",
    page="사내 문서와 흰 발표 자료에 넣는다. 밝은 배경.",
)

fade, between = p.fade, p.between
GREY = "#94a3b8"
SHEET = "#171614"                                       # the context: one sheet that the LLM reads
PAPER = {p.GOLD: "#1d1710", p.VIOLET: "#171226", p.SKY: "#0d1b26", p.MINT: "#0d211a", p.ROSE: "#241313"}
GOAL = "세 명 회의 날짜 정해 줘"
WEEK = "월화수목금"
GUESS, FREE = 1, 3                                      # Tuesday is the guess, Thursday the day on which all three are free
BUSY = ((1, 2), (0, 4), (1, 4))                         # which days are taken, for each of the three people
DISC = (200, 200)


# --- things that return in several scenes ------------------------------------
def heads(x, y, known=1.0, size=.4):
    """Who: the three people. x, y: middle of the lower edge. Unknown people are outlines only."""
    out = ""
    for k in range(3):
        seen = p.ease(known * 3 - k)
        empty = p.path("M-17 0V-7A17 15 0 0 1 17 -7V0Z", GREY, 2.4, stroke_dasharray="5 4") + p.circle(0, -29, 9.5, stroke=GREY, sw=2.4, stroke_dasharray="5 4")
        body = (p.group(empty, opacity=1 - seen) if seen < 1 else "") + (p.group(p.person(0, 0, 1, coat=GREY), opacity=seen) if seen > 0 else "")
        out += p.group(body, x + (k - 1) * 36 * size, y, size)
    return out


def when(x, y, known=1.0, day=FREE, tint=p.MINT, size=1.0):
    """When: the five days of a week, the chosen one lit. x, y: centre."""
    out = "".join(p.rect(8.8 * k - 21.1, -6.5, 7, 13, "none", 1.5, stroke=GREY, sw=1.2, stroke_opacity=.8) for k in range(5))
    if known > 0:
        out += p.rect(8.8 * day - 21.6, -7, 8, 14, tint, 1.5, fill_opacity=round(p.clamp(known), 3))
    return p.group(out, x, y, size)


def braces(w, h, glow=0.0):
    """The shape of what the LLM writes for a program: { ... }"""
    half = h / 2
    side = p.path(f"M4 0q-4 0 -4 4V{p.n(half - 4)}q0 4 -4 4q4 0 4 4V{p.n(h - 4)}q0 4 4 4", p.VIOLET, 2.2 + glow)
    return p.rect(0, 0, w, h, p.mix(PAPER[p.VIOLET], p.VIOLET, .16 * glow), 4) + side + p.group(side, w, 0, (-1, 1))


def request(c, x, y, name=1.0, says=1.0, who=1.0, size=1.0, glow=0.0, opacity=None):
    """The call as the LLM writes it: which tool, and for whom. x, y: top left; 104 by 52."""
    out = braces(104, 52, glow) + p.circle(18, 15, 9.5, stroke=GREY, sw=1.2, stroke_dasharray="3 2.5", stroke_opacity=round(1 - name, 3))
    if name > 0:
        out += p.group(p.tool("calendar", 18, 15, 21, p.SKY), opacity=name)
    line = p.text(32, 19.8, "일정 조회", 13.5, p.INK, 600, "start") if c.words else p.words(33, 15, (44,), p.VIOLET, 1, w=3)
    out += p.group(line, opacity=says) if says > 0 else p.path("M34 15h44", GREY, 1.6, stroke_dasharray="3 4", stroke_opacity=.6)
    return p.group(out + heads(52, 46, who), x, y, size, opacity=opacity)


def result(c, x, y, says=1.0, size=1.0, opacity=None):
    """What came back: the free day. x, y: top left; 100 by 26."""
    out = p.rect(0, 0, 100, 26, PAPER[p.MINT], 5, stroke=p.MINT, sw=1.6)
    if c.words:
        out += when(30, 13) + (p.group(p.text(75, 17.8, "목요일", 13.5, p.MINT, 700), opacity=says) if says > 0 else "")
    else:
        out += when(50, 13)
    return p.group(out, x, y, size, opacity=opacity)


def llm(c, x, y, size=44, glow=0.0):
    """The language model. It brightens while it reads or writes."""
    h, halo = size / 2, ""
    if glow > .01:
        halo = "".join(p.rect(x - h - g, y - h - g, size + 2 * g, size + 2 * g, "none", 9 + g, stroke=p.VIOLET, sw=3, stroke_opacity=round(a * glow, 3)) for g, a in ((2.5, .55), (6, .28), (10, .12)))
    out = halo + p.chip(x, y, size, p.VIOLET, 0 if c.words else glow)
    if c.words:
        out += p.rect(x - 17.5, y - 10, 35, 20, p.mix("#1b1730", p.VIOLET, .22 * glow), 3) + p.text(x, y + 5.2, "LLM", 14.5, p.INK, 700)
    return out


def seam(c):
    """Fades with the engine at both ends of the loop: for a change on what stays, so that it is back before the loop starts again."""
    return max(0, min(1, c.t / .35, (c.seconds - c.t) / .45))


# --- on the ring -------------------------------------------------------------
@scene(seconds=5, still=3.6, backdrop=p.MIND, returns="fades", size=DISC)
def is_anything_unknown(c):
    """Round 1: who is known, when is not, so the LLM picks the tool that can tell. Round 2: the day is on the sheet, nothing is
    unknown, and it answers instead."""
    again, out = c.round > 0, []
    u = p.span(c.t, .3, .5)
    out.append(p.packet(58, p.lerp(34, 60, p.ease(u)), p.MINT if again else p.GOLD, 11, math.sin(math.pi * u)))
    knows = p.span(c.t, 1.0, .5)
    thought = p.rect(100, 58, 82, 78, PAPER[p.VIOLET], 8, stroke=p.VIOLET, sw=1.6) + p.path("M92 100h8", p.VIOLET, 2)
    thought += heads(127, 88, knows, .42) + p.tick(166, 80, 16, p.MINT, p.span(c.t, 1.35, .3), 3.2) + p.path("M108 97H174", p.VIOLET, 1, stroke_opacity=.35)
    thought += when(128, 116, fade(c.t, 1.6) if again else 0)
    out.append(p.group(thought, opacity=fade(c.t, .8)))
    chosen = fade(c.t, 2.5)
    if again:
        out.append(p.tick(166, 116, 16, p.MINT, p.span(c.t, 1.85, .3), 3.2))
        out.append(p.draw_line([(118, 137), (118, 150)], fade(c.t, 2.3, .3), p.MINT, 2.8))
        out.append(p.bubble(86, 151, 64, 27, p.MINT, "left", when(32, 13.5, 1), PAPER[p.VIOLET], chosen))
    else:
        pulse = p.span(c.t, 1.8, .5)
        out.append(p.verdict(166, 116, None, 9.5, fade(c.t, 1.7)) + (p.ring(166, 116, 9.5 + 8 * pulse, p.GOLD, 1 - pulse) if 0 < pulse < 1 else ""))
        out.append(p.draw_line([(166, 127), (166, 160), (154, 160)], fade(c.t, 2.2, .4), p.VIOLET, 2.8))
        out.append(p.group(p.tool("calendar", 136, 160, 34, p.SKY, chosen) + p.circle(136, 160, 18.5, stroke=p.VIOLET, sw=2.8), opacity=chosen))
    return "", "".join(out), llm(c, 58, 100, 54, between(c.t, .6, 2.9, .3) * seam(c))


@scene(seconds=5, still=3.6, backdrop=p.MIND, returns="fades", size=DISC)
def only_writes_the_request(c):
    """The LLM fills in the name of the tool and its blank, one piece after another. Nothing has run: it is only writing."""
    size, x, y = 1.36, 29, 78
    done, out = fade(c.t, 2.6), []
    out.append(request(c, x, y, fade(c.t, .8), fade(c.t, 1.15), p.span(c.t, 1.6, .8), size, done))
    for start, (tx, ty) in ((.5, (18, 15)), (.85, (50, 15)), (1.35, (38, 38)), (1.65, (52, 38)), (1.95, (66, 38))):
        u = p.span(c.t, start, .4)
        if 0 < u < 1:
            out.append(p.packet(p.lerp(100, x + tx * size, p.ease(u)), p.lerp(66, y + ty * size, p.ease(u)), p.VIOLET, 8, min(1, 6 * u, 6 * (1 - u))))
    waits = p.circle(0, 0, 9, "#26303a", stroke=GREY, sw=1.4) + p.path("M-2.6 -3.4v6.8M2.6 -3.4v6.8", p.INK, 2.4, round=False)
    if c.words:
        waits = p.group(waits, -28, 0) + p.text(-13, 5.4, "실행 전", 15, p.SUB, 600, "start")
    out.append(p.group(waits, 100, 170, opacity=done))
    return "", "".join(out), llm(c, 100, 42, 42, between(c.t, .35, 2.3, .3) * seam(c))


@scene(seconds=5.4, still=4.1, backdrop=p.DESK, returns="fades", size=DISC)
def checks_then_looks_it_up(c):
    """The program checks the request, then goes through the calendars day after day, until one day is free for all three."""
    x0, y0, cw, ch = 56, 62, 24, 25
    middle, found, stage = lambda day: x0 + (day + .5) * cw, fade(c.t, 2.95), ""
    for row in range(3):
        top, line = y0 + row * ch, p.person(x0 - 15, y0 + row * ch + ch - 2, .56, coat=GREY)
        for day in range(5):
            line += p.rect(x0 + day * cw + 1, top + 1, cw - 2, ch - 2, "#56616f" if day in BUSY[row] else "#141b22", 2.5, stroke=GREY, sw=1, stroke_opacity=.3)
        stage += p.group(line, opacity=.35 + .65 * fade(c.t, 1.0 + .1 * row) * seam(c))
    if c.words:
        stage += "".join(p.text(middle(d), y0 - 7, WEEK[d], 14.5, p.mix(p.SUB, p.MINT, found * seam(c)) if d == FREE else p.SUB) for d in range(5))
    checked = p.group(p.tool("calendar", -10, 0, 25, p.SKY) + p.verdict(14, 0, True, 8.5, fade(c.t, .6, .25)), 100, 30, opacity=fade(c.t, .15))
    out, looks = [checked], [1.4 + .42 * d for d in range(4)]
    if c.t > looks[0]:
        at, tint = sum(fade(c.t, s, .2) for s in looks[1:]), p.mix(p.SKY, p.MINT, found)      # the day it looks at
        out.append(p.rect(x0 + at * cw - 1.5, y0 - 2, cw + 3, 3 * ch + 4, tint, 5, fill_opacity=.1, stroke=tint, sw=2.8))
    for d, s in enumerate(looks[:3]):
        out.append(p.group(p.cross(middle(d), 146, 8, p.ROSE, 2.6), opacity=fade(c.t, s + .2, .15)))
    for row in range(3):                                # free for all three
        out.append(p.rect(x0 + FREE * cw + 1, y0 + row * ch + 1, cw - 2, ch - 2, p.MINT, 2.5, fill_opacity=round(.75 * fade(c.t, 2.9 + .1 * row, .25), 3)))
    out.append(result(c, 48, 157, fade(c.t, 3.6, .2), 1.04, opacity=fade(c.t, 3.4, .25)))
    return stage, "".join(out)


@scene(seconds=4.6, still=3.2, backdrop=p.DESK, returns="fades", size=DISC)
def tied_to_its_call(c):
    """The result comes in and is tied to the call it answers. The pair leaves together, for the end of the context."""
    u, tied = fade(c.t, .3, .7), fade(c.t, 1.4, .4)
    link = p.draw_line([(47, 74), (36, 74), (36, 130), (47, 130)], tied, p.MINT, 3)
    both = p.rect(25, 38, 150, 118, "none", 12, stroke=p.INK, sw=2.4, stroke_dasharray="5 5", stroke_opacity=round(.9 * fade(c.t, 2.2, .4), 3))
    out = [link, result(c, p.lerp(140, 49, u), 116, fade(c.t, .95, .2), 1.13, opacity=fade(c.t, .3, .3)), both, p.verdict(36, 102, True, 8.5, fade(c.t, 1.8, .25))]
    return request(c, 49, 47, size=1.13), "".join(out)


# --- in the middle and outside -------------------------------------------------
@scene(seconds=5, still=3.4, backdrop=None, returns="fades", size=(284, 206))
def grows_every_round(c):
    """Everything the LLM can know. Round 1: the goal and what the tools can do. Round 2: the call and its result come below it."""
    again, w = c.round > 0, 256
    row = lambda k: 14 + 37 * k

    def goal(says):
        inside = p.text(w / 2, 20.5, GOAL, 15, p.INK) if c.words else heads(94, 26) + when(146, 16, 0) + p.verdict(184, 16, None, 7.6)
        return p.rect(0, 0, w, 31, PAPER[p.GOLD], 5, stroke=p.GOLD, sw=1.6) + p.group(inside, opacity=says)

    def tools(says):
        inside = "".join(p.tool(kind, 24 + 29 * i, 15.5, 23, p.SKY) for i, kind in enumerate(("calendar", "mail", "calculator")))
        inside += p.text(112, 21, "도구 설명 3개", 15, p.INK, 600, "start") if c.words else p.words(116, 15.5, (110,), p.SKY, 1, w=3)
        return p.rect(0, 0, w, 31, PAPER[p.SKY], 5, stroke=p.SKY, sw=1.6) + p.group(inside, opacity=says)

    def call(says):
        inside = p.tool("calendar", 24, 15.5, 22, p.SKY) + heads(208, 25, 1, .42)
        inside += p.text(42, 21, "일정 조회", 15, p.INK, 600, "start") if c.words else p.words(44, 15.5, (90,), p.VIOLET, 1, w=3)
        return p.group(braces(w - 8, 31), 4, 0) + p.group(inside, opacity=says)

    def answer(says):
        inside = when(92 if c.words else 128, 15.5, size=1.15) + (p.text(170, 21, "목요일", 15.5, p.MINT, 700) if c.words else "")
        return p.rect(0, 0, w, 31, PAPER[p.MINT], 5, stroke=p.MINT, sw=1.8) + p.group(inside, opacity=says)
    stage, out = p.rect(1.2, 1.2, 281.6, 203.6, SHEET, 10, stroke=p.INK, sw=2), []
    if again:
        stage += p.group(goal(1), 14, row(0)) + p.group(tools(1), 14, row(1))
    new = ((call, .3, 2), (answer, 1.2, 3)) if again else ((goal, .5, 0), (tools, 1.5, 1))
    for draw, start, k in new:                          # each row comes in from the side it was made on
        if c.t > start:
            u = fade(c.t, start, .5)
            out.append(p.group(draw(fade(c.t, start + .35, .25)), p.lerp(-40 if again else 14, 14, u), p.lerp(row(k), row(k), u), opacity=u))
    free = p.rect(14, row(4), w, 29, "none", 5, stroke=p.SUB, sw=1.4, stroke_dasharray="4 4", stroke_opacity=.6)
    if c.words:
        free += p.text(142, row(4) + 19.5, "다음 호출과 결과", 14.5, p.SUB, 500)
    if again:
        out.append(p.group(free, opacity=fade(c.t, 2.2, .4)))
    return stage, "".join(out)


@scene(seconds=4, still=2.4, backdrop=None, returns="fades", size=(256, 84))
def what_the_user_wants(c):
    said = p.text(92, 25, GOAL, 16, p.INK) if c.words else heads(54, 31, size=.5) + when(112, 20, 0, size=1.2) + p.verdict(154, 20, None, 8.5)
    typed = p.group(said, opacity=fade(c.t, .6, .3))
    return p.person(28, 80, 1.3, coat=p.GOLD), p.bubble(64, 16, 184, 40, p.GOLD, "left", typed, PAPER[p.GOLD], fade(c.t, .2))


@scene(seconds=5, still=3.6, backdrop=None, returns="fades", size=(270, 128))
def guess_or_looked_up(c):
    """The same LLM and the same goal: without a tool it guesses a day that is taken, with the result it names the free one."""
    out = []
    for y, good, start in ((8, False, .3), (76, True, 1.8)):
        tint, day = (p.MINT, FREE) if good else (p.ROSE, GUESS)
        said = p.text(84, 26.2, "목요일이 가능합니다" if good else "화요일이 가능합니다", 16, p.INK, 700) if c.words else when(84, 20, 1, day, tint, 1.5)
        out.append(p.bubble(92, y, 168, 40, tint, "left", p.group(said, opacity=fade(c.t, start + .3, .3)), PAPER[p.VIOLET], fade(c.t, start)))
        out.append(p.verdict(258, y + 2, good, 11, fade(c.t, start + .8, .25)))
        if c.words:
            out.append(p.group(p.text(79, y + 26, "도구 사용" if good else "도구 미사용", 14.5, tint, 600, "end"), opacity=fade(c.t, start)))
    return "", "".join(out)


# --- where everything stands ---------------------------------------------------
X, Y, RX, RY = 640, 492, 350, 236
TOP, RIGHT, LOW, LEFT = p.around(X, Y, RX, RY, 4)


DIAGRAM = dict(
    id="agent-tool-use",
    title="AI 에이전트의 도구 사용 과정",
    subtitle="에이전트 루프(Agent Loop): 판단, 도구 호출, 도구 실행, 결과 추가를 반복하는 구조",
    page="light",
    canvas=(1280, 950),
    cards=[
        dict(id="goal", name="목표", term="Goal", color="gold", number=False, shape="open", at=(186, 236), width=256, words="above", scene=what_the_user_wants),
        dict(id="context", name="컨텍스트(Context)", color="white", number=False, shape="open", at=(X, Y + 14), width=284, words="above",
             still_round="last", scene=grows_every_round),
        dict(id="decide", name="판단", term="Reasoning", color="violet", shape="round", at=TOP, width=176, words="above", scene=is_anything_unknown),
        dict(id="call", name="도구 호출", term="Tool Call", color="violet", shape="round", at=RIGHT, width=176, words="right", scene=only_writes_the_request),
        dict(id="run", name="도구 실행", term="Tool Execution", color="sky", shape="round", at=LOW, width=176, words="below", scene=checks_then_looks_it_up),
        dict(id="observe", name="결과 추가", term="Tool Result", color="sky", shape="round", at=LEFT, width=176, words="left", scene=tied_to_its_call),
        dict(id="finish", name="최종 답변", term="Final Answer", color="mint", number=False, shape="open", at=(1096, 236), width=270, words="above", scene=guess_or_looked_up),
    ],
    connectors=[
        dict(source="goal", target="decide", label="목표와 도구 설명", color="gold"),
        dict(source="decide", target="call", label="선택한 도구", color="violet", points=p.arc(X, Y, RX, RY, -90, 0)),
        dict(source="call", target="run", label="호출 요청(JSON)", color="violet", points=p.arc(X, Y, RX, RY, 0, 90)),
        dict(source="run", target="observe", label="실행 결과", color="mint", points=p.arc(X, Y, RX, RY, 90, 180)),
        dict(source="observe", target="context", label="호출과 결과", color="mint"),
        dict(source="observe", target="decide", label="컨텍스트 전체", color="mint", points=p.arc(X, Y, RX, RY, 180, 270)),
        dict(source="decide", target="finish", label="호출할 도구 없음", color="violet"),
    ],
    steps=[
        dict(light=["goal", "context"], say="LLM은 입력받은 텍스트만으로 판단합니다. 그래서 목표와 도구 설명을 함께 입력합니다"),
        dict(light="decide", say="LLM은 세 명이 모두 가능한 날짜를 모르므로, 일정을 조회하는 달력 도구를 선택합니다"),
        dict(light="call", say="LLM은 텍스트만 출력합니다. 그래서 호출할 도구 이름과 입력값을 JSON으로 출력합니다"),
        dict(light="run", say="프로그램이 요청을 확인하고 도구를 실행합니다. 세 명 모두 일정이 없는 날은 목요일입니다"),
        dict(light=["observe", "context"], say="LLM은 이전 대화를 저장하지 않습니다. 그래서 프로그램이 호출과 결과를 컨텍스트에 추가합니다"),
        dict(light="decide", say="LLM이 결과가 추가된 컨텍스트로 다시 판단합니다. 모르는 값이 없으므로 답변을 출력합니다"),
        dict(light="finish", say="호출할 도구가 없으면 반복을 종료합니다. 도구를 사용하지 않으면 날짜를 추측해 틀릴 수 있습니다"),
        dict(light="all", seconds=6, badge="loop", say="모르는 값이 있으면 반복합니다. 반복할수록 비용이 늘고, 도구 결과가 틀리면 답변도 틀립니다"),
    ],
)
