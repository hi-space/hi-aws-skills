"""Who says what to whom, in order: how an LLM that can only write gets a tool to run.

Four take part, each on a line of its own, and time runs from the top to the bottom. Each of them comes with its first
message, because the ground is a list: a card id beside a function says with which card this piece of the ground comes. Every
message is an open piece that rides on its line from one to the other. Two of the lines pass the LLM without touching it, and
that is the point of the picture: the LLM asks, the program acts.

The frame holds what is done again as long as a value is missing. One small job runs through it: "세 명 회의 날짜 정해 줘".
The LLM knows who, but not when. The day can only come out of the calendars.

Colours say where a thing comes from:
  gold  the user and the goal          violet  the LLM and what it writes
  sky   the program                    mint    the tool and what was looked up
"""
from motiondiagram import parts as p
from motiondiagram import scene

PLAN = dict(
    takeaway="LLM은 호출할 도구와 입력값을 텍스트로 출력하고 프로그램이 도구를 실행하기 때문에, 답변에 조회한 값이 들어가고 프로그램이 위험한 요청을 차단할 수 있다.",
    parts="사용자(User), 프로그램(Agent Runtime), LLM(Model), 달력 도구(Tool)",
    steps="목표 -> 프로그램 / 목표 + 도구 설명 -> LLM / 도구 호출 -> 프로그램 / 확인한 호출 -> 도구 / 실행 결과 -> 프로그램 / 목표 + 호출 + 결과 -> LLM / 답변 -> 프로그램 -> 사용자",
    moves="목표, 도구 설명, 도구 호출(JSON), 일정 조회, 실행 결과, 전체 대화, 답변",
    why="LLM은 프로그램과만 데이터를 주고받기 때문에, 도구를 실행할지는 프로그램이 확인하고 결정한다.",
    limit="도구 결과가 틀리면 답변도 틀린다. 반복할 때마다 전체 대화를 다시 보내기 때문에 비용이 늘어난다.",
    example="사내 비서 에이전트에 '세 명 회의 날짜 정해 줘'라고 입력한다.",
    facts=[
        "모델은 도구를 직접 부르지 않는다. 요청을 받은 애플리케이션 코드가 도구를 실행하고 결과를 돌려준다: "
        "Amazon Bedrock User Guide, Use a tool to complete an Amazon Bedrock model response",
        "LLM은 질문과 도구 정보(이름, 설명, 입력 형식)를 프롬프트로 받아 가장 알맞은 도구를 고르고, 입력값을 채운 구조화된 호출을 내보낸다: "
        "AWS Prescriptive Guidance, Tool-based agents for calling functions",
        "호출과 결과를 대화 목록 끝에 붙이고 그 목록 전체를 다시 보낸다. 응답이 도구 호출(tool_use)이 아니면 그것이 답이다: "
        "Amazon Nova User Guide, Building AI agents, Agent state management",
        "예시: 세 명, 요일, 세 명의 일정, 도구 3개, 한 번의 호출.",
    ],
    form="시퀀스 다이어그램. 어느 참여자가 무엇을 하는지 보여 주기 위해 참여자마다 세로선을 두고, 메시지를 시간 순서대로 위에서 아래로 배치한다.",
    page="배경이 남색인 회사 발표 자료에 넣는다. 발표 자료와 같은 남색 배경.",
)

fade, between = p.fade, p.between
GREY, SHEET = "#94a3b8", "#171614"
PAPER = {p.GOLD: "#1d1710", p.VIOLET: "#171226", p.SKY: "#0d1b26", p.MINT: "#0d211a"}
GOAL, WEEK, FREE = "세 명 회의 날짜 정해 줘", "월화수목금", 3
BUSY = ((1, 2), (0, 4), (1, 4))                         # which days are taken, for each of the three people

USER, PROGRAM, LLM, TOOL = 140, 462, 800, 1122          # where the four stand
TOP, FOOT = 226, 836                                    # where their lines begin and end
ROWS = dict(ask=258, send=350, request=446, run=536, result=618, again=702, answer=792)
BETWEEN = (PROGRAM + LLM) / 2


# --- things that return ------------------------------------------------------
def heads(x, y, size=.4):
    """Who: the three people. x, y: middle of the lower edge."""
    return p.group("".join(p.person((k - 1) * 36, 0, 1, coat=GREY) for k in range(3)), x, y, size)


def when(x, y, size=1.0):
    """When: the five days of a week, the free one lit. x, y: centre."""
    out = "".join(p.rect(8.8 * k - 21.1, -6.5, 7, 13, "none", 1.5, stroke=GREY, sw=1.2, stroke_opacity=.8) for k in range(5))
    return p.group(out + p.rect(8.8 * FREE - 21.6, -7, 8, 14, p.MINT, 1.5), x, y, size)


