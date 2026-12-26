"""How a robot arm grasps a box that a camera has located, as one picture of the workplace.

The takeaway turns on where things stand: the camera measures the box from its own place, the arm needs it from its base.
So camera, box and arm stand in one picture, all to the same scale (600 px to the metre), and the change of reference is drawn
as lengths right below them. The flow runs clockwise round the arm: camera, image, lengths, joint angles, arm.

The picture goes into a white document, whose text column is narrow, so the canvas is 960 wide.

canvas 960 x 880, page light            title down to y 92, caption bar from y 812
table top y 680, base axis x 180, box x 492, camera axis x 564, stored place x 384
view      open 424 x 586   at 564,401   words 348,112         step 2, 7      number 2
arm       open 808 x 374   at 480,531   words 232,626         step 1, 6      number 1, last round stays
detect    open 266 x 200   at 787,282   words 690,396         step 3, 7      number 3
transform open 446 x 100   at 373,746   words 612,722         step 4, 7      number 4
solve     open 250 x 140   at 165,267   words 40,112          step 5         number 5
arm -> view            from the wrist up to the camera        step 2    촬영 신호
view -> detect         level at y 142, down at x 787          step 3    RGB-D 영상
detect -> transform    down at x 898, below the table         step 4    카메라 기준 위치
transform -> solve     round the left end of the table, x 56  step 5    로봇 기준 위치
solve -> arm           down at x 100, into the base           step 6    관절 각도

Two parts are told twice with another content. The arm goes to its stored place first and misses the box, then it goes to the
measured place. Camera, image and lengths come back once more to show the limit: the camera has been moved, the stored distance
has not. Their scenes look at c.round.

Colours: sky what the camera measures, violet the stored calibration value, mint the place seen from the robot, gold the arm
and its joint angles, rose what is wrong.
"""
import math

from motiondiagram import parts as p
from motiondiagram import scene

PLAN = dict(
    takeaway="카메라가 측정한 위치를 로봇 기준 위치로 변환하고 그 위치에 맞는 관절 각도를 계산하기 때문에, 상자가 옮겨져도 로봇 팔이 집을 수 있다.",
    parts="로봇 팔(Robot Arm), 영상 촬영(RGB-D Camera), 물체 검출(Object Detection), 좌표 변환(Coordinate Transformation), 역기구학(Inverse Kinematics)",
    steps="저장된 위치로 이동 -> 옮겨진 상자를 놓침 / 촬영 신호 -> 컬러와 깊이 촬영 -> RGB-D 영상 / RGB-D 영상 -> 상자 검출, 픽셀 좌표와 깊이로 위치 계산 -> 카메라 기준 위치 / "
          "카메라 기준 위치 + 캘리브레이션 값 -> 기준 변경 -> 로봇 기준 위치 / 로봇 기준 위치 -> 역기구학 계산 -> 관절 각도 / 관절 각도 -> 이동, 그리퍼 닫기 -> 집은 상자",
    moves="촬영 신호, RGB-D 영상, 카메라 기준 위치, 로봇 기준 위치, 관절 각도",
    why="저장된 위치로만 움직이는 로봇 팔은 옮겨진 상자를 집지 못하고, 카메라가 측정한 위치로 움직이는 같은 로봇 팔은 그 상자를 집는다.",
    limit="카메라가 움직이면 캘리브레이션 값이 실제 거리와 달라져 계산한 위치에 오차가 생긴다. 이때는 캘리브레이션을 다시 한다.",
    example="작업대에 놓이는 위치가 매번 다른 상자를 집는 로봇 팔. 카메라는 작업대 위에 고정되어 있다.",
    facts=[
        "로봇이 물체를 집으려면 물체의 좌표를 카메라 좌표계에서 로봇 베이스 좌표계로 변환해야 한다. 카메라와 로봇 베이스의 관계는 핸드-아이 캘리브레이션으로 구한 고정값이다: "
        "Zivid Knowledge Base, Hand-Eye Calibration Problem",
        "카메라를 떼었다가 다시 설치하면 핸드-아이 캘리브레이션을 다시 한다: Zivid Knowledge Base, Hand-Eye Calibration, Cautions and Recommendations",
        "픽셀 좌표와 미터 단위 깊이로 카메라 기준 3차원 위치를 계산한다: Intel RealSense SDK, Projection in RealSense SDK 2.0",
        "물체 검출 모델은 물체의 경계 상자, 종류, 신뢰도를 출력한다: Ultralytics Docs, Object Detection",
        "역기구학은 말단 장치의 목표 위치와 자세에 맞는 관절값을 구한다: Lynch and Park, Modern Robotics, Inverse Kinematics of Open Chains",
        "그리퍼는 설정한 최대 힘에 도달해 더 움직이지 않으면 정지한 것으로 보고한다: ROS control_msgs, GripperCommand",
        "예시: 거리 0.64 m, 0.12 m, 0.52 m, 깊이 0.80 m(초점거리 900픽셀에서 135픽셀이 0.12 m). 카메라가 0.04 m 움직인 뒤에는 0.08 m, 0.56 m.",
        "예시: 관절 각도 42°, 100°, 128°. 그림에 그린 로봇 팔의 길이로 계산한 값이다.",
    ],
    form="한 장면. 카메라, 상자, 로봇 팔이 어디에 있고 서로 얼마나 떨어져 있는지가 핵심이므로 작업대를 실제 비율로 그리고, 좌표 변환은 그 바로 아래에 길이로 표시한다.",
    page="흰 배경 문서에 넣는다. 밝은 배경(light). 문서의 본문 폭이 좁으므로 폭을 960으로 한다.",
)

