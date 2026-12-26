"""How a robot trained only in simulation can work in the real world.

Six cards in two zones and a loop back at the end. Every scene is built from
parts, so this file is also the reference for scenes of your own.
"""
import math

from motiondiagram import scene
from motiondiagram import parts as p

PLAN = dict(
    takeaway="조건을 일부러 흔들어 놓고 배운 정책은 현실도 그 조건 가운데 하나로 보기 때문에, 현실로 옮겨도 통한다.",
    parts="도메인 랜덤화(Domain Randomization), 강화학습(Reinforcement Learning), 정책 신경망(Policy Network), "
          "실물 검증(Hardware Test), 현장 배포(Deployment), 실패 데이터 수집(Failure Logging)",
    steps="조건을 바꾼 환경 -> 관측값 -> 시행착오 -> 보상 -> 정책 갱신 -> 가중치 -> 실물 시험 -> 합격 판정 -> 작업 -> 센서 로그 -> 실패 사례 -> 다시 학습",
    moves="관측값, 보상, 정책 가중치, 합격 판정, 센서 로그, 실패 사례",
    why="한 가지 조건에서만 배운 정책은 현실 바닥에서 넘어지고, 조건을 섞어 배운 정책은 버틴다.",
    limit="시뮬레이션이 빠뜨린 조건에서는 실패한다. 그래서 실패를 기록해 다시 학습한다.",
    example="물류 창고에서 상자를 옮기는 두 발 로봇",
    facts=[
        "변화를 충분히 주면 현실이 또 하나의 변형으로 보인다: Tobin et al., 2017, arXiv:1703.06907",
        "수천 대를 동시에 시뮬레이션해 학습한다: Rudin et al., 2021, arXiv:2109.11978",
        "그림 속 로봇, 바닥, 체크리스트는 예시다.",
    ],
    form="두 줄의 카드. 서로 다른 때에 일어나는 두 묶음의 일이 각각 세 단계로 이어진다.",
    page="어두운 화면에 쓴다.",
)


def frames(c):
    """Scenes below were timed in twentieths of a second."""
    return c.t * 20