def row(c, y, w, tint, sign, words, opacity=1.0, h=29, shift=0.0):
    """One line of a sheet: a sign and a few words."""
    says = p.text(46, h / 2 + 5, words, 14.5, p.INK, 600, "start") if c.words else p.path(f"M46 {h / 2}h{w - 74}", tint, 3)
    return p.group(p.rect(0, 0, w - 20, h, PAPER[tint], 5, stroke=tint, sw=1.6) + sign + says, 10 + shift, y, opacity=opacity)


SIGNS = {p.GOLD: p.person(23, 24, .56, coat=p.GOLD), p.SKY: "".join(p.tool(kind, 15 + 12 * i, 14.5, 17, p.SKY) for i, kind in enumerate(("calendar", "mail"))),
         p.VIOLET: p.tool("calendar", 23, 14.5, 21, p.SKY), p.MINT: when(24, 14.5, .72)}


def comes(c, drawing, way, start=.1):
    """A message that moves the last bit along its line; way: 1 to the right, -1 to the left."""
    u = fade(c.t, start, .6)
    return p.group(drawing, 30 + 28 * way * (u - 1), opacity=u)


# --- the messages, each in a room 30 wider on both sides ------------------------
@scene(seconds=4, still=2.2, backdrop=None, returns="fades", size=(260, 42))
def the_goal(c):
    says = p.text(100, 26.5, GOAL, 17, p.INK) if c.words else heads(100, 31, .56)
    return "", comes(c, p.rect(1, 1, 198, 40, PAPER[p.GOLD], 7, stroke=p.GOLD, sw=1.8) + says, 1)


@scene(seconds=5, still=3.2, backdrop=None, returns="fades", size=(270, 82))
def goal_and_tools(c):
    """The program adds what the tools can do; the LLM sees nothing but this sheet."""
    sheet = p.rect(1, 1, 208, 80, SHEET, 8, stroke=p.INK, sw=2) + row(c, 10, 210, p.GOLD, SIGNS[p.GOLD], GOAL)
    return "", comes(c, sheet + row(c, 44, 210, p.SKY, SIGNS[p.SKY], "도구 설명", fade(c.t, 1.1, .5), shift=-26 * (1 - fade(c.t, 1.1, .5))), 1)


@scene(seconds=5, still=3.4, backdrop=None, returns="fades", size=(190, 66))
def writes_a_request(c):
    """The name of a tool and its input, written one after the other. Nothing has run yet."""
    side = p.path("M5 1q-4 0 -4 4V27q0 6 -4 6q4 0 4 6V61q0 4 4 4", p.VIOLET, 2.6)
    out = p.rect(3, 1, 124, 64, PAPER[p.VIOLET], 4) + p.group(side, 2) + p.group(side, 128, 0, (-1, 1))
    named, given = fade(c.t, .8), fade(c.t, 1.7)
    out += p.group(p.tool("calendar", 25, 20, 24, p.SKY), opacity=named)
    out += p.group(p.text(43, 25.5, "일정 조회", 15.5, p.INK, 600, "start") if c.words else p.path("M44 20h58", p.VIOLET, 3), opacity=named)
    return "", comes(c, out + p.group(heads(65, 57, .5), opacity=given), -1)


@scene(seconds=4, still=2, backdrop=None, returns="fades", size=(130, 28))
def is_it_allowed(c):
    says = p.group(p.text(34, 19.5, "요청 확인", 16, p.INK, 600, "start"), opacity=fade(c.t, .2)) if c.words else ""
    return p.rect(5, 4, 20, 20, "none", 4, stroke=p.SKY, sw=2), says + p.tick(16, 13, 19, p.MINT, p.span(c.t, .7, .5), 3.4)


@scene(seconds=5.4, still=4, backdrop=None, returns="fades", size=(150, 104))
def asks_the_calendar(c):
    """Day after day, until one is free for all three."""
    x0, y0, cw, ch, found = 40, 24, 20, 25, fade(c.t, 2.4)
    stage = p.rect(1, 1, 148, 102, PAPER[p.MINT], 8, stroke=p.MINT, sw=1.8)
    for r in range(3):
        stage += p.person(x0 - 17, y0 + r * ch + ch - 2, .52, coat=GREY)
        for day in range(5):
            stage += p.rect(x0 + day * cw + 1, y0 + r * ch + 1, cw - 2, ch - 2, "#56616f" if day in BUSY[r] else "#141b22", 2.5, stroke=GREY, sw=1, stroke_opacity=.35)
    if c.words:
        stage += "".join(p.text(x0 + (d + .5) * cw, y0 - 6, WEEK[d], 13.5, p.SUB) for d in range(5))
    at = sum(fade(c.t, .9 + .5 * d, .2) for d in range(FREE))
    tint = p.mix(p.SKY, p.MINT, found)
    out = p.rect(x0 + at * cw - 1.5, y0 - 2, cw + 3, 3 * ch + 3, tint, 4, fill_opacity=.16, stroke=tint, sw=2.8)
    for r in range(3):
        out += p.rect(x0 + FREE * cw + 1, y0 + r * ch + 1, cw - 2, ch - 2, p.MINT, 2.5, fill_opacity=round(.8 * fade(c.t, 2.5 + .15 * r, .25), 3))
    return stage, p.group(out, opacity=fade(c.t, .4))


