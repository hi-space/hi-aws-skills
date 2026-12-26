"""RAG: how a question finds its passage, and why the answer can name its source.

One question runs through all six cards: "재택은 며칠까지?" The company rule that
answers it says "원격근무", so a search for the same letters would miss it.

Colours keep one meaning in every scene:
  gold  the question        mint  the subject the question is about, and what is right
  violet  the embedding model and its map        white  the LLM and its prompt
  amber, sky  other subjects        rose  a wrong answer

The steps have no `seconds`: each lasts until its scene has reached `still`, the moment
at which its point is made.
"""
import math

from motiondiagram import parts as p
from motiondiagram import scene

PLAN = dict(
    takeaway="질문과 의미가 비슷한 원문을 먼저 검색해 프롬프트에 추가하기 때문에, LLM은 학습하지 않은 내용도 원문을 근거로 답변한다.",
    parts="문서 분할(Chunking), 임베딩 모델(Embedding Model), 벡터 저장소(Vector Store), 유사도 검색(Retrieval), "
          "프롬프트 증강(Augmentation), 답변 생성(Generation, LLM)",
    steps="문서 -> 문단별 조각 -> 임베딩 모델 -> 벡터 -> 원문과 함께 저장 / 질문 -> 같은 모델 -> 질문 벡터 -> 거리가 가까운 조각 -> "
          "질문 + 조각 원문 = 프롬프트 -> LLM -> 출처를 표시한 답변",
    moves="문서 조각, 조각의 벡터와 원문, 질문 벡터, 검색한 조각의 원문, 완성된 프롬프트, 출처 번호를 표시한 답변",
    why="같은 LLM에 질문만 입력하면 값을 추측해 틀리고, 검색한 원문을 함께 입력하면 원문에 적힌 값으로 답변하고 출처를 표시한다.",
    limit="질문과 관계없는 조각을 검색하거나 문서에 답이 없으면 답변도 틀린다.",
    example="사내 규정을 묻는 챗봇. 직원은 '재택'이라고 묻고 규정에는 '원격근무'라고 적혀 있다.",
    facts=[
        "문서를 조각으로 나누고, 조각을 벡터로 변환해 인덱스에 저장하고, 원본과의 연결을 유지한다. 질문도 벡터로 변환해 비슷한 조각을 검색하고, "
        "그 조각을 프롬프트에 추가해 모델에 보낸다: Amazon Bedrock User Guide, How Amazon Bedrock knowledge bases work",
        "질문은 문서와 같은 방법으로 벡터로 변환한다. 가까운 정도는 유클리드 거리, 코사인 거리, 내적으로 잰다: "
        "AWS Prescriptive Guidance, Retrievers for RAG workflows",
        "검색용 문서는 문단이나 절 같은 논리 단위로 나누기를 권한다: Amazon Bedrock User Guide, Amazon Titan Text Embeddings models",
        "짧은 텍스트의 임베딩이 더 정밀하다: Amazon Bedrock User Guide, How content chunking works for knowledge bases",
        "의미가 비슷한 내용을 검색한다: Amazon OpenSearch Service Developer Guide, Vector search",
        "답에 출처 조각을 표시할 수 있다: Amazon Bedrock User Guide, Retrieving information from data sources (RetrieveAndGenerate)",
        "RAG는 검색 없는 같은 계열 모델보다 구체적이고 사실에 맞는 글을 만든다: Lewis et al., 2020, arXiv:2005.11401",
        "답이 문서에 없거나 상위에 뽑히지 않으면 실패한다: Barnett et al., 2024, arXiv:2401.05856",
        "예시: 질문과 규정 문장, 주 2일과 주 3일, 조각 3개, 벡터 공간의 위치. 실제 벡터는 2차원이 아니라 수백에서 수천 차원이다.",
    ],
    form="두 줄의 카드. 사전 준비와 질문 처리는 실행하는 시점이 다르고, 각각 세 단계로 이루어진다.",
    page="기술 문서와 발표 화면에 사용한다. 어두운 배경.",
)