fade, span, ease, lerp = p.fade, p.span, p.ease, p.lerp

# --- the workplace, in metres from the base of the arm -------------------------
S, BASE, TABLE = 600, 180, 680                                  # pixels to the metre, axis of the base, top of the table
SHOULDER, UPPER, FORE, HAND = .16, .36, .32, .18                # height of the shoulder, two links, wrist to finger tip
BOX_W, BOX_H, OPEN = .08, .06, .12                              # the box, and how far the gripper opens
STORED, BOX, CAMERA, CAN, HIGH = .34, .52, .64, .80, .86        # where things stand; height of the lens
MOVED = .60                                                     # where the camera stands after somebody has moved it
FOCUS, DEEP = 900, .80                                          # focal length in pixels, depth of the top of the box
HOME = (.37, .32)                                               # the finger tips at rest, outside of the view
IRON, STEEL, SHADE = "#4c4238", "#94a3b8", "#5c5146"
BODY, BACK = p.LOOKS["real"]["body"], p.LOOKS["real"]["back"]


def there(x, z=0.0):
    """Metres to pixels of the canvas."""
    return BASE + S * x, TABLE - S * z


def number(metres):
    return f"{metres:.2f}"


def arrow(x, y, turn, tint, size=1.0):
    """The head of an arrow whose tip is at x, y."""
    return p.group(p.path("M0 0L-10 -5L-10 5Z", fill=tint), x, y, size, turn)


# --- the arm: the same one in the workplace and in the calculation --------------
def joints(x, z):
    """Shoulder, elbow and wrist for finger tips at x, z with the hand pointing down, in metres."""
    ex, ez, wx, wz = p.reach(0, SHOULDER, x, z + HAND, UPPER, FORE, 1)
    return (0, SHOULDER), (ex, ez), (wx, wz)


def angles(x, z):
    """What the controller sends: degrees at the shoulder, inside the elbow, inside the wrist."""
    (sx, sz), (ex, ez), (wx, wz) = joints(x, z)
    upper, fore = math.atan2(ez - sz, ex - sx), math.atan2(wz - ez, wx - ex)
    return math.degrees(upper), 180 - math.degrees(upper - fore), 90 - math.degrees(fore)


def gripper(x, y, gap, press=0.0):
    """Palm and two fingers hanging from the wrist at x, y. gap: pixels between the fingers."""
    out = p.rect(x - 10, y + 4, 20, 34, BACK, 3, stroke=SHADE, sw=1.4) + p.rect(x - 45, y + 36, 90, 17, BODY, 5, stroke=SHADE, sw=1.4)
    for side in (-1, 1):
        inner = x + side * gap / 2
        out += p.rect(inner if side > 0 else inner - 10, y + 50, 10, 58, BACK, 2, stroke=SHADE, sw=1.4)
        if press > 0:                                           # the force on the box
            tip = inner + side * 15
            out += p.path(f"M{tip + side * (10 + 14 * press):.2f} {y + 92:.2f}H{tip + side * 8:.2f}", p.MINT, 4, round=False) + arrow(tip, y + 92, 180 if side > 0 else 0, p.MINT, 1.1)
    return out