@scene(seconds=4, still=2.4, backdrop=None, returns="fades", size=(196, 38))
def the_free_day(c):
    says = p.group(p.text(98, 25, "목요일", 17, p.MINT, 700), opacity=fade(c.t, .9)) if c.words else ""
    return "", comes(c, p.rect(1, 1, 134, 36, PAPER[p.MINT], 7, stroke=p.MINT, sw=1.8) + when(40 if c.words else 68, 19, 1.3) + says, -1)


@scene(seconds=5, still=3.4, backdrop=None, returns="fades", size=(270, 84))
def everything_again(c):
    """The LLM forgets, so what was said before goes along each time. The new line is the last one."""
    thin = lambda y, tint, sign: p.rect(10, y, 190, 15, PAPER[tint], 4, stroke=tint, sw=1.4) + p.group(sign, 0, 0) + p.path(f"M46 {y + 7.5}h{(118, 84)[tint == p.VIOLET]}", tint, 2.6, stroke_opacity=.65)
    sheet = p.rect(1, 1, 208, 82, SHEET, 8, stroke=p.INK, sw=2)
    sheet += thin(8, p.GOLD, p.person(28, 21.5, .32, coat=p.GOLD)) + thin(27, p.VIOLET, p.tool("calendar", 28, 34.5, 12, p.SKY))
    new = fade(c.t, 1.1, .5)
    return "", comes(c, sheet + row(c, 47, 210, p.MINT, when(30, 14.5, .9), "     목요일", new, shift=26 * (1 - new)), 1)


@scene(seconds=5, still=3, backdrop=None, returns="fades", size=(270, 50))
def names_the_day(c):
    says = p.group(p.text(94, 30, "목요일이 가능합니다", 17.5, p.INK, 700), opacity=fade(c.t, .8)) if c.words else when(94, 24, 1.5)
    return "", comes(c, p.rect(1, 5, 188, 40, PAPER[p.VIOLET], 7, stroke=p.VIOLET, sw=1.8) + says + p.verdict(188, 12, True, 11, fade(c.t, 1.6)), -1)


# --- the four and their lines ---------------------------------------------------
def done_again(g):
    """The frame round everything that is repeated."""
    return (p.rect(158, 402, 1082, 352, p.mix("#050606", p.ROSE, .06), 12, stroke=p.ROSE, sw=1.4, stroke_dasharray="6 4", stroke_opacity=.75)
            + p.loop_arrow(191, 428, 9.5, -20, 285, p.ROSE, 2.8) + p.text(214, 434, "모르는 값이 있으면 반복", 17, p.ROSE, 700, "start"))


def participant(x, tint, name, term, sign):
    """One of the four: its sign, its names, and its line from the top to the bottom."""
    return lambda g: (p.path(f"M{x} {TOP}V{FOOT}", tint, 2, stroke_dasharray="2 7", stroke_opacity=.75) + sign
                      + p.text(x, 193, name, 22, g.ink, 700) + p.text(x, 211, term, 14, p.mix(tint, p.INK, .35), 500))


def busy(x, tint, start, end):
    """A bar on the line of a participant, for the time in which it works."""
    return lambda g: p.rect(x - 7, start, 14, end - start, tint, 4)


PROGRAM_WORKS = (("ask", 248, 300), ("send", 300, 392), ("request", 392, 482), ("run", 482, 572), ("result", 572, 654), ("again", 654, 744), ("answer", 744, 802))


GROUND = [                                              # each piece comes with the message that needs it
    ("again", done_again),                              # the frame only when something goes back
    ("ask", participant(USER, p.GOLD, "사용자", "User", p.person(USER, 162, 1.35, coat=p.GOLD))),
    ("ask", participant(PROGRAM, p.SKY, "프로그램", "Agent Runtime", p.server(PROGRAM - 41, 116, 82, 44, p.SKY, .5))),
    ("send", participant(LLM, p.VIOLET, "LLM", "Model", p.chip(LLM, 139, 46, p.VIOLET, .3))),
    ("run", participant(TOOL, p.MINT, "달력 도구", "Tool", p.tool("calendar", TOOL, 138, 52, p.MINT))),
    *((key, busy(PROGRAM, p.SKY, start - 8 * (start > 248), end)) for key, start, end in PROGRAM_WORKS),
    ("send", busy(LLM, p.VIOLET, 340, 456)), ("result", busy(TOOL, p.MINT, 594, 628)), ("again", busy(LLM, p.VIOLET, 692, 802)),
]


