"""The same question and the same LLM, with and without the text that was looked up: two sides that can be compared line by line.

The left side is narrow because nothing happens there: the question goes in, a guess comes out. The right side is wide because
that is where the work is done. What both sides have stands at the same height in both, so the eye finds the one difference:
the sheet on the right has more on it.

One question runs through both: "재택은 며칠까지?" The company rule that answers it says "원격근무", so a search for the same
letters would miss it.

Colours keep one meaning:
  gold  the question        mint  what was found, and what is right        rose  a guess
  violet  the map of meanings and the LLM        amber, sky  other subjects on the map
"""
import math

from motiondiagram import parts as p
from motiondiagram import scene

PLAN = dict(
    takeaway="같은 LLM에 같은 질문을 입력해도, 검색한 원문을 함께 입력하면 LLM이 원문에 적힌 값을 근거로 답변하기 때문에 답변이 맞는다.",
    parts="질문(Query), 유사도 검색(Retrieval), 프롬프트 증강(Augmentation), 답변 생성(Generation), 양쪽에 똑같은 LLM",
    steps="질문 -> 양쪽 / 질문만 있는 프롬프트 -> LLM -> 추측한 답변 / 질문 -> 의미가 비슷한 조각 3개 -> 질문 아래에 원문 추가 -> LLM -> 출처를 표시한 답변 -> 번호로 원문 확인",
    moves="질문, 검색한 조각의 원문, 프롬프트, 답변, 출처 번호",
    why="왼쪽 LLM은 회사 규정을 학습하지 않아 값을 추측하고, 오른쪽 LLM은 입력받은 원문에 적힌 값으로 답변한다.",
    limit="질문과 관계없는 조각을 검색하거나 문서에 답이 없으면 오른쪽 답변도 틀린다.",
    example="사내 규정을 묻는 챗봇. 직원은 '재택'이라고 묻고 규정에는 '원격근무'라고 적혀 있다.",
    facts=[
        "질문을 벡터로 변환해 비슷한 조각을 검색하고, 그 조각을 프롬프트에 추가해 모델에 보낸다: Amazon Bedrock User Guide, How Amazon Bedrock knowledge bases work",
        "의미가 비슷한 내용을 검색한다: Amazon OpenSearch Service Developer Guide, Vector search",
        "답에 출처 조각을 표시할 수 있다: Amazon Bedrock User Guide, Retrieving information from data sources (RetrieveAndGenerate)",
        "RAG는 검색 없는 같은 계열 모델보다 구체적이고 사실에 맞는 글을 만든다: Lewis et al., 2020, arXiv:2005.11401",
        "답이 문서에 없거나 상위에 뽑히지 않으면 실패한다: Barnett et al., 2024, arXiv:2401.05856",
        "예시: 질문과 규정 문장, 주 2일과 주 3일, 조각 3개, 벡터 공간의 위치. 실제 벡터는 2차원이 아니라 수백에서 수천 차원이다.",
    ],
    form="두 방법의 비교. 두 방법의 차이를 보여 주기 위해 같은 단계는 같은 높이에 두고, 단계가 더 많은 오른쪽을 넓게 배치한다.",
    page="인쇄물에 넣는다. 종이와 비슷한 크림색 배경.",
)

fade, between = p.fade, p.between
SHEET, DARK = "#171614", "#0a0a0a"
TOPICS = (p.MINT, p.AMBER, p.SKY)                       # what a piece is about: work rules, expenses, security
QUESTION, RULE = "재택은 며칠까지?", "원격근무는 주 2일까지"
MAP = (500, 214)
SPOTS = (((.17, .32), (.405, .18), (.34, .66), (.12, .70)),
         ((.92, .34), (.77, .20), (.80, .52), (.92, .58)),
         ((.48, .88), (.68, .79), (.89, .88)))
AREAS = ((.33, .44, .31, .40), (.85, .38, .145, .34), (.70, .86, .285, .135))
ASKS_AT = (.36, .40)                                    # nearest first: "원격근무", then "재택"


# --- things that return ------------------------------------------------------
def question(c, x, y, w, h=34, opacity=None, size=17):
    """The question as a line on a sheet. x, y: top left."""
    inside = p.text(w / 2, h / 2 + size * .36, QUESTION, size, p.INK) if c.words else p.path(f"M{w / 2 - 50} {h / 2}h100", p.GOLD, 3.4)
    return p.group(p.rect(0, 0, w, h, "#1d1710", 6, stroke=p.GOLD, sw=1.8) + inside, x, y, opacity=opacity)