fade = p.fade
GREY = "#94a3b8"
PAPER = "#0d1b26"
DARK = "#0a0a0a"
TOPICS = (p.MINT, p.AMBER, p.SKY)                       # what a piece is about: work rules, expenses, security
NAMES = ("근무", "경비", "보안")
BARS = ((13, 5, 9, 16, 7), (5, 15, 10, 4, 12), (16, 9, 4, 6, 14))
ASKED = (12, 6, 10, 15, 6)                              # the question's numbers: nearly the pattern of the mint pieces
QUESTION, RULE = "재택은 며칠까지?", "원격근무는 주 2일까지"

# One map for the embedding card and the search card: places as fractions of its width and height.
SPOTS = (((.17, .32), (.42, .20), (.34, .66), (.12, .70)),
         ((.92, .34), (.77, .20), (.80, .52), (.92, .58)),
         ((.48, .88), (.68, .79), (.89, .88)))
AREAS = ((.33, .44, .31, .40), (.85, .38, .145, .34), (.70, .86, .285, .135))
ASKS_AT = (.36, .40)                                    # nearest first: "원격근무", then "재택"


# --- things that return in several scenes ------------------------------------
def ellipse(x, y, rx, ry, fill, opacity=1.0, stroke=None, w=None):
    edge = f' stroke="{stroke}" stroke-width="{w}"' if stroke else ""
    return f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{fill}" fill-opacity="{opacity:.3f}"{edge}/>'


def vector(x, y, bars, fill, scale=1.0, opacity=1.0):
    """A vector as what it is: a row of numbers, each drawn as a bar."""
    return p.group("".join(p.rect(6 * i - 14.2, -h / 2, 4.4, h, fill, 1) for i, h in enumerate(bars)), x, y, scale, opacity=opacity)


def tag(c, x, y, number, size=16, opacity=1.0):
    """The number a found piece keeps from the search to the answer; dots when words are not wanted."""
    body = p.rect(-size / 2, -size / 2, size, size, p.MINT, 3)
    if c.words:
        body += p.text(0, size * .31, number, size * .84, DARK, 700)
    else:
        body += "".join(p.circle((k - (number - 1) / 2) * size * .28, 0, size * .1, DARK) for k in range(number))
    return p.group(body, x, y, opacity=opacity)


def piece(c, x, y, w, h, tint, says="", lines=2, opacity=1.0, glow=0.0):
    """A piece of a document: its sentence, or lines of writing."""
    body = p.rect(-w / 2, -h / 2, w, h, p.mix(PAPER, tint, .22 * glow), 5, stroke=tint, sw=1.6 + 1.2 * glow)
    if says and c.words:
        body += p.text(0, 4.8, says, 13.5, p.INK)
    else:
        for i in range(lines):
            body += p.path(f"M{p.n(-w / 2 + 9)} {p.n(-h / 2 + (i + 1) * h / (lines + 1))}h{p.n((w - 18) * (1, .62, .84)[i % 3])}", tint, 2.8, stroke_opacity=.65)
    return p.group(body, x, y, opacity=opacity)


def place(box, spot):
    x, y, w, h = box
    return x + spot[0] * w, y + spot[1] * h


def meaning_map(box, lit=(0, 0, 0)):
    """A space where near means alike; every subject has its own area."""
    x, y, w, h = box
    out = p.chart_field(x, y, w, h, p.VIOLET, 21)
    for (u, v, ru, rv), tint, k in zip(AREAS, TOPICS, lit):
        cx, cy = place(box, (u, v))
        out += ellipse(cx, cy, ru * w, rv * h, tint, .05 + .11 * k)
    return out


def question_mark(x, y, size=1.0, opacity=1.0):
    """The question on the map: a gold diamond."""
    return p.group(p.path("M0 -11L11 0L0 11L-11 0Z", DARK, 1.6, p.GOLD)
                   + p.path("M-2.8 -2.8a2.9 2.9 0 1 1 3.6 2.8q-.8 .4 -.8 1.7M0 5v.2", DARK, 1.9), x, y, size, opacity=opacity)