def robot_arm(x, z, gap, press=0.0, holding=""):
    (sx, sy), (ex, ey), (wx, wy) = (there(*joint) for joint in joints(x, z))
    out = p.limb([(sx, sy), (ex, ey)], BODY, 30) + p.limb([(ex, ey), (wx, wy)], BODY, 23)
    for jx, jy, r in ((sx, sy, 24), (ex, ey, 18), (wx, wy, 14)):
        out += p.circle(jx, jy, r, BODY, stroke=SHADE, sw=1.4) + p.circle(jx, jy, r * .42, p.GOLD)
    return holding + gripper(wx, wy, gap, press) + out


def base():
    return (p.path("M152 664L159 586H201L208 664Z", SHADE, 1.4, BACK) + p.rect(135, 661, 90, 19, BACK, 4, stroke=SHADE, sw=1.4))


def carton(x, z=0.0):
    """The box; x: its middle, z: how high it is lifted."""
    cx, cy = there(x, z + BOX_H / 2)
    return p.carton(cx, cy, BOX_W * S, BOX_H * S)


def can():
    x, y = there(CAN)
    return p.rect(x - 18, y - 54, 36, 54, "#33454f", 4, stroke=STEEL, sw=1.6) + p.path(f"M{x - 18} {y - 44}h36M{x - 18} {y - 11}h36", STEEL, 1.6, round=False)


def outline(x, tint):
    """Where a box was, or was expected."""
    cx, cy = there(x)
    return p.rect(cx - 24, cy - 37, 48, 36, "none", 2, stroke=tint, sw=2, stroke_dasharray="5 4")


ARM = (76, 344, 808, 374)                                       # left, top, width, height on the canvas


@scene(seconds=7, still=3.8, backdrop=None, returns="fades", size=ARM[2:])
def goes_and_grasps(c):
    """Round 1: down to the stored place, where the box no longer is. Round 2: to the measured place; it closes, lifts, comes home."""
    measured = c.round > 0
    target = BOX if measured else STORED
    down = ease(span(c.t, .2, 1.1)) * (1 - ease(span(c.t, 2.3 if measured else 2.0, 1.1)))
    if measured:                                                # for its own endless file: it puts the box back
        down += ease(span(c.t, 4.4, 1.0)) * (1 - ease(span(c.t, 5.9, 1.0)))
    across, deep = ease(down * 1.25), ease((down - .1) / .9)
    x, z = lerp(HOME[0], target, across), lerp(HOME[1], .02, deep)
    closed = BOX_W * S if measured else 2
    shut = ease(span(c.t, 1.35, .45)) * (1 - (ease(span(c.t, 5.5, .35)) if measured else ease(span(c.t, 2.4, .6))))
    holds = measured and 1.8 <= c.t < 5.5
    press = ease(span(c.t, 1.8, .4)) * (1 - ease(span(c.t, 5.3, .2))) if measured else 0
    stage = p.rect(80, TABLE, 800, 14, IRON, 3, stroke=SHADE, sw=1) + can() + outline(STORED, p.ROSE)
    if measured:                                                # the line to the camera starts where the arm waits
        stage += p.circle(*there(HOME[0], HOME[1] + HAND), 19, stroke=p.GOLD, sw=1.6, stroke_dasharray="4 4")
    if c.words:
        stage += p.text(there(STORED)[0], TABLE + 30, "저장된 위치", 15, p.ROSE, 600)
    missed = p.verdict(there(STORED)[0], TABLE - 19, False, 10)
    if holds:
        stage += outline(BOX, "#b98350")
    box = carton(x if holds else BOX, z - .02 if holds else 0)
    stage += base() + robot_arm(x, z, lerp(OPEN * S, closed, shut), press, box)
    if measured:
        stage += missed
        out = p.verdict(there(x)[0] + 60, there(0, z)[1] - 66, True, 10, fade(c.t, 2.2, .25) * (1 - fade(c.t, 5.2, .2)))
        return p.group(stage + out, -ARM[0], -ARM[1]), ""
    return p.group(stage, -ARM[0], -ARM[1]), p.group(p.group(missed, opacity=fade(c.t, 1.8, .25)), -ARM[0], -ARM[1])