def tag(c, x, y, number, size=20, opacity=1.0):
    """The number a found piece keeps from the search to the answer; dots when words are not wanted."""
    body = p.rect(-size / 2, -size / 2, size, size, p.MINT, 3)
    body += p.text(0, size * .31, number, size * .84, DARK, 700) if c.words else "".join(p.circle((k - (number - 1) / 2) * size * .28, 0, size * .1, DARK) for k in range(number))
    return p.group(body, x, y, opacity=opacity)


def llm(c, x, y, size=66, glow=0.0):
    """The same model on both sides."""
    out = p.chip(x, y, size, p.VIOLET, 0 if c.words else glow)
    if glow > .01:
        out = "".join(p.rect(x - size / 2 - g, y - size / 2 - g, size + 2 * g, size + 2 * g, "none", 9 + g, stroke=p.VIOLET, sw=3, stroke_opacity=round(a * glow, 3)) for g, a in ((3, .5), (7, .22))) + out
    return out + (p.rect(x - 21, y - 12, 42, 24, p.mix("#1b1730", p.VIOLET, .22 * glow), 4) + p.text(x, y + 6, "LLM", 17, p.INK, 700) if c.words else "")


def says(c, x, y, w, words, tint, opened, wrote, cited=0.0):
    """What the model answers: three dots while it writes, then the words, then the number of its source. x, y: top left; 50 high."""
    waiting, room = 1 - fade(wrote, 0, .3), w - (40 if cited is not None else 0)
    inside = p.group(p.typing(w / 2 - 10, 27, c.t * 1.5 % 1, p.INK), opacity=waiting) if waiting > 0 else ""
    inside += p.group(p.text(room / 2, 32, words, 20, p.INK, 700), opacity=wrote) if c.words else p.words(24, 25, (room - 60,), tint, wrote, w=4)
    return p.bubble(x, y, w, 50, tint, "left", inside + (tag(c, w - 28, 25, 1, 22, cited) if cited else ""), "#171226", opened)


def seam(c):
    """Fades with the engine at both ends of the loop, for a change on what stays."""
    return max(0, min(1, c.t / .35, (c.seconds - c.t) / .45))


# --- on both sides -------------------------------------------------------------
@scene(seconds=4, still=2.4, backdrop=None, returns="fades", size=(300, 78))
def one_question(c):
    asked = p.text(116, 31, QUESTION, 21, p.INK, 700) if c.words else p.words(46, 23, (140,), p.INK, 1, w=4)
    return p.person(28, 74, 1.3, coat=p.GOLD), p.bubble(62, 8, 232, 48, p.GOLD, "left", p.group(asked, opacity=fade(c.t, .7)), "#1d1710", fade(c.t, .2))


@scene(seconds=4, still=2.4, backdrop=None, returns="fades", size=(300, 62))
def only_the_question(c):
    """The sheet the left LLM gets: one line, and nothing to read."""
    return p.rect(1.2, 1.2, 297.6, 59.6, SHEET, 9, stroke=p.INK, sw=2.2), question(c, 14, p.lerp(4, 14, fade(c.t, .2, .5)), 272, opacity=fade(c.t, .2, .5))


@scene(seconds=5, still=3.7, backdrop=None, returns="fades", size=(322, 82))
def makes_up_a_number(c):
    glow = between(c.t, .2, 2.2, .3) * seam(c)
    out = says(c, 100, 15, 204, "주 3일입니다", p.ROSE, fade(c.t, .8), fade(c.t, 1.8, .4), None) + p.verdict(304, 16, False, 13, fade(c.t, 2.8))
    return "", out, llm(c, 46, 41, glow=glow)


# --- only on the right ---------------------------------------------------------
def place(spot):
    return spot[0] * MAP[0], spot[1] * MAP[1]