# --- the six scenes ----------------------------------------------------------
@scene(seconds=6, still=4.2, backdrop=p.DESK, returns="fades")
def split_by_subject(c):
    """The whole page is a mix of three subjects. Cut at the paragraphs, every piece has one."""
    rows, widths = (35, 73, 111), ((58, 46, 54), (60, 42, 50), (48, 58, 34))

    def writing(k, x, y, opacity):
        return "".join(p.path(f"M{x} {y + 10 * i}h{w}", TOPICS[k], 3.4, stroke_opacity=round(opacity, 3)) for i, w in enumerate(widths[k]))

    stage = p.page(22, 12, 84, 136, GREY, 0) + "".join(writing(k, 34, y, .22) for k, y in enumerate(rows))
    out = []
    leaves = [2.05 + .5 * k for k in range(3)]
    for k, y in enumerate(rows):                            # bright until its piece has left
        out.append(writing(k, 34, y, .8 * (1 - fade(c.t, leaves[k], .4))))
    mixed = fade(c.t, .25) * (1 - fade(c.t, 1.95, .4))      # the page as a whole: one ball of three colours
    slices = ""
    for k in range(3):
        a, b = math.radians(-150 + 120 * k), math.radians(-30 + 120 * k)
        slices += p.path(f"M0 0L{24 * math.cos(a):.2f} {24 * math.sin(a):.2f}A24 24 0 0 1 {24 * math.cos(b):.2f} {24 * math.sin(b):.2f}Z", fill=TOPICS[k])
    named = p.text(220, 119, "여러 주제", 14, p.SUB) if c.words else ""
    out.append(p.group(p.path("M114 76H180m-7 -6l7 6l-7 6", GREY, 2.2) + p.group(slices, 220, 76) + named, opacity=mixed))
    for i, y in enumerate((64, 102)):                       # the cuts
        u = p.span(c.t, 1.35 + .3 * i, .35)
        if u > 0:
            tip = p.lerp(14, 114, p.ease(u))
            out.append(p.path(f"M14 {y}H{tip:.2f}", p.INK, 1.8, round=False, stroke_dasharray="5 3", stroke_opacity=round(1 - fade(c.t, 3.6), 3)))
            if u < 1:
                out.append(p.path(f"M{tip:.2f} {y - 5}l9 5l-9 5Z", fill=p.INK))
    for k, y in enumerate(rows):
        u = p.ease(p.span(c.t, leaves[k], .7))
        if u > 0:
            x, to = p.lerp(64, 192, u), p.lerp(y + 10, 34 + 46 * k, u)
            body = p.rect(-42, -18.5, 84, 37, PAPER, 5, stroke=TOPICS[k], sw=1.7) + writing(k, -30, -10, .8)
            out.append(p.group(body, x, to, opacity=min(1, u * 4)))
            named = fade(c.t, leaves[k] + .55)
            out.append(p.token(258, to, k, 5 + 4 * named, TOPICS[k], named))
            if c.words:
                out.append(p.group(p.text(273, to + 5, NAMES[k], 14.5, TOPICS[k], 600, "start"), opacity=named))
    return stage, "".join(out)