@scene(seconds=6, still=3.75, backdrop=p.SIM)
def many_worlds(c):
    """Eight worlds at once; slope, rain, light and speed differ in every one."""
    f, out, w, h = frames(c), [], 74, 72
    tints = ["#0b2c40", "#2c2140", "#10382f", "#3a2a14", "#3a1a22", "#12304a", "#1d3a1d", "#1c1c30"]
    slopes = [0, -9, 6, 0, -5, 9, 0, -7]
    for i, (tint, tilt) in enumerate(zip(tints, slopes)):
        walked = 46 * f / (24 if i % 3 else 30) + i * 13
        feet, hands, bob = p.walk(walked)
        ground = p.group(p.slope(tilt, walked * .52, gap=46 * .52), 37, 60)
        someone = p.robot(37, 60, "sim", feet, hands, .52, lean=4 - tilt * .4, bob=bob, fall=tilt * .5)
        rain = ""
        if i == 4:
            for k in range(6):
                y = (k * 17 + f * 80 / 30) % 80 - 4
                rain += p.line([(8 + k * 12, y), (6 + k * 12, y + 7)], "#a5e8ff", 1.2, stroke_opacity=.7)
        out.append(p.window(c, f"world{i}", 6 + (i % 4) * (w + 4), 6 + (i // 4) * (h + 4), w, h, ground + someone + rain, tint, p.SKY))
    return "".join(out)


@scene(seconds=6, still=5.3, backdrop=p.SIM)
def trial_and_reward(c):
    """The first try trips and loses points, the next one steps over and gains them."""
    f, ground = frames(c), 126
    stage = (p.grid_floor(ground) + p.rect(160, ground - 11, 16, 11, "#3a1a22", stroke=p.ROSE, sw=1.6)
             + p.path(f"M286 {ground}V{ground - 62}", c.ink, 2.4, round=False) + p.path(f"M287 {ground - 61}l22 8l-22 9Z", fill=p.MINT))
    if f < 56:
        x = 28 + 118 * min(f / 28, 1)
        feet, hands, bob = p.walk(x)
        fall = p.clamp((f - 28) / 11) ** 2
        hands = [tuple(p.lerp(a, b, p.clamp((f - 28) / 4)) for a, b in zip(hand, to)) for hand, to in zip(hands, [(18, 8 - 14 * fall), (20, 12 - 10 * fall)])]
        settle = -4 * math.sin(p.clamp((f - 39) / 6) * math.pi) if f > 39 else 0
        seen = min(p.clamp(f / 4), p.clamp((55 - f) / 5))
        body = p.robot(x + 8 * fall, ground - 7 * fall, "sim", feet, hands, lean=4, fall=84 * fall + settle, bob=bob, down=f > 38)
        verdict = p.pill(c, 88, 38 - 6 * p.ease((f - 37) / 8), "감점", p.ROSE, "-", p.clamp((f - 37) / 4) * seen) if f > 37 else ""
        return stage + p.group(body, opacity=seen) + verdict
    x = 28 + 222 * p.clamp((f - 58) / 42)
    feet, hands, bob = p.walk(x, lift=17, ground=lambda r: 12 if 158 <= x + r + 3 <= 178 else 0)
    if f > 100:
        up = p.ease((f - 100) / 5)
        feet, hands, bob = [(6, 0), (-6, 0)], [(8 + 14 * up, 25 - 46 * up), (-6 - 14 * up, 25 - 46 * up)], -3 * abs(math.sin((f - 100) / 3.2))
    seen = min(p.clamp((f - 56) / 6), p.clamp((120 - f) / 6))
    body = p.robot(x, ground, "sim", feet, hands, lean=3 if f < 100 else 0, bob=bob)
    verdict = p.pill(c, 190, 36 - 6 * p.ease((f - 100) / 8), "가점", p.MINT, "+", p.clamp((f - 100) / 4) * seen) if f > 100 else ""
    return stage + p.group(body, opacity=seen) + verdict


@scene(seconds=3, still=2.6, backdrop=p.MIND)
def policy_network(c):
    """What the camera sees goes in on the left, a joint angle comes out on the right."""
    layers = [[(104, 50), (104, 80), (104, 110)], [(142, y) for y in (36, 65, 94, 123)],
              [(180, y) for y in (36, 65, 94, 123)], [(217, 50), (217, 80), (217, 110)]]
    head = p.rect(74, 12, 172, 134, "#1c1533", 44, stroke=p.VIOLET, sw=2) + p.path("M160 12V4", p.VIOLET, 3)
    bend = .5 + .5 * c.swing(1, .28)        # down and up again, so that it ends raised
    named = p.text(34, 120, "관측값", 13, c.sub) + p.text(281, 140, "관절 각도", 13, c.sub) if c.words else ""
    return head + p.network(layers, c.u) + p.eye(34, 80, 4 * c.swing()) + p.arm(280, 110, bend) + named


@scene(seconds=6, still=4.6, backdrop=p.ROOM)
def fenced_test(c):
    """The same policy walks a fenced strip while each check is ticked."""
    f, ground = frames(c), 126
    around = p.TAU * (c.u - .23)            # it turns inside the loop, not at its seam
    x, facing = 104 + 44 * math.sin(around), p.clamp(math.cos(around) * 9, -1, 1)
    walked = x - 60 if facing > 0 else 148 - x
    feet, _, bob = p.walk(walked, stride=44, lift=7)
    lean = 5 + 2.5 * math.sin(p.TAU * f / 24)
    checks = [p.clamp((f - 14 - i * 15) / 8) * p.clamp((120 - f) / 6) for i in range(3)]
    return (p.circle(104, 58, 64, p.AMBER, fill_opacity=.07) + p.floor(ground) + p.fence(14) + p.fence(190)
            + p.path("M21 84H190M21 106H190", p.AMBER, 2, round=False, stroke_opacity=.55)
            + p.robot(x, ground, "real", feet, [(17, 14), (15, 18)], lean=lean, bob=bob + 1.5, facing=facing) + p.clipboard(222, 18, checks))


@scene(seconds=6, still=3.4, backdrop=p.ROOM)
def carry_boxes(c):
    """Pick a box from the belt, carry it to the shelf, walk back for the next one."""
    f, ground, near, far = frames(c), 132, 88, 232
    held = [(26, 14), (24, 16)]
    standing = [(5, 0), (-6, 0)]
    if f < 14:                          # reach for the box, then turn round with it
        k = p.ease(f / 8)
        x, feet, bob, carrying = near, standing, 0, f >= 8
        hands = [(6 + 20 * k, 22 - 8 * k)] * 2 if f < 8 else held
        facing = p.lerp(-1, 1, p.ease((f - 8) / 6))
    elif f < 62:
        x, facing, carrying = near + (far - near) * (f - 14) / 48, 1, True
        feet, _, bob = p.walk(x - near, stride=48)
        hands = held
    elif f < 72:                        # put it down
        k = p.ease((f - 66) / 6)
        x, facing, carrying, feet, bob = far, 1, f < 66, standing, 0
        hands = [(26 - 20 * k, 14 + 8 * k)] * 2
    else:
        k = p.clamp((f - 72) / 46)
        x, carrying = far - (far - near) * k, False
        feet, hands, bob = p.walk(far - x, stride=48)
        facing, arrived = p.lerp(1, -1, p.ease((f - 72) / 5)), p.ease((f - 112) / 8)
        feet = [tuple(p.lerp(a, b, arrived) for a, b in zip(foot, end)) for foot, end in zip(feet, standing)]
        hands = [tuple(p.lerp(a, b, arrived) for a, b in zip(hand, (6, 22))) for hand in hands]
    light = p.path("M150 0L90 132H250L190 0Z", fill="#e8c49a", fill_opacity=.06)
    stage = light + p.floor(ground) + p.conveyor(-4, 98, shift=4 * p.ROLLER_TURN * p.ease((f - 84) / 30)) + p.shelf(262, 22)
    stage += p.carton(287, 48) + p.carton(275, 120, 22) + p.carton(299, 120, 22)
    placed = p.group(p.carton(282 + 6 * p.ease((f - 66) / 8), 89), opacity=p.clamp((118 - f) / 14)) if f >= 66 else ""
    waiting = p.carton(46, 87) if f < 8 else p.carton(-16 + 62 * p.ease((f - 84) / 30), 87) if f > 84 else ""
    someone = p.robot(x, ground, "real", feet, hands, lean=-2 if carrying else 3, bob=bob, facing=facing, holding=p.carton(0, 0) if carrying else None)
    return stage + placed + waiting + someone


@scene(seconds=3, still=2.6, backdrop=p.ROOM)
def record_failures(c):
    """A puddle nobody simulated: the sensor sweeps it and the readings go into the store."""
    ground, sway = 132, c.swing(1, .47)
    puddle = (f'<ellipse cx="164" cy="{ground + 9}" rx="36" ry="7" fill="{p.SKY}" fill-opacity=".55"/>'
              f'<ellipse cx="156" cy="{ground + 7}" rx="11" ry="2" fill="#dff5ff" fill-opacity=".7"/>')
    sight = p.beam(68, ground - 85, (136 + 16 * sway, ground + 8), (190 + 10 * sway, ground + 4), aim=(163 + 13 * sway, ground + 6))
    robot = p.robot(54, ground, "real", [(7, 0), (-7, 0)], [(15, 17), (-2, 27)], lean=7, nod=17 + 4 * sway, bob=.8 * sway)
    readings = ""
    for k in range(6):
        u = c.turn(1, k / 6)
        readings += p.packet(184 + 66 * u, 84 - 99.2 * u * (1 - u) - 6 * u, p.ROSE, 8, math.sin(math.pi * u))
    store = p.cylinder(274, 52, glow=lambda i: .35 + .5 * max(0, math.sin(p.TAU * (c.u - i * .2))))
    return p.floor(ground) + puddle + sight + robot + p.warning(163, ground - 45) + readings + store


DIAGRAM = dict(
    id="robot-sim-to-real",
    title="로봇은 가상에서 배워 현실에서 일한다",
    subtitle="Sim-to-Real: 시뮬레이션에서 학습한 정책을 실물 로봇으로 옮기는 방법",
    zones=[
        dict(name="가상 세계 (Simulation)", color="sky", cards=[
            dict(id="randomize", name="도메인 랜덤화", term="Domain Randomization", line="지형·조명·날씨를 매번 바꿔서 연다", scene=many_worlds),
            dict(id="learn", name="강화학습", term="Reinforcement Learning", line="넘어지면 감점, 성공하면 가점을 받는다", scene=trial_and_reward),
            dict(id="policy", name="정책 신경망", term="Policy Network", color="violet", line="센서값을 받아 관절 각도를 내보낸다", scene=policy_network),
        ]),
        dict(name="현실 세계 (Real World)", color="gold", cards=[
            dict(id="test", name="실물 검증", term="Hardware Test", color="amber", line="펜스 안에서 같은 정책을 돌려 본다", scene=fenced_test),
            dict(id="deploy", name="현장 배포", term="Deployment", color="green", line="합격한 정책으로 진짜 상자를 옮긴다", scene=carry_boxes),
            dict(id="record", name="실패 데이터 수집", term="Failure Logging", color="rose", line="낯선 상황과 실수를 기록한다", scene=record_failures),
        ]),
    ],
    connectors=[
        dict(source="randomize", target="learn", label="관측값"),
        dict(source="learn", target="policy", label="보상"),
        dict(source="policy", target="test", label="정책 가중치", color="sky"),
        dict(source="policy", target="deploy", label="같은 가중치", color="violet"),
        dict(source="test", target="deploy", label="합격 판정", color="mint"),
        dict(source="deploy", target="record", label="센서 로그"),
        dict(source="record", target="policy", label="실패 사례", color="rose"),
    ],
    steps=[
        dict(light="randomize", say="조건을 매번 바꾸면, 한 조건에만 맞는 요령은 통하지 않아요"),
        dict(light="learn", say="넘어지면 감점, 성공하면 가점이라서 점수가 높은 동작만 남아요"),
        dict(light="policy", say="보상이 신경망을 고쳐서, 센서값에 맞는 관절 각도가 나와요"),
        dict(light="test", say="조건을 섞어 배웠으니, 현실도 그중 하나로 보고 버텨요"),
        dict(light="deploy", say="시험을 통과한 가중치만 옮겨서, 현장에서 처음 넘어질 일을 줄여요"),
        dict(light="record", say="시뮬레이션이 빠뜨린 조건에서는 실패해요. 그 순간을 기록해요"),
        dict(light="all", seconds=6, say="실패 사례로 정책을 다시 학습하면, 같은 실패가 줄어요"),
    ],
)