@scene(seconds=6, still=4, backdrop=p.MIND, returns="fades", size=MAP)
def nearest_in_meaning(c):
    """The question lands on a map where near means alike, and takes its three nearest neighbours."""
    ask, crowd = place(ASKS_AT), [(*place(spot), k) for k, spots in enumerate(SPOTS) for spot in spots]
    near = sorted(range(len(crowd)), key=lambda i: math.dist(ask, crowd[i][:2]))[:3]
    reach = math.dist(ask, crowd[near[2]][:2]) + 20
    radius, chosen = reach * p.ease(p.span(c.t, 1.5, 1.1)), fade(c.t, 2.6, .35) * seam(c)
    stage = p.chart_field(0, 0, *MAP, p.VIOLET, 22)
    for (u, v, ru, rv), tint, k in zip(AREAS, TOPICS, (.5 + .5 * chosen, .5 - .4 * chosen, .5 - .4 * chosen)):
        x, y = place((u, v))
        stage += f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{ru * MAP[0]:.1f}" ry="{rv * MAP[1]:.1f}" fill="{tint}" fill-opacity="{.06 + .12 * k:.3f}"/>'
    for i, (x, y, k) in enumerate(crowd):
        stage += p.token(x, y, k, 9, TOPICS[k], 1 - (.55 * chosen if i not in near else 0))
    if c.words:
        x, y = place(SPOTS[0][1])
        stage += p.text(x + 21, y + 5, "원격근무", 15, p.MINT, 600, "start")
    fall = p.ease(p.span(c.t, .3, .9))
    out = [p.draw_line([(ask[0], -4), (ask[0], ask[1] - 14)], fall, p.GOLD, 2.4, stroke_dasharray="2 6")]
    if radius > 1:
        out.append(p.circle(*ask, radius, p.GOLD, fill_opacity=.12, stroke=p.GOLD, sw=2.4))
    for order, i in enumerate(near):
        (x, y, k), link = crowd[i], fade(c.t, 2.6 + .25 * order, .3)
        hit = p.ease((radius - math.dist(ask, (x, y)) + 5) / 8) if radius > 1 else 0
        if link > 0:
            out.append(p.line([ask, (p.lerp(ask[0], x, link), p.lerp(ask[1], y, link))], p.GOLD, 2.6))
        if hit > 0:
            out.append(p.token(x, y, k, 9 + 5 * hit, TOPICS[k], 1, "#ffffff" if hit > .5 else None))
        if link > 0 and c.words:                        # nearest first; the number stays with the piece
            out.append(p.group(p.text(x, y + 6, order + 1, 17, DARK, 700), opacity=link))
    mark = p.path("M0 -11L11 0L0 11L-11 0Z", DARK, 1.6, p.GOLD) + p.path("M-2.8 -2.8a2.9 2.9 0 1 1 3.6 2.8q-.8 .4 -.8 1.7M0 5v.2", DARK, 1.9)
    out.append(p.group(mark, ask[0], p.lerp(-16, ask[1], fall), 1.6))
    return stage, "".join(out)


@scene(seconds=6, still=3.6, backdrop=None, returns="fades", size=(380, 174))
def text_below_the_question(c):
    """The same sheet as on the left, but the found sentences come in below the question. Told again, it shows where the answer came from."""
    again, w = c.round > 0, 380
    tall = 62 + 37.4 * sum(1 if again else p.ease(p.span(c.t, .5 + .7 * k, .5)) for k in range(3))
    stage = p.rect(1.2, 1.2, w - 2.4, 59.6, SHEET, 9, stroke=p.INK, sw=2.2) if not again else ""
    out, seen = [p.rect(1.2, 1.2, w - 2.4, tall - 2.4, SHEET, 9, stroke=p.INK, sw=2.2)], fade(c.t, .5, .4)
    rows = []
    for k in range(3):
        u = 1 if again else p.ease(p.span(c.t, .5 + .7 * k, .6))
        if u <= 0:
            continue
        read = seen if again and k == 0 else 0          # the row the answer names
        body = p.rect(0, 0, w - 28, 31, p.mix("#0d1b26", p.MINT, .3 * read), 6, stroke=p.MINT, sw=1.8 + 1.8 * read) + tag(c, 20, 15.5, k + 1)
        body += p.text(42, 21.5, RULE, 17, p.INK, 600, "start") if k == 0 and c.words else p.path(f"M42 15.5h{(220, 240, 180)[k]}", p.MINT, 3.4, stroke_opacity=.65)
        dim = 1 - .55 * seen if again and k else 1
        rows.append(p.group(body, p.lerp(90, 14, u), 55 + 37.4 * k, opacity=u * dim))
    if again:
        return "".join(out) + question(c, 14, 14, w - 28), "".join(rows)
    return stage, "".join(out + rows), question(c, 14, 14, w - 28)


@scene(seconds=5.4, still=3.9, backdrop=None, returns="fades", size=(400, 82))
def reads_and_cites(c):
    glow = between(c.t, .2, 2.4, .3) * seam(c)
    out = says(c, 100, 15, 268, "주 2일입니다", p.MINT, fade(c.t, .8), fade(c.t, 1.8, .4), fade(c.t, 2.5, .3)) + p.verdict(368, 16, True, 13, fade(c.t, 3.1))
    return "", out, llm(c, 46, 41, glow=glow)


# --- where everything stands ---------------------------------------------------
LEFT, RIGHT = (40, 218, 372, 638), (436, 218, 804, 638)         # the narrow side and the wide one
MIDDLE, NAMES = LEFT[0] + LEFT[2] / 2, 988                      # the middle of the left side; where the words of the right side start
READS, TELLS = 532, 802                                         # both sheets start at the first height, both answers stand at the second