@scene(seconds=6, still=5, backdrop=p.MIND, returns="fades")
def meaning_becomes_a_place(c):
    """Text, model, numbers, place: like texts get like numbers and land side by side."""
    box, chip, shelf = (176, 12, 136, 136), (97, 80), 147
    waits, says = (36, 80, 124), ("원격근무", "", "")
    starts = [.35 + 1.25 * k for k in range(3)]
    lands = [s + 1.45 for s in starts]
    seam = max(0, min(1, c.t / .35, (6 - c.t) / .45))       # the areas light up on the map, which itself stays
    stage = meaning_map(box, [seam * fade(c.t, at, .4) for at in lands])
    for y in waits:                                         # in on the left, out on the right
        stage += p.line([(68, y), (74, y), (78, 80 + (y - 80) * .22)], p.VIOLET, 1.4, stroke_opacity=.35)
        stage += p.line([(117, 80 + (y - 80) * .22), (121, y), (127, y)], p.VIOLET, 1.4, stroke_opacity=.35)
    for k in range(3):                                      # pieces that are on the map already
        x, y = place(box, SPOTS[k][0])
        stage += p.token(x, y, k, 6.5, TOPICS[k], .6)
        if k == 0 and c.words:
            stage += p.text(x, y + 20, "재택", 13.5, p.MINT)
    glow, out = 0.0, []
    for k in range(3):
        t, (x, y) = c.t - starts[k], place(box, SPOTS[k][1])
        out.append(piece(c, 36, waits[k], 62, 26, TOPICS[k], says[k], opacity=1 - .36 * fade(t, .1, .4)))
        if 0 < t < .6:                                      # a copy goes into the model
            u = p.ease(p.span(t, 0, .6))
            out.append(piece(c, p.lerp(70, chip[0], u), p.lerp(waits[k], chip[1], u), 32, 20, TOPICS[k], "", opacity=min(1, u * 8) * (1 - fade(t, .42, .18))))
        glow = max(glow, fade(t, .4, .25) * (1 - fade(t, .95, .35)))
        if t > .65:                                         # out come its numbers, and they stay in view
            u = p.ease(p.span(t, .65, .35))
            out.append(vector(p.lerp(chip[0] + 14, shelf, u), p.lerp(chip[1], waits[k], u), BARS[k], TOPICS[k], p.lerp(.5, 1, u), min(1, u * 3)))
        if 1.0 < t < 1.55:                                  # the numbers are a place on the map; the way there avoids the words
            u = p.ease(p.span(t, 1.0, .5))
            bow, late = ((-8, 1), (44, 1.6), (0, 1))[k]
            out.append(vector(p.lerp(shelf, x, u), p.lerp(waits[k], y, u) + bow * math.sin(math.pi * u ** late), BARS[k], TOPICS[k], p.lerp(1, .35, u), 1 - fade(t, 1.42, .12)))
        if t > 1.4:
            ring = p.span(t, 1.5, .6)
            out.append(p.token(x, y, k, 7, TOPICS[k], fade(t, 1.4, .15), "#ffffff"))
            if 0 < ring < 1:
                out.append(p.ring(x, y, 7 + 13 * ring, TOPICS[k], 1 - ring))
            if k == 0 and c.words:
                out.append(p.group(p.text(x + 6, y + 22, says[0], 13.5, p.MINT), opacity=fade(t, 1.45)))
    core = p.rect(chip[0] - 10.5, chip[1] - 10.5, 21, 21, p.VIOLET, 5, fill_opacity=round(.6 * glow * seam, 3))
    return stage, "".join(out), p.chip(*chip, 40) + core


