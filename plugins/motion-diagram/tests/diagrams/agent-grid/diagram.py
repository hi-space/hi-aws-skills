"""An AI agent at work with a tool: the LLM only writes, a program acts, and the work goes round until nothing is unknown.

One small job runs through all six cards: "셋이 모일 날 잡아 줘". The LLM knows who, but not when. The day can only
come out of the calendars, so the LLM has to judge twice: first it asks for a tool, then, with the result, it answers.
The film goes back to the card "판단" for the second time. Its scene looks at c.round and shows what is different then.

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
    takeaway="프로그램이 도구를 대신 실행해 결과를 컨텍스트에 붙여 주기 때문에, 요청만 쓸 줄 아는 LLM도 짐작하지 않고 확인한 사실로 답한다.",
    parts="목표와 도구 정의(Goal, Tool Definitions), 판단(Reasoning), 도구 호출(Tool Call), 도구 실행(Tool Execution), "
          "결과 추가(Tool Result), 최종 답변(Final Answer). 앞의 셋은 LLM이 읽고 쓰는 글이고, 뒤의 셋은 에이전트 프로그램(Agent Runtime)이 한다.",
    steps="목표 + 도구 설명 -> 한 장의 컨텍스트 / 컨텍스트 -> 모르는 값 찾기 -> 고른 도구 / 고른 도구 -> 이름과 입력값 쓰기 -> 호출 요청 / "
          "호출 요청 -> 확인하고 실행 -> 실행 결과 / 실행 결과 -> 컨텍스트 끝에 추가 -> 전체를 다시 보냄 / 모르는 값 없음 -> 호출 없는 답 -> 반복 종료",
    moves="컨텍스트(목표, 도구 설명, 지난 호출과 결과), 고른 도구, 호출 요청(JSON), 실행 결과, 최종 답",
    why="같은 LLM이라도 도구가 없으면 달력을 볼 수 없어 요일을 짐작하고, 그날은 누군가의 일정과 겹친다. 도구로 달력을 확인하면 모두 비는 날을 잡는다.",
    limit="도구 결과가 틀리면 다음 판단도 틀린다. 돌 때마다 비용도 늘어서 반복 횟수에 상한을 둔다.",
    example="사내 비서 에이전트에게 '셋이 모일 날 잡아 줘'라고 맡긴다.",
    facts=[
        "모델은 도구를 직접 부르지 않는다. 요청을 받은 애플리케이션 코드가 도구를 실행하고 결과를 돌려준다: "
        "Amazon Bedrock User Guide, Use a tool to complete an Amazon Bedrock model response",
        "LLM은 질문과 도구 정보(이름, 설명, 입력 형식)를 프롬프트로 받아 가장 알맞은 도구를 고르고, 입력값을 채운 구조화된 호출을 내보낸다: "
        "AWS Prescriptive Guidance, Tool-based agents for calling functions",
        "호출과 결과를 대화 목록 끝에 붙이고 그 목록 전체를 다시 보낸다. 응답이 도구 호출(tool_use)이 아니면 그것이 답이다: "
        "Amazon Nova User Guide, Building AI agents, Agent state management",
        "추론과 행동을 번갈아 하면 외부에서 확인한 내용 덕분에 지어낸 답과 오류가 줄지만, 쓸모없는 조회 결과는 다음 추론을 어긋나게 한다: "
        "Yao et al., 2022, arXiv:2210.03629",
        "에이전트는 오래 돌수록 비용이 늘기 때문에 멈추는 조건을 둔다: AWS Well-Architected, Generative AI Lens, GENCOST05-BP01",
        "예시: 세 사람, 요일, 일정이 겹치는 모양, 달력과 초대 메일과 계산기라는 세 도구, 두 번의 판단.",
    ],
    form="두 줄의 카드. 서로 다른 때에 일어나는 두 묶음의 일이 각각 세 단계로 이어진다.",
    page="어두운 화면에 쓴다.",
)

fade, between = p.fade, p.between
GREY = "#94a3b8"
SHEET = "#171614"                                       # the context: one sheet that the LLM reads
PAPER = {p.GOLD: "#1d1710", p.VIOLET: "#171226", p.SKY: "#0d1b26", p.MINT: "#0d211a", p.ROSE: "#241313"}
GOAL = "셋이 모일 날 잡아 줘"
TOOLS = (("calendar", "빈 날 찾기"), ("mail", "초대 보내기"), ("calculator", "계산하기"))
WEEK = "월화수목금"
GUESS, FREE = 1, 3                                      # Tuesday is the guess, Thursday the day on which all three are free
BUSY = ((1, 2), (0, 4), (1, 4))                         # which days are taken, for each of the three people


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


def goal(c, x, y, w, h=26, says=1.0):
    """What the user wants. x, y: top left."""
    if c.words:
        inside = p.text(w / 2, h / 2 + 4.8, GOAL, 13.5, p.INK)
    else:
        inside = heads(w / 2 - 35, h / 2 + 7.5) + when(w / 2 + 14, h / 2, 0) + p.verdict(w / 2 + 48, h / 2, None, 7.6)
    return p.group(p.rect(0, 0, w, h, PAPER[p.GOLD], 5, stroke=p.GOLD, sw=1.6) + (p.group(inside, opacity=says) if says > 0 else ""), x, y)


def slot(x, y, w, h=20):
    """A blank that has to be filled in. x, y: centre."""
    return p.rect(x - w / 2, y - h / 2, w, h, "none", 3, stroke=p.SKY, sw=1.2, stroke_opacity=.85, stroke_dasharray="3 2.5")


def who_slot(x, y):
    """The blank for people; one outline stands for all three."""
    return slot(x, y, 19) + p.group(p.path("M-17 0V-7A17 15 0 0 1 17 -7V0Z", GREY, 3.2) + p.circle(0, -29, 9.5, stroke=GREY, sw=3.2), x, y + 7.2, .37)


def definition(c, x, y, w, k, says=1.0, h=26):
    """The description of a tool: its sign, what it does, and the blanks a request has to fill. x, y: top left."""
    kind, does = TOOLS[k]
    inside = p.tool(kind, 16, h / 2, 21, p.SKY)
    inside += p.text(31, h / 2 + 4.7, does, 13.5, p.INK, 600, "start") if c.words else p.words(32, h / 2, (44,), p.SKY, 1, w=3)
    if k == 0:
        inside += who_slot(w - 15, h / 2)
    elif k == 1:
        inside += slot(w - 21, h / 2, 33) + when(w - 21, h / 2, 0, size=.66) + who_slot(w - 51, h / 2)
    else:
        inside += slot(w - 15, h / 2, 19) + p.path(f"M{p.n(w - 20)} {p.n(h / 2)}h10m-5 -5v10", GREY, 1.6)
    out = p.rect(0, 0, w, h, PAPER[p.SKY], 5, stroke=p.SKY, sw=1.5)
    return p.group(out + (p.group(inside, opacity=says) if says > 0 else ""), x, y)


def braces(w, h, glow=0.0):
    """The shape of what the LLM writes for a program: { ... }"""
    half = h / 2
    side = p.path(f"M4 0q-4 0 -4 4V{p.n(half - 4)}q0 4 -4 4q4 0 4 4V{p.n(h - 4)}q0 4 4 4", p.VIOLET, 2.2 + glow)
    return p.rect(0, 0, w, h, p.mix(PAPER[p.VIOLET], p.VIOLET, .16 * glow), 4) + side + p.group(side, w, 0, (-1, 1))


def request(c, x, y, name=1.0, says=1.0, who=1.0, size=1.0, glow=0.0, opacity=None):
    """The call as the LLM writes it: which tool, and for whom. x, y: top left; 104 by 52."""
    kind, does = TOOLS[0]
    out = braces(104, 52, glow) + p.circle(18, 15, 9.5, stroke=GREY, sw=1.2, stroke_dasharray="3 2.5", stroke_opacity=round(1 - name, 3))
    if name > 0:
        out += p.group(p.tool(kind, 18, 15, 21, p.SKY), opacity=name)
    line = p.text(32, 19.8, does, 13.5, p.INK, 600, "start") if c.words else p.words(33, 15, (44,), p.VIOLET, 1, w=3)
    out += p.group(line, opacity=says) if says > 0 else p.path("M34 15h44", GREY, 1.6, stroke_dasharray="3 4", stroke_opacity=.6)
    return p.group(out + heads(52, 46, who), x, y, size, opacity=opacity)


def result(c, x, y, says=1.0, w=100, opacity=None):
    """What came back: the free day. x, y: top left."""
    out = p.rect(0, 0, w, 26, PAPER[p.MINT], 5, stroke=p.MINT, sw=1.6)
    if c.words:
        out += when(w / 2 - 20, 13) + (p.group(p.text(w / 2 + 25, 17.8, "목요일", 13.5, p.MINT, 700), opacity=says) if says > 0 else "")
    else:
        out += when(w / 2, 13)
    return p.group(out, x, y, opacity=opacity)


def answer(c, x, y, good, says=1.0, opacity=1.0):
    """What the LLM tells the user. x, y: top left; 140 by 32."""
    tint, day = (p.MINT, FREE) if good else (p.ROSE, GUESS)
    said = p.text(70, 20.8, "목요일이 비어요" if good else "화요일 어때요?", 14.5, p.INK, 700) if c.words else when(70, 16, 1, day, tint, 1.3)
    return p.bubble(x, y, 140, 32, tint, "left", p.group(said, opacity=says), PAPER[p.VIOLET], opacity)


def llm(c, x, y, size=44, glow=0.0):
    """The language model. It brightens while it reads or writes."""
    h, halo = size / 2, ""
    if glow > .01:
        halo = "".join(p.rect(x - h - g, y - h - g, size + 2 * g, size + 2 * g, "none", 9 + g, stroke=p.VIOLET, sw=3, stroke_opacity=round(a * glow, 3)) for g, a in ((2.5, .55), (6, .28), (10, .12)))
    out = halo + p.chip(x, y, size, p.VIOLET, 0 if c.words else glow)
    if c.words:
        out += p.rect(x - 15.5, y - 9, 31, 18, p.mix("#1b1730", p.VIOLET, .22 * glow), 3) + p.text(x, y + 4.7, "LLM", 13, p.INK, 700)
    return out


def calendars(x, y, cw, ch, shown=lambda row: 1.0, clash=0.0, people=True):
    """The real calendars, one row for each person; a filled block is taken. x, y: top left of the first day."""
    out = ""
    for row in range(3):
        top, size = y + row * ch, min(.62, ch / 44)
        line = p.person(x - 3 - 17 * size, top + ch - 2, size, coat=GREY) if people else ""
        for day in range(5):
            taken = day in BUSY[row]
            line += p.rect(x + day * cw + 1, top + 1, cw - 2, ch - 2, p.mix("#56616f", p.ROSE, clash if day == GUESS else 0) if taken else "#141b22", 2.5,
                           stroke=GREY, sw=1, stroke_opacity=.3)
        out += p.group(line, opacity=.3 + .7 * shown(row))
    return out


def seam(c):
    """Fades with the engine at both ends of the loop: for a change on what stays, so that it is back before the loop starts again."""
    return max(0, min(1, c.t / .35, (c.seconds - c.t) / .45))


# --- the six scenes ----------------------------------------------------------
@scene(seconds=5.2, still=3.8, backdrop=p.DESK, returns="fades")
def only_descriptions_go_in(c):
    """The goal and a description of every tool are written on one sheet. The tools themselves stay outside."""
    x0, w, rows = 136, 172, (28, 64, 97, 130)
    stage = p.rect(x0 - 8, 8, w + 16, 144, SHEET, 8, stroke=p.INK, sw=1.5, stroke_opacity=.75) + p.person(30, 118, 1, coat=p.GOLD)
    front, out = "", []

    def pulled(start, left, right):                     # a row is pulled out of the thing it describes
        u = fade(c.t, start, .5)
        return p.lerp(left, x0, u), p.lerp(right, x0 + w, u), fade(c.t, start + .38, .25)
    if c.t > .6:
        left, right, says = pulled(.6, 117, 120)
        out.append(goal(c, left, rows[0] - 13, right - left, says=says))
    for k, (kind, _) in enumerate(TOOLS):
        start, y = 1.25 + .55 * k, rows[k + 1]
        if c.t > start:
            left, right, says = pulled(start, 92, 108)
            out.append(definition(c, left, y - 13, right - left, k, says))
        front += p.tool(kind, 98, y, 31, p.SKY, between(c.t, start - .1, start + .5), 360 * p.span(c.t, start - .1, .8))
    said = p.text(58, 21, GOAL, 13.5, p.INK) if c.words else heads(27, 24) + when(72, 16, 0) + p.verdict(103, 16, None, 6.6)
    out.append(p.bubble(4, 10, 116, 32, p.GOLD, "left", said, PAPER[p.GOLD], fade(c.t, .15)))
    whole = fade(c.t, 3.1, .4)
    out.append(p.rect(x0 - 8, 8, w + 16, 144, "none", 8, stroke=p.INK, sw=1.5 + 1.6 * whole, stroke_opacity=round(whole, 3)))
    return stage, "".join(out), front


@scene(seconds=5, still=3.5, backdrop=p.MIND, returns="fades")
def is_anything_unknown(c):
    """Round 1: who is known, when is not, so the LLM asks for the tool that can tell. Round 2: the result is there, nothing
    is unknown, and it answers instead."""
    again, xt, wt, tops = c.round > 0, 156, 158, (14, 64, 114)
    stage, out = goal(c, 8, 12, 130), []
    if again:                                           # the context has grown by the result
        stage += result(c, 8, 130)
    chosen, left_out = fade(c.t, 2.35) * seam(c), fade(c.t, 2.2, .4) * seam(c)
    for k, top in enumerate(tops):
        seen = 1 - left_out if again else 1 - .65 * left_out * (k > 0)
        if seen > 0:
            stage += p.group(definition(c, xt, top, wt, k, h=32), opacity=seen)
    u = p.span(c.t, .3, .5)
    out.append(p.packet(30, p.lerp(41, 62, p.ease(u)), p.GOLD, 8, math.sin(math.pi * u)))
    if again:
        out.append(p.packet(30, p.lerp(127, 118, p.ease(u)), p.MINT, 8, math.sin(math.pi * u)))
    opened, knows = fade(c.t, .8), p.span(c.t, 1.0, .5)
    thought = p.rect(60, 52, 82, 72, PAPER[p.VIOLET], 8, stroke=p.VIOLET, sw=1.5) + p.path("M54 90h6", p.VIOLET, 2)
    thought += heads(87, 80, knows) + p.tick(126, 73, 15, p.MINT, p.span(c.t, 1.35, .3), 3) + p.path("M68 89H134", p.VIOLET, 1, stroke_opacity=.35)
    thought += when(87, 106.5, fade(c.t, 1.6) if again else 0)
    out.append(p.group(thought, opacity=opened))
    if again:
        shown = between(c.t, 2.6, c.seconds - .75, .3)  # the answer stands where the tools were, and leaves before they come back
        out.append(p.tick(126, 106.5, 15, p.MINT, p.span(c.t, 1.85, .3), 3))
        out.append(answer(c, 170, 52, True, 1, shown))
        if c.words:
            out.append(p.group(p.text(240, 113, "부를 도구 없음", 13.5, p.SUB), opacity=shown))
    else:
        pulse = p.span(c.t, 1.8, .5)
        out.append(p.verdict(126, 106.5, None, 9, fade(c.t, 1.7)) + (p.ring(126, 106.5, 9 + 7 * pulse, p.GOLD, 1 - pulse) if 0 < pulse < 1 else ""))
        out.append(p.rect(xt - 2.5, tops[0] - 2.5, wt + 5, 37, "none", 7, stroke=p.VIOLET, sw=2.8, stroke_opacity=round(chosen, 3)))
        out.append(p.draw_line([(136, 106.5), (148, 106.5), (148, 30), (153, 30)], fade(c.t, 2.65, .5), p.VIOLET, 2.8))
    return stage, "".join(out), llm(c, 30, 90, 36, between(c.t, .6, 2.9, .3) * seam(c))


@scene(seconds=5, still=3.7, backdrop=p.MIND, returns="fades")
def only_writes_the_request(c):
    """The LLM copies the name from the description and fills its blank. Nothing runs: behind the line the calendar still sleeps."""
    size, y, edge = 1.25, 66, 243
    stage = p.path(f"M{edge} 10V150", p.SKY, 1.4, stroke_dasharray="5 5", stroke_opacity=.6)
    stage += p.group(p.tool("calendar", 283, 78, 50, p.SKY), opacity=.42)
    stage += p.group(p.circle(0, 0, 9, "#26303a", stroke=GREY, sw=1.4) + p.path("M-2.6 -3.4v6.8M2.6 -3.4v6.8", p.INK, 2.4, round=False), 302, 97)
    stage += definition(c, 84, 14, 138, 0, h=30)        # what the LLM was given: the tool it chose, with its blank
    if c.words:
        stage += p.text(283, 26, "프로그램", 13.5, p.SKY) + p.text(283, 132, "아직 실행 전", 13.5, p.SUB)
    done, over = fade(c.t, 2.6), fade(c.t, 2.9, .5)
    x = 84 + (edge - 5 - 104 * size - 84) * over
    out = [p.group(p.path("M153 48v7m-4.5 -4l4.5 5l4.5 -5", GREY, 2), opacity=fade(c.t, .3) * (1 - over)),
           request(c, x, y, fade(c.t, .8), fade(c.t, 1.15), p.span(c.t, 1.6, .8), size, done)]
    for start, (tx, ty) in ((.5, (18, 15)), (.85, (50, 15)), (1.35, (38, 38)), (1.65, (52, 38)), (1.95, (66, 38))):
        u = p.span(c.t, start, .4)                      # one piece of writing after another
        if 0 < u < 1:
            out.append(p.packet(p.lerp(62, 84 + tx * size, p.ease(u)), p.lerp(98, y + ty * size, p.ease(u)), p.VIOLET, 7, min(1, 6 * u, 6 * (1 - u))))
    return stage, "".join(out), llm(c, 38, 98, 44, between(c.t, .35, 2.3, .3) * seam(c))


@scene(seconds=5.5, still=4.1, backdrop=p.DESK, returns="fades")
def checks_then_looks_it_up(c):
    """The program checks the request, then runs the calendar tool: day after day, until it finds one on which all three are free."""
    x0, y0, cw, ch = 146, 32, 33, 28
    middle = lambda day: x0 + (day + .5) * cw
    found = fade(c.t, 2.95)
    stage = calendars(x0, y0, cw, ch, lambda row: fade(c.t, 1.0 + .1 * row) * seam(c))
    stage += p.tool("calendar", 130, 18, 23, p.SKY, between(c.t, 1.0, 3.0) * seam(c), 720 * p.span(c.t, 1.0, 2.1))
    if c.words:
        stage += "".join(p.text(middle(d), 25, WEEK[d], 13.5, p.mix(p.SUB, p.MINT, found * seam(c)) if d == FREE else p.SUB) for d in range(5))
    arrived = fade(c.t, .1, .5)                         # the request comes down from the card above; its words never leave the stage
    out = [request(c, 6, p.lerp(20, 36, arrived), opacity=arrived), p.verdict(107, 37, True, 9.5, fade(c.t, .75, .25))]
    if c.words:
        out.append(p.group(p.text(58, 106, "요청 확인", 13.5, p.MINT), opacity=fade(c.t, .75, .25)))
    out.append(p.draw_line([(113, 62), (120, 62)], fade(c.t, .95, .2), p.VIOLET, 2))
    looks = [1.4 + .42 * d for d in range(4)]
    if c.t > looks[0]:
        at, tint = sum(fade(c.t, s, .2) for s in looks[1:]), p.mix(p.SKY, p.MINT, found)      # the day it looks at
        out.append(p.rect(x0 + at * cw - 1.5, y0 - 2, cw + 3, 3 * ch + 4, tint, 5, fill_opacity=.1, stroke=tint, sw=2.6))
    for d, s in enumerate(looks[:3]):
        out.append(p.group(p.cross(middle(d), 127, 8, p.ROSE, 2.4), opacity=fade(c.t, s + .2, .15)))
    for row in range(3):                                # free for all three
        out.append(p.rect(x0 + FREE * cw + 1, y0 + row * ch + 1, cw - 2, ch - 2, p.MINT, 2.5, fill_opacity=round(.75 * fade(c.t, 2.9 + .1 * row, .25), 3)))
    out.append(p.draw_line([(middle(FREE), 119), (middle(FREE), 141), (107, 141)], fade(c.t, 3.15, .5), p.MINT, 2.4))
    out.append(result(c, 6, 128, fade(c.t, 3.65, .2), opacity=fade(c.t, 3.5, .2)))
    return stage, "".join(out)


@scene(seconds=5, still=3.5, backdrop=p.DESK, returns="fades")
def everything_is_sent_again(c):
    """The result goes under the request it answers. The LLM remembers nothing, so the whole sheet goes to it again, and the day it lacked is on it."""
    x0, w, tops, xm = 12, 128, (14, 48, 82, 116), 262
    stage = p.rect(x0 - 6, 8, w + 12, 144, SHEET, 8, stroke=p.INK, sw=1.5, stroke_opacity=.75) + goal(c, x0, tops[0], w)
    stage += p.rect(x0, tops[1], w, 26, PAPER[p.SKY], 5, stroke=p.SKY, sw=1.5) + "".join(p.tool(kind, x0 + w / 2 + 34 * (k - 1), tops[1] + 13, 21, p.SKY) for k, (kind, _) in enumerate(TOOLS))
    stage += p.group(braces(w - 8, 26) + p.tool("calendar", 28, 13, 21, p.SKY) + heads(72, 20.5), x0 + 4, tops[2])
    stage += slot(x0 + w / 2, tops[3] + 13, w, 26)
    u, whole = fade(c.t, .2, .7), between(c.t, 1.25, 2.7, .3)
    out = [p.rect(xm - 46, 12, 92, 32, PAPER[p.VIOLET], 8, stroke=p.VIOLET, sw=1.5) + p.path(f"M{xm} 44v10", p.VIOLET, 2),
           when(xm - 15, 28, fade(c.t, 2.75)), p.verdict(xm + 28, 28, None, 9, 1 - fade(c.t, 2.75, .2)), p.verdict(xm + 28, 28, True, 9, fade(c.t, 2.85, .25)),
           result(c, p.lerp(326, x0, u), tops[3], fade(c.t, .9, .2) if u >= 1 else 0, w),       # it comes in where the request left off
           p.rect(x0 - 6, 8, w + 12, 144, "none", 8, stroke=p.VIOLET, sw=3.4, stroke_opacity=round(whole, 3))]
    go = p.span(c.t, 1.6, .9)
    if 0 < go < 1:                                      # a copy of the whole sheet, with the same four rows
        rows = "".join(p.rect(-9, -13 + 7.2 * k, 18, 4.6, tint, 1) for k, tint in enumerate((p.GOLD, p.SKY, p.VIOLET, p.MINT)))
        out.append(p.group(p.rect(-13, -18, 26, 36, SHEET, 3, stroke=p.INK, sw=1.5) + rows, p.lerp(166, xm - 40, p.ease(go)), 84, opacity=min(1, 7 * go, 7 * (1 - go))))
    return stage, "".join(out), llm(c, xm, 84, 48, between(c.t, 2.4, 3.6, .3) * seam(c))


@scene(seconds=5.4, still=4.0, backdrop=p.MIND, returns="fades")
def guess_or_looked_up(c):
    """The same LLM and the same goal twice: without a tool it can only guess a day, with it, it answers with the day it looked up."""
    stage = p.path("M160 12V150", p.SUB, 1.2, stroke_dasharray="3 5", stroke_opacity=.4)
    out, front, cw, ch, top = [], "", 14.4, 15, 94
    for x0, good, answers in ((0, False, 1.0), (160, True, 2.5)):       # first the guess, then the answer that was looked up
        tint, day, grid, xt = p.MINT if good else p.ROSE, FREE if good else GUESS, x0 + 82, x0 + 64
        put = fade(c.t, answers + .5, .4)               # the answer meets the real calendars
        if c.words:
            stage += p.text(x0 + 80, 22, "도구로 확인하면" if good else "도구가 없으면", 13.5, tint)
            out.append(p.group(p.text(grid + (day + .5) * cw, top - 6, WEEK[day], 13.5, tint, 700), opacity=put))
        stage += calendars(grid, top, cw, ch, clash=0 if good else put * seam(c), people=False)
        stage += p.rect(x0 + 11, 142, 32, 13, PAPER[p.GOLD], 3, stroke=p.GOLD, sw=1.5) + p.path(f"M{x0 + 18} 148.5h18", p.GOLD, 2.4)
        u = p.span(c.t, .3, .5)
        out.append(p.packet(x0 + 27, p.lerp(140, 128, p.ease(u)), p.GOLD, 7, math.sin(math.pi * u)))
        if good:
            stage += p.path(f"M{x0 + 47} 112h5", p.SKY, 2) + p.tool("calendar", xt, 112, 26, p.SKY)
            out.append(p.tool("calendar", xt, 112, 26, p.SKY, between(c.t, 1.6, 2.1), 360 * p.span(c.t, 1.6, .7)) + p.verdict(xt + 10, 101, True, 6, fade(c.t, 2.05, .2)))
        else:
            stage += p.circle(xt, 112, 12, stroke=GREY, sw=1.4, stroke_dasharray="4 4", stroke_opacity=.6)
        out.append(answer(c, x0 + 8, 32, good, fade(c.t, answers + .2, .25), fade(c.t, answers)))
        out.append(p.rect(grid + day * cw - 1, top - 2, cw + 2, 3 * ch + 4, tint, 3, fill_opacity=round((.6 if good else .1) * put, 3), stroke=tint, sw=2.4, stroke_opacity=round(put, 3)))
        out.append(p.verdict(x0 + 146, 33, good, 9.5, fade(c.t, answers + .95, .25)))
        front += llm(c, x0 + 27, 112, 32, between(c.t, .6, answers + .1, .25) * seam(c))
    return stage, "".join(out), front


DIAGRAM = dict(
    id="agent-tool-use",
    title="AI 에이전트는 모르는 것을 도구로 확인하며 일한다",
    subtitle="도구 사용(Tool Use)과 에이전트 루프(Agent Loop): LLM은 호출 요청을 쓰고, 프로그램이 실행해 결과를 돌려주는 일을 되풀이한다",
    zones=[
        dict(name="LLM이 읽고 쓰는 글 (Model)", color="violet", cards=[
            dict(id="brief", name="목표와 도구 설명", term="Goal & Tool Definitions", line="할 일과 도구 설명을 한 장에 적어 건넨다", scene=only_descriptions_go_in),
            dict(id="decide", name="판단", term="Reasoning", line="모르는 값을 찾고, 알려 줄 도구를 고른다", scene=is_anything_unknown),
            dict(id="call", name="도구 호출", term="Tool Call", line="실행은 못 하니, 요청서를 써서 내보낸다", scene=only_writes_the_request),
        ]),
        dict(name="프로그램이 하는 일 (Runtime)", color="sky", cards=[        # from right to left, so that the arrows form a ring
            dict(id="finish", name="최종 답변", term="Final Answer", line="더 부를 도구가 없으면 답을 전하고 멈춘다", scene=guess_or_looked_up),
            dict(id="observe", name="결과 추가", term="Tool Result", line="결과를 컨텍스트 끝에 붙여 다시 보낸다", scene=everything_is_sent_again),
            dict(id="run", name="도구 실행", term="Tool Execution", line="요청을 확인한 뒤 도구를 대신 실행한다", scene=checks_then_looks_it_up),
        ]),
    ],
    connectors=[
        dict(source="brief", target="decide", label="컨텍스트", color="gold"),
        dict(source="decide", target="call", label="고른 도구", color="violet"),
        dict(source="call", target="run", label="호출 요청(JSON)", color="violet"),
        dict(source="run", target="observe", label="실행 결과", color="mint"),
        dict(source="observe", target="decide", label="컨텍스트 + 결과", color="mint"),
        dict(source="decide", target="finish", label="최종 답", color="violet"),
    ],
    steps=[
        dict(light="brief", say="LLM은 이 설명만 보고 고르니까, 도구마다 하는 일과 필요한 값을 적어 둬요"),
        dict(light="decide", say="언제 모일지 모르면 답할 수 없어요. 그래서 빈 날을 알려 줄 달력 도구를 골라요"),
        dict(light="call", say="LLM은 글만 쓸 수 있어서, 실행하는 대신 도구 이름과 값을 적은 요청서를 내보내요"),
        dict(light="run", say="프로그램이 요청을 확인하고 달력을 조회해요. 셋 다 비는 날은 목요일뿐이에요"),
        dict(light="observe", say="LLM은 지난 대화를 기억하지 못해요. 그래서 결과를 붙인 컨텍스트 전체를 다시 보내요"),
        dict(light="decide", say="같은 판단을 한 번 더 해요. 이제 모르는 값이 없으니 도구 대신 답을 써요"),
        dict(light="finish", say="부를 도구가 없으면 반복이 끝나요. 도구 없이 짐작했다면 일정이 겹쳤을 거예요"),
        dict(light="all", seconds=6, badge="loop", say="모르는 값이 남으면 이 고리를 더 돌아요. 단, 결과가 틀리면 다음 판단도 틀려요"),
    ],
)
