"""How a robot trained only in simulation can work in the real world, as one picture with two halves.

The left half is computed, the right half is real, and the same policy sits on the seam between them. The ground draws each
half once, and each half comes with the first piece that stands in it; the robots, the policy and the store are open pieces,
each as large as it has to be to show what happens in it. A line goes round: what fails on the right becomes a new condition
on the left.

Two pieces are told twice. The simulations get one more when the real world has shown a condition that was missing; the robot
at work carries its box the first time and slips the second time. Their scenes look at c.round.
"""
import math

from motiondiagram import parts as p
from motiondiagram import scene

PLAN = dict(
    takeaway="조건이 다른 시뮬레이션 여러 개에서 학습한 정책은 실제 환경의 조건에서도 동작하기 때문에, 실제 로봇에 그대로 배포할 수 있다.",
    parts="도메인 랜덤화(Domain Randomization), 강화학습(Reinforcement Learning), 정책 신경망(Policy Network), "
          "현장 배포(Deployment), 실패 기록(Failure Logging)",
    steps="조건이 다른 여러 시뮬레이션 -> 관측값 -> 반복 시도 -> 보상 -> 정책 갱신 -> 가중치 -> 현장 작업 -> 시뮬레이션에 없던 조건에서 실패 -> 센서 로그 -> 그 조건을 추가한 시뮬레이션 -> 다시 학습",
    moves="관측값, 보상, 정책 가중치, 센서 로그, 추가할 조건",
    why="한 가지 조건에서만 학습한 정책은 실제 바닥에서 넘어지고, 여러 조건에서 학습한 정책은 넘어지지 않고 걷는다.",
    limit="시뮬레이션에 없는 조건에서는 실패한다. 그래서 실패를 기록하고 그 조건을 추가해 다시 학습한다.",
    example="물류 창고에서 상자를 옮기는 이족 보행 로봇. 시뮬레이션에 없던 조건은 젖은 바닥이다.",
    facts=[
        "시뮬레이션의 조건을 충분히 다양하게 하면 실제 환경의 조건도 그 범위에 들어간다: Tobin et al., 2017, arXiv:1703.06907",
        "수천 대를 동시에 시뮬레이션해 학습한다: Rudin et al., 2021, arXiv:2109.11978",
        "실제 환경의 기록으로 시뮬레이션의 조건 분포를 수정하고 다시 학습하면 실제 환경에서 성공률이 높아진다: Chebotar et al., 2018, arXiv:1810.05687",
        "예시: 로봇, 시뮬레이션 7개와 추가한 1개, 상자, 젖은 바닥, 센서값 곡선.",
    ],
    form="한 장면. 학습하는 장소와 작업하는 장소의 차이를 보여 주기 위해 시뮬레이션과 실제 환경을 나란히 그리고, 두 곳에서 똑같이 쓰는 정책을 경계에 둔다.",
    page="어두운 발표장의 대형 화면에 표시한다. 어두운 배경.",
)

fade = p.fade
GREY = "#94a3b8"
TOP, FLOOR, LOW, SEAM, END = 108, 640, 712, 612, 1240           # the stage, its floor, and where the two worlds meet
WORLDS = (("#0b2c40", 0), ("#2c2140", -9), ("#10382f", 6), ("#12222e", 0), ("#3a2a14", -5), ("#12304a", 9), ("#1d3a1d", 0), ("#1c1c30", -7))
FREE, RAINS = 3, 4                                              # the place where the missing condition is added; the world with rain


def frames(c):
    """The scenes of the robots are timed in twentieths of a second."""
    return c.t * 20


def puddle(x, y, size=1.0):
    return p.group('<ellipse rx="27" ry="6" fill="%s" fill-opacity=".55"/><ellipse cx="-7" cy="-1.6" rx="8" ry="1.6" fill="#dff5ff" fill-opacity=".7"/>' % p.SKY, x, y, size)