@scene(seconds=6, still=4.4, backdrop=p.DESK, returns="fades")
def vector_beside_its_text(c):
    """Every row keeps two things: numbers to search by, and the sentence to read out."""
    left, right, rows, order = 98, 238, (69, 98, 127), (1, 0, 2)
    x0, x1, top, base = 54, 313, 17, 145
    middle, rx = (x0 + x1) / 2, (x1 - x0) / 2
    stage = p.path(f"M{x0} {top}V{base}A{rx} 8 0 0 0 {x1} {base}V{top}", GREY, 1.8, "#12181f", round=False) + ellipse(middle, top, rx, 8, "#1d2731", 1, GREY, 1.8)
    lens = p.circle(-1.5, -1.5, 5.5, stroke=p.SUB, sw=2) + p.path("M3 3L7.5 7.5", p.SUB, 2.6)
    speech = p.rect(-8, -7, 16, 11, "none", 3.5, stroke=p.SUB, sw=2) + p.path("M-4 4v5l5 -5", p.SUB, 2)
    if c.words:
        stage += p.group(lens, 73, 41) + p.text(84, 46, "검색용", 13.5, p.SUB, 600, "start")
        stage += p.group(speech, 207, 42) + p.text(221, 46, "답변용", 13.5, p.SUB, 600, "start")
    else:
        stage += p.group(lens, left, 42, 1.2) + p.group(speech, right, 42, 1.2)
    out, found = [], fade(c.t, 3.75, .35)
    for j, (k, y) in enumerate(zip(order, rows)):
        s = .3 + .55 * j
        u = p.ease(p.span(c.t, s, .75))
        mine = k == 0
        dim = 1 - (0 if mine else .62 * found)
        if u > 0:
            linked = p.span(c.t, s + .7, .25)
            if linked > 0:                                  # the pair belongs together
                out.append(p.group(p.draw_line([(left + 21, y), (right - 72, y)], linked, p.MINT if mine else GREY, 1.8 + 1.4 * (found if mine else 0),
                                               stroke_dasharray=None if mine and found > .5 else "3 4"), opacity=dim))
            out.append(vector(p.lerp(-24, left, u), y, BARS[k], TOPICS[k], 1.15, dim))
            out.append(piece(c, p.lerp(-110, right, u), y, 140, 23, TOPICS[k], "", 1 if mine else 2, dim, found if mine else 0))
            if mine and c.words:                            # the sentence itself, once the piece is in its place
                shown = fade(c.t, s + .75, .2)
                out.append(p.group(p.rect(right - 64, y - 8, 128, 16, p.mix(PAPER, p.MINT, .22 * found), 2) + p.text(right, y + 5, RULE, 13.5, p.INK), opacity=shown))
    seen = fade(c.t, 2.55)                                  # the search looks at the numbers and takes the sentence beside them
    if seen > 0:
        y = p.lerp(rows[0], rows[1], fade(c.t, 3.1, .5))
        out.append(p.group(p.circle(0, 0, 18, p.GOLD, fill_opacity=.12, stroke=p.GOLD, sw=2.6) + p.path("M13 13L22 22", p.GOLD, 4), left, y, opacity=seen))
    return stage, "".join(out)