def way(start, end, y):
    """From one line to another, edge to edge of their bars. It hops over the LLM if that stands between them."""
    s = 1 if end > start else -1
    hop = p.arc(LLM, y, 14, 14, 180, 360)[::s] if min(start, end) < LLM < max(start, end) else []
    return [(start + 9 * s, y), *hop, (end - 10 * s, y)]


def message(key, name, term, line, color, drawing, x, words):
    return dict(id=key, name=name, term=term, line=line, color=color, shape="open", at=(x, ROWS[key]), width=drawing.size[0], words=words, scene=drawing)


LEFT, RIGHT = 180, 830                                  # where the words of the messages stand: where no line passes

DIAGRAM = dict(
    id="tool-exchange",
    title="LLM 도구 호출의 요청과 실행 순서",
    subtitle="도구 사용(Tool Use) 시퀀스 다이어그램: 위에서 아래로 시간 순서",
    page="#0f1f3d",
    canvas=(1280, 924),
    ground=GROUND,
    cards=[
        message("ask", "목표", "Goal", "", "gold", the_goal, 301, (494, 236)),
        message("send", "목표와 도구 설명", "Prompt", "LLM에 입력되는 전체 텍스트", "sky", goal_and_tools, BETWEEN, (RIGHT, 318)),
        message("request", "도구 호출", "Tool Call", "호출할 도구와 입력값을 출력", "violet", writes_a_request, BETWEEN, (RIGHT, 412)),
        dict(id="check", name="요청 확인", number=False, color="sky", shape="open", at=(544, 498), width=130, words="none", scene=is_it_allowed),
        message("run", "도구 실행", "Tool Execution", "프로그램이 도구를 실행", "sky", asks_the_calendar, 1134, (LEFT, 500)),
        message("result", "실행 결과", "Tool Result", "", "mint", the_free_day, BETWEEN, (LEFT, 596)),
        message("again", "전체 대화 재전송", "Updated Prompt", "LLM은 이전 대화를 저장하지 않음", "sky", everything_again, BETWEEN, (RIGHT, 666)),
        message("answer", "최종 답변", "Final Answer", "", "violet", names_the_day, 301, (RIGHT, 770)),
    ],
    connectors=[
        dict(target="ask", color="gold", points=way(USER, PROGRAM, ROWS["ask"])),
        dict(target="send", color="sky", points=way(PROGRAM, LLM, ROWS["send"])),
        dict(target="request", color="violet", points=way(LLM, PROGRAM, ROWS["request"])),
        dict(target="run", color="sky", points=way(PROGRAM, 1068, ROWS["run"]), label="일정 조회", label_at=(680, 522)),
        dict(target="result", color="mint", points=way(TOOL, PROGRAM, ROWS["result"])),
        dict(target="again", color="sky", points=way(PROGRAM, LLM, ROWS["again"])),
        dict(id="answer-1", target="answer", color="violet", points=way(LLM, PROGRAM, ROWS["answer"]), label="호출할 도구 없음", label_at=(BETWEEN, 778)),
        dict(id="answer-2", target="answer", color="violet", points=way(PROGRAM, USER, ROWS["answer"])),
    ],
    steps=[
        dict(light="ask", say="사용자가 목표를 입력합니다. 세 명이 모두 가능한 날짜는 목표에 적혀 있지 않습니다"),
        dict(light="send", say="프로그램이 목표에 도구 설명을 추가해 LLM에 보냅니다. LLM은 이 텍스트만으로 판단합니다"),
        dict(light="request", say="LLM은 텍스트만 출력합니다. 그래서 호출할 도구와 입력값을 적은 요청을 프로그램에 보냅니다"),
        dict(light=["check", "run"], say="프로그램이 요청을 확인한 뒤 도구를 실행합니다. LLM은 도구를 직접 실행하지 않습니다"),
        dict(light="result", say="도구가 조회 결과를 반환합니다. 세 명 모두 일정이 없는 날은 목요일입니다"),
        dict(light="again", say="LLM은 이전 대화를 저장하지 않습니다. 그래서 프로그램이 결과를 추가한 전체 대화를 다시 보냅니다"),
        dict(light="answer", say="모르는 값이 없으므로 LLM은 도구를 호출하지 않고 답변을 출력합니다. 반복이 끝납니다"),
        dict(light="all", badge="done", say="LLM은 요청만 출력하므로, 프로그램이 위험한 요청을 실행 전에 차단할 수 있습니다"),
    ],
)