# --- in the computed world -----------------------------------------------------
@scene(seconds=6, still=3.75, backdrop=None, returns="fades", size=(318, 160))
def many_worlds(c):
    """Slope, rain, light and speed differ in every world. Round 2 adds the one that was missing: a wet floor."""
    f, stage, new, w, h = frames(c), "", "", 74, 72
    for i, (tint, tilt) in enumerate(WORLDS):
        x, y = 5 + i % 4 * (w + 4), 6 + i // 4 * (h + 4)
        if i == FREE and not c.round:
            continue
        walked = 46 * f / (24 if i % 3 else 30) + i * 13
        feet, hands, bob = p.walk(walked)
        inside = p.group(p.slope(tilt, walked * .52, gap=46 * .52), 37, 60)
        inside += puddle(37, 63, .9) if i == FREE else ""
        inside += p.robot(37, 60, "sim", feet, hands, .52, lean=4 - tilt * .4, bob=bob, fall=tilt * .5)
        if i == RAINS:
            for k in range(6):
                drop = (k * 17 + f * 80 / 30) % 80 - 4
                inside += p.line([(8 + k * 12, drop), (6 + k * 12, drop + 7)], "#a5e8ff", 1.2, stroke_opacity=.7)
        world = p.window(c, f"world{i}", x, y, w, h, inside, tint, p.ROSE if i == FREE else p.SKY)
        if i == FREE:                                           # what the real world has taught
            new = p.group(world + p.rect(x, y, w, h, "none", 1, stroke=p.ROSE, sw=2.4), opacity=fade(c.t, .5, .5))
        else:
            stage += world
    return stage, new


@scene(seconds=6, still=5.3, backdrop=None, returns="fades", size=(320, 150))
def trial_and_reward(c):
    """The first try hits the block, falls and loses points. The next one steps over it and gains them."""
    f, ground = frames(c), 126
    stage = (p.rect(160, ground - 11, 16, 11, "#3a1a22", stroke=p.ROSE, sw=1.6)
             + p.path(f"M286 {ground}V{ground - 62}", p.INK, 2.4, round=False) + p.path(f"M287 {ground - 61}l22 8l-22 9Z", fill=p.MINT))
    x, fall = 28 + 112 * min(f / 28, 1), p.clamp((f - 28) / 11) ** 2
    feet, hands, bob = p.walk(x)
    hands = [tuple(p.lerp(a, b, p.clamp((f - 28) / 4)) for a, b in zip(hand, to)) for hand, to in zip(hands, [(18, 6), (14, 2)])]
    past = 1 - .66 * fade(f, 50, 8)                             # it stays as a memory of what went wrong
    first = p.robot(x - 4 * fall, ground - 10 * fall, "sim", feet, hands, lean=4 - 4 * fall, fall=-84 * fall, bob=bob * (1 - fall), down=f > 38)
    out = p.group(first, opacity=past) + p.group(p.pill(c, 0, 0, "페널티", p.ROSE, "-"), 168, 19 - 4 * fade(f, 37, 8), .82, opacity=fade(f, 37, 5) * (.3 + .7 * past))
    if f > 56:
        x = 28 + 222 * p.clamp((f - 58) / 42)
        feet, hands, bob = p.walk(x, lift=17, ground=lambda r: 12 if 158 <= x + r + 3 <= 178 else 0)
        if f > 100:
            up = fade(f, 100, 5)
            feet, hands, bob = [(6, 0), (-6, 0)], [(8 + 14 * up, 25 - 46 * up), (-6 - 14 * up, 25 - 46 * up)], -3 * abs(math.sin((f - 100) / 3.2))
        out += p.group(p.robot(x, ground, "sim", feet, hands, lean=3 if f < 100 else 0, bob=bob), opacity=fade(f, 56, 6))
        out += p.group(p.pill(c, 0, 0, "보상", p.MINT, "+"), 250, 19 - 4 * fade(f, 100, 8), .82, opacity=fade(f, 100, 4))
    return stage, out