@scene(seconds=6, still=4.2, backdrop=p.MIND, returns="fades")
def question_on_the_same_map(c):
    """The question goes through the same model, lands on the same map, and takes its nearest neighbours."""
    box, chip = (142, 12, 170, 136), (92, 100)
    ask = place(box, ASKS_AT)
    crowd = [(*place(box, spot), k) for k, spots in enumerate(SPOTS) for spot in spots]
    near = sorted(range(len(crowd)), key=lambda i: math.dist(ask, crowd[i][:2]))[:3]
    reach = math.dist(ask, crowd[near[2]][:2]) + 11
    seam = max(0, min(1, c.t / .35, (6 - c.t) / .45))
    radius, chosen = reach * p.ease(p.span(c.t, 2.35, .9)), fade(c.t, 3.25, .35) * seam
    stage = meaning_map(box, (.5 + .5 * chosen, .5 * (1 - chosen), .5 * (1 - chosen)))
    for i, (x, y, k) in enumerate(crowd):
        stage += p.token(x, y, k, 6, TOPICS[k], .85 - (.55 * chosen if i not in near else 0))
    stage += p.person(24, 100, .85, coat=p.GOLD)
    if c.words:
        stage += p.text(chip[0], 146, "같은 모델", 13.5, p.VIOLET)
    out = []
    asked = p.text(58, 22, QUESTION, 14.5, p.INK) if c.words else p.words(14, 13, (76, 48), p.INK, 1, 10)
    out.append(p.bubble(6, 8, 116, 34, p.GOLD, "left", asked, "#1d1710", fade(c.t, .2)))
    if .75 < c.t < 1.35:                                    # the question goes into the model
        u = p.ease(p.span(c.t, .75, .55))
        out.append(p.snippet(p.lerp(70, chip[0], u), p.lerp(34, chip[1], u), 36, 19, p.GOLD, "#1d1710", opacity=min(1, u * 5) * (1 - fade(c.t, 1.15, .18))))
    if 1.45 < c.t < 2.2:                                    # out as numbers, like the pieces before it
        u = p.ease(p.span(c.t, 1.45, .75))
        out.append(vector(p.lerp(chip[0], ask[0], u), p.lerp(chip[1], ask[1], u) - 12 * math.sin(math.pi * u), ASKED, p.GOLD, p.lerp(1.3, .45, p.ease((u - .5) / .5)), min(1, u * 6)))
    way = [(chip[0] + 29, chip[1] - 8), (chip[0] + 52, chip[1] - 12), (ask[0] - 28, ask[1] + 12), (ask[0] - 13, ask[1] + 4)]
    out.append(p.draw_line([(chip[0], 43), (chip[0], chip[1] - 30)], p.ease(p.span(c.t, .75, .45)), p.GOLD, 2)
               + p.draw_line(way, p.ease(p.span(c.t, 1.5, .7)), p.GOLD, 1.8, stroke_dasharray="2 5"))
    if radius > 1:
        out.append(p.circle(*ask, radius, p.GOLD, fill_opacity=.12, stroke=p.GOLD, sw=2))
    for order, i in enumerate(near):
        x, y, k = crowd[i]
        hit = p.ease((radius - math.dist(ask, (x, y)) + 5) / 8) if radius > 1 else 0
        link = fade(c.t, 3.25 + .15 * order, .3)
        if link > 0:
            out.append(p.line([ask, (p.lerp(ask[0], x, link), p.lerp(ask[1], y, link))], p.GOLD, 2.2))
        if hit > 0:
            out.append(p.token(x, y, k, 6 + 3.6 * hit, TOPICS[k], 1, "#ffffff" if hit > .5 else None))
        if link > 0 and c.words:                            # nearest first; the number stays with the piece
            out.append(p.group(p.text(x, y + 4.6, order + 1, 13, DARK, 700), opacity=link))
    out.append(question_mark(*ask, 1, fade(c.t, 2.1, .15)))
    glow = fade(c.t, 1.15, .25) * (1 - fade(c.t, 1.75, .35)) * seam
    return stage, "".join(out), p.chip(*chip, 44, p.VIOLET, 0) + p.rect(chip[0] - 11.5, chip[1] - 11.5, 23, 23, p.VIOLET, 5, fill_opacity=round(.6 * glow, 3))


@scene(seconds=6, still=4.2, backdrop=p.DESK, returns="fades")
def evidence_joins_the_question(c):
    """The prompt starts as the question alone and grows as the found sentences are put under it."""
    x0, w, rows = 122, 186, (67, 97, 127)
    starts = [1.0 + .75 * k for k in range(3)]
    dock = [p.ease(p.span(c.t, s, .7)) for s in starts]
    tall = 42 + sum(more * p.ease(p.span(c.t, s + .05, .5)) for s, more in zip(starts, (34, 30, 30)))
    whole = fade(c.t, 3.4, .4)
    stage = p.rect(x0, 11, w, 42, "#171614", 8, stroke=p.INK, sw=1.6)
    out = [p.rect(x0, 11, w, tall, "#171614", 8, stroke=p.INK, sw=1.6 + 1.2 * whole)]
    ask = p.rect(x0 + 8, 19, w - 16, 26, "#1d1710", 5, stroke=p.GOLD, sw=1.6)
    if c.words:
        ask += p.text(x0 + w / 2, 37, QUESTION, 14.5, p.INK)
    else:
        ask += p.path(f"M{x0 + 40} 32h92", p.GOLD, 3) + question_mark(x0 + 24, 32, .62)
    for k, (y, u) in enumerate(zip(rows, dock)):
        come = fade(c.t, .25 + .12 * k)
        wide = p.lerp(72, w - 16, u)
        x = p.lerp(50, x0 + w / 2, u)
        body = p.rect(-wide / 2, -12, wide, 24, PAPER, 5, stroke=p.MINT, sw=1.6)
        inside = -wide / 2 + 30
        if k == 0 and c.words:
            body += p.group(p.text(inside, 5, RULE, 14, p.INK, 600, "start"), opacity=fade(c.t, starts[k] + .6, .25))
            if u < 1:
                body += p.path(f"M{inside:.2f} 0h30", p.MINT, 3, stroke_opacity=round(.65 * (1 - fade(u, .5, .25)), 3))
        else:
            reach = p.lerp(30, (120, 96, 108)[k], u)
            body += p.path(f"M{inside:.2f} 0h{reach:.2f}", p.MINT, 3, stroke_opacity=.65)
        out.append(p.group(body + tag(c, -wide / 2 + 15, 0, k + 1, 15), x, y, opacity=come))
    if c.words:                                             # names of the two parts, once both are there
        out.append(p.group(p.text(x0 - 12, 37, "질문", 14, p.GOLD, 600, "end")
                           + p.text(x0 - 26, 102, "검색한 원문", 14, p.MINT, 600, "end")
                           + p.path(f"M{x0 - 12} 57h-6V137h6", p.MINT, 1.8), opacity=whole))
    else:
        out.append(p.group(p.path(f"M{x0 - 12} 57h-6V137h6", p.MINT, 1.8), opacity=whole))
    return stage, "".join(out), ask