# --- the camera and what it sees -------------------------------------------------
VIEW = (352, 108, 424, 586)                                    # wide enough for the view of the moved camera
HITS = [(x, 0) for x in (.405, .445)] + [(x, BOX_H) for x in (.497, .543)] + [(x, 0) for x in (.59, .64, .69, .74)] + [(x, .09) for x in (.786, .814)] + [(x, 0) for x in (.875, .92)]


def camera(x):
    y = there(0, HIGH)[1]
    return (p.rect(x - 26, y - 32, 52, 25, "#26303a", 6, stroke=p.SKY, sw=2) + p.rect(x - 10, y - 8, 20, 9, "#26303a", 2, stroke=p.SKY, sw=1.6)
            + p.circle(x + 15, y - 20, 3, p.SKY) + p.rect(x - 16, y - 23, 20, 6, p.SKY, 2, fill_opacity=.45))


@scene(seconds=5, still=3.4, backdrop=None, returns="fades", size=VIEW[2:])
def measures_colour_and_depth(c):
    """The view opens, then ray after ray finds how far the surface is: shorter on the box and on the can."""
    moved = c.round > 0
    slide = ease(span(c.t, .2, .6)) if moved else 0
    slide *= 1 - ease(span(c.t, 4.6, .39))
    at = lerp(CAMERA, MOVED, slide)
    x, y = there(at, HIGH)
    rail = p.rect(504, 109, 88, 6, IRON, 2, stroke=SHADE, sw=1) + p.rect(x - 4, 113, 8, 20, IRON, 0, stroke=SHADE, sw=1)
    start, out = .9 if moved else .4, []
    half = 320 / FOCUS
    grown = ease(span(c.t, start, .7))
    low = lerp(y, TABLE, grown)
    seen = p.points([(x - 6, y), (x + 6, y), (x + (low - y) * half, low), (x - (low - y) * half, low)]) + "Z"
    for left, wide, high in ((BOX - BOX_W / 2, BOX_W, BOX_H), (CAN - .03, .06, .09)):                     # the view ends on the box and on the can
        px, py = there(left, high)
        seen += f"M{px:.2f} {py:.2f}h{wide * S:.2f}V{low:.2f}h{-wide * S:.2f}Z" if low > py else ""
    out.append(p.path(seen, fill=p.SKY, fill_opacity=.13, fill_rule="evenodd"))
    if moved:                                                   # the next box has come
        out.append(carton(BOX))
    for k, (hx, hz) in enumerate(HITS):                         # places the lens can see, on the table, the box and the can
        lean, u = (hx - at) / (HIGH - hz), ease(span(c.t, start + .6 + .1 * k, .3))
        if u > 0 and abs(lean) < half * .97:
            fx, fy = there(hx, hz)
            out.append(p.line([(x + 4 * lean, y + 4), (lerp(x, fx, u), lerp(y, fy - 5, u))], p.SKY, 1.3, stroke_opacity=.5))
            out.append(p.circle(fx, fy - 5, 3.2, p.SKY, fill_opacity=round(p.clamp(u * 3 - 2), 3)))
    pale = p.group(p.rect(364, TABLE, 400, 14, IRON, 3, stroke=SHADE, sw=1) + carton(BOX) + can(), opacity=.26)    # for its own file: in the whole picture the real ones lie on top
    return p.group(pale, -VIEW[0], -VIEW[1]), p.group("".join(out), -VIEW[0], -VIEW[1]), p.group(rail + camera(x), -VIEW[0], -VIEW[1])


SHOT = (266, 200)                                               # the image of 640 by 480 pixels, made smaller
TINY = SHOT[0] / 640