# --- on the seam ---------------------------------------------------------------
@scene(seconds=3, still=2.6, backdrop=None, size=(262, 172))
def policy_network(c):
    """What the robot senses goes in on the left, what its joints should do comes out on the right. The same in both worlds."""
    layers = [[(46, 48), (46, 87), (46, 126)], [(104, y) for y in (31, 68, 105, 142)], [(160, y) for y in (31, 68, 105, 142)], [(216, 48), (216, 87), (216, 126)]]
    return p.rect(1.5, 1.5, 259, 169, "#1c1533", 60, stroke=p.VIOLET, sw=3) + p.network(layers, c.u)


# --- in the real world -----------------------------------------------------------
NEAR, FAR, WET = 88, 232, 222                                   # the belt, the shelf, and the puddle on the way
HALFWAY = 36                                                    # the moment of its round at which it is on its way with a box


def carries(f, ground):
    """Take a box from the belt, bring it to the shelf, walk back for the next one: 120 twentieths of a second."""
    held, standing = [(26, 14), (24, 16)], [(5, 0), (-6, 0)]
    if f < 14:                                                  # reach for the box, then turn round with it
        k = p.ease(f / 8)
        x, feet, bob, carrying, facing = NEAR, standing, 0, f >= 8, p.lerp(-1, 1, p.ease((f - 8) / 6))
        hands = [(6 + 20 * k, 22 - 8 * k)] * 2 if f < 8 else held
    elif f < 62:
        x, facing, carrying, hands = NEAR + (FAR - NEAR) * (f - 14) / 48, 1, True, held
        feet, _, bob = p.walk(x - NEAR, stride=48)
    elif f < 72:                                                # put it down
        k = p.ease((f - 66) / 6)
        x, facing, carrying, feet, bob, hands = FAR, 1, f < 66, standing, 0, [(26 - 20 * k, 14 + 8 * k)] * 2
    else:
        x, carrying = FAR - (FAR - NEAR) * p.clamp((f - 72) / 46), False
        feet, hands, bob = p.walk(FAR - x, stride=48)
        facing, arrived = p.lerp(1, -1, p.ease((f - 72) / 5)), p.ease((f - 112) / 8)
        feet = [tuple(p.lerp(a, b, arrived) for a, b in zip(foot, end)) for foot, end in zip(feet, standing)]
        hands = [tuple(p.lerp(a, b, arrived) for a, b in zip(hand, (6, 22))) for hand in hands]
    placed = p.group(p.carton(282 + 6 * p.ease((f - 66) / 8), 89), opacity=p.clamp((118 - f) / 14)) if f >= 66 else ""
    waiting = p.carton(46, 87) if f < 8 else p.carton(-16 + 62 * p.ease((f - 84) / 30), 87) if f > 84 else ""
    return placed + waiting + p.robot(x, ground, "real", feet, hands, lean=-2 if carrying else 3, bob=bob, facing=facing, holding=p.carton(0, 0) if carrying else None)