@scene(seconds=6, still=4, backdrop=p.MIND, returns="fades")
def guess_or_evidence(c):
    """The same LLM twice: with the question alone it guesses, with the sentences beside it it reads and cites."""
    left, right, y, shelf = 80, 206, 102, 285
    pieces = (91, 115, 139)
    stage = p.path("M150 14V148", p.SUB, 1.2, stroke_dasharray="3 5", stroke_opacity=.4)
    if c.words:
        stage += p.text(left - 2, 22, "질문만 입력", 13.5, p.ROSE) + p.text(232, 22, "질문과 원문 입력", 13.5, p.MINT)
    out, front = [], ""
    for x in (left, right):
        stage += p.path(f"M{x} 137V130", p.GOLD, 1.6, stroke_opacity=.6) + question_mark(x, 145, .92)
        front += p.chip(x, y, 40, p.INK, 0) + (p.rect(x - 14, y - 8, 28, 16, "#2b2932", 3) + p.text(x, y + 4.6, "LLM", 12.5, p.INK, 700) if c.words else "")
        u = p.ease(p.span(c.t, .45, .6))                    # the question goes in on both sides
        out.append(p.packet(x, p.lerp(138, 124, u), p.GOLD, 7, math.sin(math.pi * u)))
    for k, at in enumerate(pieces):                         # the found sentences lie beside the model on the right only
        stage += p.path(f"M{shelf - 21} {at}Q{shelf - 32} {at} {right + 27} {y + (k - 1) * 11}", p.MINT, 1.5, stroke_opacity=.5)
        stage += p.rect(shelf - 20, at - 10, 44, 20, PAPER, 4, stroke=p.MINT, sw=1.5)
        stage += p.text(shelf + 10, at + 4.6, "2일", 13, p.INK) if k == 0 and c.words else p.path(f"M{shelf + 1} {at}h16", p.MINT, 2.8, stroke_opacity=.65)
        stage += tag(c, shelf - 10, at, k + 1, 13)
        for turn in range(2):
            u = p.span(c.t, .5 + .5 * turn + .1 * k, .55)
            out.append(p.packet(p.lerp(shelf - 22, right + 28, u), p.lerp(at, y + (k - 1) * 11, p.ease(u)), p.MINT, 6, math.sin(math.pi * u)))
    opened, wrote, judged, cited = fade(c.t, 1.25), fade(c.t, 2.1, .4), fade(c.t, 3.2, .3), fade(c.t, 2.6, .4)
    waiting = 1 - fade(c.t, 1.95, .2)
    for x, w, tint, says, room in ((14, 122, p.ROSE, "주 3일입니다", 58), (166, 138, p.MINT, "주 2일입니다", 54)):
        inside = p.group(p.typing(w / 2 - 10, 20, c.t * 1.5 % 1, p.INK), opacity=waiting) if waiting > 0 else ""
        if c.words:
            inside += p.group(p.text(room, 23, says, 15.5, p.INK, 700), opacity=wrote)
        else:
            inside += p.words(16, 18, (74,), p.INK if tint == p.MINT else p.ROSE, wrote, 10, 4)
        if tint == p.MINT:                                  # the answer names the sentence it came from
            inside += tag(c, shelf - x - 10, 18, 1, 16, cited)
        out.append(p.bubble(x, 32, w, 36, tint, "left", inside, "#171226", opened))
        out.append(p.verdict(x + w, 33, tint == p.MINT, 10, judged))
    out.append(p.group(p.path(f"M{shelf - 10} 60V80", p.MINT, 2, stroke_dasharray="3 3", round=False)
                       + p.rect(shelf - 22, pieces[0] - 12, 48, 24, "none", 5, stroke=p.INK, sw=2), opacity=cited))
    return stage, "".join(out), front