@scene(seconds=5.5, still=3.7, backdrop=None, returns="fades", size=SHOT)
def finds_the_box(c):
    """The table from above. Frames are tried, one stays on the box; then its distance from the middle of the image is worked out."""
    apart = (MOVED if c.round else CAMERA) - BOX
    scale = FOCUS / DEEP * TINY                                 # pixels of the image to the metre, on this small copy
    mx, my = SHOT[0] / 2, SHOT[1] / 2 + 6
    bx, side = mx - apart * scale, BOX_W * scale
    cx = mx + (CAN - (MOVED if c.round else CAMERA)) * scale
    stage = p.rect(1, 1, SHOT[0] - 2, SHOT[1] - 2, "#2b231b", 7, stroke=p.SKY, sw=2)
    stage += p.carton(bx, my, side, side * .86) + p.circle(cx, my + 34, 13, "#33454f", stroke=STEEL, sw=1.6) + p.circle(cx, my + 34, 8.5, stroke=STEEL, sw=1.2)
    out = []
    for k, (dx, dy, w, h) in enumerate(((-40, -34, 50, 40), (34, 16, 60, 44), (-16, 14, 56, 48), (14, -30, 44, 60), (-8, -10, 60, 40), (6, 6, 44, 44))):
        near = bx if k % 2 == 0 else cx
        fy = my if k % 2 == 0 else my + 34
        x, y = p.clamp(near + dx * .5 - w / 2, 6, SHOT[0] - w - 6), p.clamp(fy + dy * .5 - h / 2, 6, SHOT[1] - h - 6)
        out.append(p.rect(x, y, w, h, "none", 2, stroke=p.SKY, sw=1.3, stroke_opacity=round(.8 * p.between(c.t, .4 + .14 * k, 1.55, .15), 3)))
    held = fade(c.t, 1.5, .3)
    grow = 14 * (1 - held)
    frame = p.rect(bx - side / 2 - 5 - grow, my - side * .43 - 5 - grow, side + 10 + 2 * grow, side * .86 + 10 + 2 * grow, "none", 3, stroke=p.SKY, sw=3)
    if c.words:
        frame += p.text(mx - 64, my - side * .43 - 13, f"상자, 깊이 {number(DEEP)} m", 15, p.SKY, 700)
    out.append(p.group(frame, opacity=held))
    seen = fade(c.t, 2.1, .25)
    if seen > 0:                                                # middle of the image, middle of the box, and the way between them
        out.append(p.group(p.path(f"M{mx} {my - 54}V{my + 48}", p.INK, 1.5, stroke_dasharray="4 4", round=False), opacity=seen))
        out.append(p.draw_line([(mx, my + 40), (bx, my + 40)], span(c.t, 2.4, .4), p.SKY, 3.2) + p.circle(bx, my, 4, p.INK, fill_opacity=seen))
        out.append(p.path(f"M{bx} {my + 4}V{my + 46}", p.SKY, 1.5, stroke_dasharray="3 3", round=False, stroke_opacity=seen))
    if c.words:
        out.append(p.group(p.text(mx, my - 62, "영상 중심", 14, p.INK), opacity=seen))
        out.append(p.group(p.text((bx + mx) / 2, my + 63, f"{number(apart)} m", 16, p.SKY, 700), opacity=fade(c.t, 2.8, .3)))
    return stage, "".join(out)


# --- the change of reference, as lengths ------------------------------------------
ROWS = (150, 696, 446, 100)