@scene(seconds=6, still=5.4, backdrop=None, returns="fades", size=(320, 150))
def carry_boxes(c):
    """Round 1: it works as it has learned. Round 2: the floor is wet, which no world had, and it slips."""
    ground, belt = 132, 98
    f = (frames(c) + HALFWAY + 12) % 120                        # at the best moment it has done one round and carries the next box
    stage = p.shelf(262, 22) + p.carton(287, 48) + p.carton(275, 120, 22) + p.carton(299, 120, 22)
    ahead = puddle(WET, ground + 6) + p.warning(WET, ground - 24, 20)
    if not c.round:
        stage += p.conveyor(-4, belt, shift=4 * p.ROLLER_TURN * p.ease((f - 84) / 30))
        return stage + carries(f, ground), p.group(ahead, opacity=fade(c.t, 4.6, .4))
    stage += p.conveyor(-4, belt) + ahead
    start, back = NEAR + (FAR - NEAR) * (HALFWAY - 14) / 48, fade(c.t, 5.6, .39)
    u = p.span(c.t, .5, .55)                                    # the slip: the feet run away to the front, the body falls back
    fall, x = u * u, min(start + 60 * c.t, start + 30) + 14 * p.ease(u)
    feet, _, bob = p.walk(x - NEAR, stride=48)
    feet = [tuple(p.lerp(a, b, u) for a, b in zip(foot, to)) for foot, to in zip(feet, ((16, -2), (8, -5)))]
    hands = [tuple(p.lerp(a, b, u) for a, b in zip(hand, to)) for hand, to in zip(((26, 14), (24, 16)), ((20, -8), (12, 6)))]
    robot = p.robot(x, ground - 9 * fall, "real", feet, hands, lean=-2, bob=bob * (1 - u), fall=-82 * fall, holding=p.carton(0, 0) if u <= 0 else None, down=c.t > 1.1)
    if u > 0:
        v = p.span(c.t, .5, .75)
        robot += p.group(p.carton(0, 0), p.lerp(start + 55, 250, v), p.lerp(ground - 52, ground - 10, v * v) - 26 * math.sin(math.pi * v), turn=90 * p.ease(v))
    for k in range(9):                                          # what its sensors felt goes up to the store
        v = p.span(c.t, 1.6 + .36 * k, .9)
        if 0 < v < 1:
            robot += p.packet(WET + 4 + 10 * v * v, ground - 38 - 92 * v, p.ROSE, 5, math.sin(math.pi * v))
    before = carries(HALFWAY, ground)                                # the loop leads back to the moment before
    return stage + (p.group(robot, opacity=1 - back) if back else robot) + (p.group(before, opacity=back) if back else "")


@scene(seconds=5.5, still=4.3, backdrop=None, returns="fades", size=(110, 126))
def record_failures(c):
    """A stretch of sensor values: even while it walks, then the jolt of the fall."""
    values = [(18, 78), (27, 74), (35, 79), (43, 75), (51, 78), (57, 48), (64, 98), (70, 64), (76, 82), (83, 77), (92, 78)]
    out = p.draw_line(values, p.span(c.t, .9, 2.4), p.INK, 2.6)
    return p.cylinder(55, 24, 88, 80, glow=lambda i: .22), out


# --- the two halves ---------------------------------------------------------------
def half(g, name, start, end, drawn):
    """One half of the stage: only the outer corners are round. It lies under the pieces, and they stand on its floor."""
    room = p.rect(40, TOP, END - 40, LOW - TOP, "none", 14, stroke=g.sub, sw=1.4, stroke_opacity=.5)
    clip, corners = g.id(name), g.id(name + "-corners")
    return (f'<clipPath id="{corners}"><rect x="40" y="{TOP}" width="{END - 40}" height="{LOW - TOP}" rx="14"/></clipPath>'
            f'<clipPath id="{clip}"><rect x="{start}" y="{TOP - 1}" width="{end - start}" height="{LOW - TOP + 2}"/></clipPath>'
            f'<g clip-path="url(#{clip})"><g clip-path="url(#{corners})">{drawn}</g>{room}</g>')


def simulation(g):
    high = (LOW - FLOOR) / 34
    out = p.rect(40, TOP, SEAM - 40, LOW - TOP, p.SIM) + p.group(p.grid_floor(126), 40, FLOOR - 126 * high, ((SEAM - 40) / 320, high))
    return half(g, "simulation", 39, SEAM, out) + p.text(64, 137, "시뮬레이션(Simulation)", 20, p.SKY, 700, "start")