DIAGRAM = dict(
    id="rag-answer",
    title="RAG의 문서 검색과 답변 생성 과정",
    subtitle="검색 증강 생성(Retrieval-Augmented Generation): 질문과 의미가 비슷한 원문을 검색해 프롬프트에 추가하는 방법",
    page="dark",
    zones=[
        dict(name="사전 준비 (Indexing)", color="violet", cards=[
            dict(id="split", name="문서 분할", term="Chunking", line="문단별로 나눠 조각마다 주제 하나만 포함", scene=split_by_subject),
            dict(id="embed", name="임베딩", term="Embedding", line="텍스트의 의미를 숫자 배열(벡터)로 변환", scene=meaning_becomes_a_place),
            dict(id="store", name="벡터 저장소", term="Vector Store", line="벡터와 원문을 함께 저장", scene=vector_beside_its_text),
        ]),
        dict(name="질문 처리 (Querying)", color="gold", cards=[
            dict(id="search", name="유사도 검색", term="Retrieval", line="질문과 의미가 비슷한 조각을 검색", scene=question_on_the_same_map),
            dict(id="prompt", name="프롬프트 증강", term="Augmentation", line="검색한 원문을 질문 아래에 추가", scene=evidence_joins_the_question),
            dict(id="answer", name="답변 생성", term="Generation", line="원문을 근거로 답변하고 출처를 표시", scene=guess_or_evidence),
        ]),
    ],
    connectors=[
        dict(source="split", target="embed", label="문서 조각", color="grey"),
        dict(source="embed", target="store", label="벡터와 원문", color="violet"),
        dict(source="embed", target="search", label="같은 임베딩 모델", color="violet"),
        dict(source="store", target="search", label="저장된 벡터", color="grey"),
        dict(source="search", target="prompt", label="검색한 원문", color="mint"),
        dict(source="prompt", target="answer", label="프롬프트", color="white"),
    ],
    steps=[
        dict(light="split", say="문서 하나에는 여러 주제가 있습니다. 문단별로 나누면 필요한 부분만 검색할 수 있습니다"),
        dict(light="embed", say="임베딩 모델은 의미가 비슷한 텍스트를 비슷한 벡터로 변환합니다. 단어가 달라도 거리가 가깝습니다"),
        dict(light="store", say="검색에는 벡터를 사용하고 답변에는 원문을 사용하므로, 둘을 함께 저장합니다"),
        dict(light="search", say="질문도 같은 임베딩 모델로 변환해야 저장된 벡터와 거리를 비교할 수 있습니다"),
        dict(light="prompt", say="검색한 조각의 원문을 질문 아래에 추가합니다. LLM은 질문과 원문을 함께 입력받습니다"),
        dict(light="answer", say="LLM은 학습하지 않은 회사 규정도 원문을 근거로 답변하고, 출처를 표시합니다"),
        dict(light="all", say="원문을 읽으면 답변이 맞는지 확인할 수 있습니다. 관계없는 조각을 검색하면 답변도 틀립니다"),
    ],
)