@scene(seconds=6, still=3.9, backdrop=None, returns="fades", size=ROWS[2:])
def from_camera_to_robot(c):
    """The stored distance between robot and camera, less what the camera measured, is the distance between robot and box."""
    stands = MOVED if c.round else CAMERA
    apart = stands - BOX
    result = CAMERA - apart                                     # the stored value is used, wherever the camera really is
    x0, xb, xc, xs, xr = (there(v)[0] for v in (0, BOX, stands, CAMERA, result))
    upper, lower = 748, 784
    ends = (x0, lower + 6), (xb, upper + 5), (xc, upper + 5 if c.round else lower + 6)
    stage = "".join(p.path(f"M{x} 716V{low}", p.SUB, 1.2, stroke_dasharray="3 3", round=False, stroke_opacity=.8) for x, low in ends)
    if c.words:
        stage += p.text(x0, 710, "로봇", 14, p.SUB, 600) + p.text(xb - 6, 710, "상자", 14, p.SUB, 600) + p.text(xc + 2, 710, "카메라", 14, p.SUB, 600)
    out = [p.draw_line([(xs, upper), (xr, upper)], ease(span(c.t, .3, .6)), p.SKY, 4.5)]
    out.append(p.draw_line([(x0, lower), (xs, lower)], ease(span(c.t, 1.1, .8)), p.VIOLET, 4.5))
    out.append(p.draw_line([(x0, upper), (xr, upper)], ease(span(c.t, 2.2, .8)), p.MINT, 4.5))
    if c.words:
        beside = (xc + 6, "start") if c.round else ((xs + xr) / 2, "middle")                              # not across the dashed line of the moved camera
        out.append(p.group(p.text(beside[0], upper - 9, f"{number(apart)} m", 15, p.SKY, 700, beside[1]), opacity=fade(c.t, .6, .3)))
        out.append(p.group(p.text((x0 + xs) / 2 - 30, lower - 9, f"캘리브레이션 값 {number(CAMERA)} m", 15, p.VIOLET, 700), opacity=fade(c.t, 1.6, .3)))
        out.append(p.group(p.text((x0 + xr) / 2 - 16, upper - 9, f"{number(CAMERA)} − {number(apart)} = {number(result)} m", 16, p.MINT, 700), opacity=fade(c.t, 2.8, .3)))
    if c.round:
        wrong = p.line([(xb, upper), (xr, upper)], p.ROSE, 6)
        if c.words:
            wrong += p.text((xb + xr) / 2, upper + 20, f"오차 {number(result - BOX)} m", 15, p.ROSE, 700)
        out.append(p.group(wrong, opacity=fade(c.t, 3.2, .3)))
    return p.group(stage, -ROWS[0], -ROWS[1]), p.group("".join(out), -ROWS[0], -ROWS[1])


# --- the joint angles ---------------------------------------------------------------
@scene(seconds=5, still=3.5, backdrop=None, returns="fades", size=(250, 140))
def finds_the_angles(c):
    """The place is given. The arm is computed joint by joint until its finger tips are there."""
    k, x0, y0 = 220, 40, 126
    to = lambda x, z: (x0 + k * x, y0 - k * z)
    u = ease(span(c.t, .9, 1.2))
    tip = lerp(HOME[0], BOX, u), lerp(HOME[1], .02, u)
    a, b, w = (to(*joint) for joint in joints(*tip))
    end = to(*tip)
    stage = p.rect(1, 1, 248, 138, "#1d1710", 8, stroke=p.GOLD, sw=2)
    stage += p.path(f"M12 {y0}H238", p.SUB, 1.4, round=False, stroke_opacity=.6)
    goal = to(BOX, 0)
    given = p.draw_line([(x0, y0), (goal[0], y0)], ease(span(c.t, .2, .5)), p.MINT, 4.5) + p.group(p.ring(goal[0], y0 - 5, 9, p.MINT, 1, 2.6), opacity=fade(c.t, .5, .2))
    if c.words:
        given += p.group(p.text(goal[0] + 16, y0 + 5 - 9, f"{number(BOX)} m", 15, p.MINT, 700, "start"), opacity=fade(c.t, .6, .2))
    arm = p.rect(x0 - 13, y0 - 9, 26, 9, BACK, 2, stroke=SHADE, sw=1) + p.line([(x0, y0 - 9), a], SHADE, 9)
    arm += p.line([a, b], SHADE, 11) + p.line([b, w], SHADE, 9) + p.line([w, end], SHADE, 7) + p.line([a, b], BODY, 8) + p.line([b, w], BODY, 6) + p.line([w, end], BODY, 4)
    arm += "".join(p.circle(x, y, r, p.GOLD) for (x, y), r in ((a, 6), (b, 5), (w, 4.5)))
    found, out = fade(c.t, 2.1, .3), ""
    if found > 0:
        one, two, three = angles(BOX, .02)
        lean = math.degrees(math.atan2(w[1] - b[1], w[0] - b[0]))                                    # the forearm, downwards
        back = math.degrees(math.atan2(a[1] - b[1], a[0] - b[0]))
        out += p.line(p.arc(a[0], a[1], 25, 25, -one, 0), p.GOLD, 2.6) + p.path(f"M{a[0] + 8:.2f} {a[1]:.2f}h21", p.GOLD, 1.4, stroke_dasharray="3 3", round=False)
        out += p.line(p.arc(b[0], b[1], 15, 15, lean, back), p.GOLD, 2.6)
        out += p.line(p.arc(w[0], w[1], 15, 15, 90, 180 + lean), p.GOLD, 2.6)
        if c.words:
            out += p.text(a[0] + 32, a[1] - 3, f"{one:.0f}°", 15, p.GOLD, 700, "start") + p.text(b[0] + 2, b[1] + 32, f"{two:.0f}°", 15, p.GOLD, 700)
            out += p.text(w[0] - 21, w[1] + 20, f"{three:.0f}°", 15, p.GOLD, 700, "end")
        out = p.group(out, opacity=found)
    return stage, given + arm + out