def real_world(g):
    out = p.rect(SEAM, TOP, END - SEAM, LOW - TOP, p.ROOM) + p.path(f"M860 {TOP}L720 {FLOOR}H1080L940 {TOP}Z", fill="#e8c49a", fill_opacity=.05)
    out += p.rect(SEAM, FLOOR, END - SEAM, LOW - FLOOR, "#2b231b") + p.path(f"M{SEAM} {FLOOR}H{END}", p.GOLD, 2, round=False, stroke_opacity=.8)
    out += p.path(f"M{SEAM + 1} {TOP}V186M{SEAM + 1} 426V{LOW}", p.INK, 1.6, stroke_dasharray="3 7", stroke_opacity=.55)      # clear of the policy and its name
    return half(g, "real", SEAM, END + 1, out) + p.text(END - 24, 137, "실제 환경(Real World)", 20, p.GOLD, 700, "end")


DIAGRAM = dict(
    id="robot-sim-to-real",
    title="로봇의 Sim-to-Real 학습 과정",
    subtitle="시뮬레이션에서 학습한 정책 신경망을 실제 로봇에 배포하는 방법",
    page="dark",
    canvas=(1280, 796),
    ground=[("randomize", simulation), ("deploy", real_world)],
    cards=[
        dict(id="randomize", name="도메인 랜덤화", term="Domain Randomization", color="sky", shape="open", at=(241, 282), width=356, words=(64, 378),
             still_round="last", scene=many_worlds),
        dict(id="learn", name="강화학습", term="Reinforcement Learning", color="sky", shape="open", at=(302, FLOOR - 51 * 1.6), width=512, words=(64, 436), scene=trial_and_reward),
        dict(id="policy", name="정책 신경망", term="Policy Network", color="violet", shape="open", at=(SEAM + 3, 274), width=262, words="below", scene=policy_network),
        dict(id="deploy", name="현장 배포", term="Deployment", color="green", shape="open", at=(930, FLOOR - 57 * 1.9), width=608, words=(638, 470), scene=carry_boxes),
        dict(id="record", name="실패 기록", term="Failure Logging", color="rose", shape="open", at=(1170, 268), width=106, words="left", scene=record_failures),
    ],
    connectors=[
        dict(source="randomize", target="policy", label="관측값", color="sky", leave=("right", .5), enter=("left", .55)),
        dict(source="learn", target="policy", label="보상", color="mint", leave=("top", .82), enter=("bottom", .14), bend=.12),
        dict(source="policy", target="deploy", label="정책 가중치", color="violet", leave=("right", .72), enter=("top", .43), bend=.22),
        dict(source="deploy", target="record", label="센서 로그", color="rose", dashed=True, leave=(1056, 572), points=[(1070, 480), (1122, 396)], enter=("bottom", .45), smooth=True),
        dict(source="record", target="randomize", label="추가할 조건", color="rose", points=[(1170, 268), (1170, 160), (372, 160), (372, 260)], label_at=(880, 176)),
    ],
    steps=[
        dict(light="randomize", say="경사, 비, 조명이 다른 시뮬레이션을 동시에 실행해 여러 조건의 데이터를 만듭니다"),
        dict(light="learn", say="로봇은 넘어지면 페널티를, 목표에 도달하면 보상을 받고 보상이 높은 동작을 학습합니다"),
        dict(light="policy", say="학습 알고리즘이 보상이 커지도록 가중치를 갱신합니다. 신경망은 센서값으로 관절 각도를 계산합니다"),
        dict(light="deploy", say="학습한 가중치를 실제 로봇에 배포합니다. 여러 조건에서 학습한 로봇은 실제 바닥에서도 걷습니다"),
        dict(light=["deploy", "record"], say="시뮬레이션에 없던 젖은 바닥에서는 로봇이 넘어집니다. 이때의 센서값을 기록합니다"),
        dict(light="randomize", say="기록한 조건을 시뮬레이션에 추가하고, 젖은 바닥에서 걷는 동작을 다시 학습합니다"),
        dict(light="all", badge="loop", say="실제 환경에서 실패한 조건을 시뮬레이션에 추가하면 같은 실패가 줄어듭니다"),
    ],
)