def nothing_is_looked_up(g):
    """Where the right side has its search, the left side has an empty frame, and the question passes through it."""
    box = g.box["find"]
    return (p.rect(MIDDLE - 160, box.y, 320, box.h, "none", 10, stroke=g.sub, sw=1.6, stroke_dasharray="5 7", stroke_opacity=.55)
            + p.text(MIDDLE + 16, box.y + box.h / 2 + 6, "검색 단계 없음", 17, g.sub, 600, "start"))


DIAGRAM = dict(
    id="rag-or-guess",
    title="RAG 적용 전후의 답변 비교",
    subtitle="검색 증강 생성(Retrieval-Augmented Generation): 검색한 원문을 질문과 함께 LLM에 입력하는 방법",
    page="#faf6ef",
    canvas=(1280, 946),
    ground=[("alone", nothing_is_looked_up)],
    zones=[dict(id="without", name="질문만 입력", color="rose", box=LEFT), dict(id="with", name="질문과 원문 입력", color="mint", box=RIGHT)],
    cards=[
        dict(id="ask", name="같은 질문", term="Query", color="gold", number=False, shape="open", at=(640, 140), width=300, words="right", scene=one_question),
        dict(id="alone", name="질문만 있는 프롬프트", color="gold", number=False, shape="open", at=(MIDDLE, READS + 31), width=300, words="none", scene=only_the_question),
        dict(id="guess", name="추측한 답변", color="rose", number=False, shape="open", at=(MIDDLE, TELLS), width=322, words="none", scene=makes_up_a_number),
        dict(id="find", name="유사도 검색", term="Retrieval", line="질문과 의미가 비슷한\n문서 조각 3개를 검색", color="violet", shape="open",
             at=(710, 370), width=500, words=(NAMES, 318), scene=nearest_in_meaning),
        dict(id="add", name="프롬프트 증강", term="Augmentation", line="검색한 원문을\n질문 아래에 추가", color="gold", shape="open",
             at=(720, READS + 87), width=380, words=(NAMES, 566), still_round="first", scene=text_below_the_question),
        dict(id="answer", name="답변 생성", term="Generation", line="원문을 근거로 답변하고\n출처 번호를 표시", color="mint", shape="open",
             at=(730, TELLS), width=400, words=(NAMES, 752), scene=reads_and_cites),
    ],
    connectors=[
        dict(source="ask", target="alone", label="질문", color="gold", leave=(600, 162), points=[(600, 196), (MIDDLE, 196), (MIDDLE, 560)], label_at=(420, 184)),
        dict(source="ask", target="find", label="질문", color="gold", leave=(640, 162), points=[(640, 300)], label_at=(666, 200)),
        dict(source="alone", target="guess", label="프롬프트", color="white", points=[(MIDDLE - 115, 560), (MIDDLE - 115, TELLS)]),
        dict(source="find", target="add", label="검색한 원문", color="mint"),
        dict(source="add", target="answer", label="프롬프트", color="white", points=[(576, 640), (576, TELLS)]),
        dict(id="source", source="answer", target="add", label="출처", color="mint", dashed=True, points=[(880, TELLS), (880, 640)]),
    ],
    steps=[
        dict(light="ask", say="같은 질문을 같은 LLM에 두 가지 방법으로 입력합니다"),
        dict(light="alone", say="왼쪽은 질문만 입력합니다. LLM은 이 회사의 규정을 학습하지 않았습니다"),
        dict(light="guess", say="참고할 문서가 없으므로 LLM이 숫자를 추측합니다. 추측한 답변은 실제 규정과 다릅니다"),
        dict(light="find", say="오른쪽은 문서를 먼저 검색합니다. 단어가 달라도 의미가 비슷하면 벡터 간 거리가 가깝습니다"),
        dict(light="add", say="검색한 조각의 원문을 질문 아래에 추가합니다. LLM은 질문과 원문을 함께 입력받습니다"),
        dict(light="answer", draw=["add-to-answer"], say="같은 LLM이 원문에 적힌 값으로 답변하고, 그 값이 적힌 조각의 번호를 표시합니다"),
        dict(light="add", draw=["source"], say="번호에 해당하는 원문을 읽으면 답변이 실제 규정과 같은지 확인할 수 있습니다"),
        dict(light="all", badge="done", say="두 방법은 LLM에 입력한 텍스트만 다릅니다. 관계없는 문서를 검색하면 오른쪽 답변도 틀립니다"),
    ],
)