DIAGRAM = dict(
    id="robot-arm-grasping",
    title="로봇 팔의 카메라 기반 물체 파지 과정",
    subtitle="카메라 기준 위치를 로봇 기준 위치로 변환해 물체를 집는 방법(Vision-Based Grasping)",
    page="light",
    canvas=(960, 880),
    cards=[
        dict(id="view", name="영상 촬영", term="RGB-D Camera", line="컬러와 깊이를 함께 촬영", color="sky", shape="open", at=(564, 401), width=424, words=(348, 112),
             scene=measures_colour_and_depth),
        dict(id="arm", name="로봇 팔", term="Robot Arm", color="gold", shape="open", at=(480, 531), width=808, words=(232, 626), still_round="last", scene=goes_and_grasps),
        dict(id="detect", name="물체 검출", term="Object Detection", line="영상에서 상자의 위치를 검출", color="sky", shape="open", at=(787, 282), width=266, words=(690, 396),
             scene=finds_the_box),
        dict(id="transform", name="좌표 변환", term="Coordinate Transformation", line="카메라 기준 위치를 로봇 기준 위치로 변환", color="mint", shape="open", at=(373, 746), width=446,
             words=(612, 722), scene=from_camera_to_robot),
        dict(id="solve", name="역기구학", term="Inverse Kinematics", line="위치에 맞는 관절 각도 계산", color="gold", shape="open", at=(165, 267), width=250, words=(40, 112),
             scene=finds_the_angles),
    ],
    connectors=[
        dict(source="arm", target="view", label="촬영 신호", color="gold", leave=(414, 360), enter=(523, 175), label_at=(432, 262)),
        dict(source="view", target="detect", label="RGB-D 영상", color="sky", leave=(596, 142), enter="top", points=[(787, 142)], label_at=(692, 126)),
        dict(source="detect", target="transform", label="카메라 기준 위치", color="sky", leave=(898, 389), points=[(898, 706)], enter=(590, 706), label_at=(832, 560)),
        dict(source="transform", target="solve", label="로봇 기준 위치", color="mint", leave=(172, 748), points=[(56, 748)], enter=(56, 344), label_at=(112, 730)),
        dict(source="solve", target="arm", label="관절 각도", color="gold", leave=(100, 344), points=[(100, 616)], enter=(152, 616), label_at=(140, 362)),
    ],
    steps=[
        dict(light="arm", say="저장된 위치로만 움직이는 로봇 팔은 옮겨진 상자를 집지 못합니다"),
        dict(light="view", say="RGB-D 카메라가 작업대를 촬영해 컬러와 깊이 영상을 출력합니다"),
        dict(light="detect", say="프로그램이 상자를 검출하고, 깊이로 카메라 기준 위치를 계산합니다"),
        dict(light="transform", say="로봇 팔은 베이스 기준으로 움직이므로, 프로그램이 위치를 변환합니다"),
        dict(light="solve", say="프로그램이 그리퍼를 로봇 기준 위치로 옮길 관절 각도를 계산합니다"),
        dict(light="arm", say="로봇 팔이 관절 각도대로 움직이고, 설정한 힘으로 상자를 잡습니다"),
        dict(light=["view", "detect", "transform"], say="카메라가 움직이면 위치 오차가 생기므로 캘리브레이션을 다시 합니다"),
        dict(light="all", say="상자의 위치를 측정하고 변환하므로, 로봇 팔이 옮겨진 상자도 집습니다"),
    ],
)
