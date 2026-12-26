"""A file is uploaded, and AWS services pass it on: an architecture whose parts are official AWS icons.

canvas 1280 x 630, page light          title down to y 92, caption bar from y 562
user      open 150 x 240   at 132,290   words below        step 1, no number
bucket    open 250 x 240   at 420,290   words below        step 1
function  open 250 x 240   at 760,290   words below        step 2, again in step 4
table     open 250 x 240   at 1100,290  words below        step 3, again in step 5
lines     level at y 218, from icon to icon                the frame of AWS Cloud comes with the bucket

The icon says which service it is and never changes. What the service does stands below it, in a drawing of our own: the
bucket gets an object, the function reads an event, the table gets an item. One file, photo.jpg, goes through all of them.
The second round is the reason for the primary key: the same event may come twice, and the table still holds one item.
"""
from motiondiagram import parts as p
from motiondiagram import scene

PLAN = dict(
    takeaway="S3가 객체 생성 이벤트로 Lambda 함수를 호출하기 때문에, 파일이 업로드될 때마다 함수가 실행되고 파일 정보가 DynamoDB에 저장된다.",
    parts="사용자(User), Amazon S3 버킷, AWS Lambda 함수, Amazon DynamoDB 테이블",
    steps="파일 -> S3 버킷 / 객체 생성 -> 이벤트 / 이벤트 -> Lambda 함수가 객체 이름과 크기를 읽음 / 이름과 크기 -> DynamoDB 항목 / 같은 이벤트 -> 함수 -> 같은 키의 항목을 덮어씀",
    moves="파일, S3 이벤트(JSON), DynamoDB 항목",
    why="이벤트가 두 번 전달되어도 객체 이름이 기본 키이므로 항목은 하나로 유지된다. 기본 키를 매번 새로 만들면 같은 파일의 항목이 두 개가 된다.",
    limit="S3 이벤트는 한 번 이상 전달된다. 같은 이벤트를 두 번 받아도 결과가 같도록 함수를 작성해야 한다.",
    example="직원이 업로드한 사진의 이름과 크기를 목록으로 관리하는 사내 앱",
    facts=[
        "S3는 객체가 생성되면 Lambda 함수를 비동기로 호출하고, 이벤트에는 객체의 키와 크기가 들어 있다: AWS Lambda Developer Guide, Process Amazon S3 event notifications with Lambda",
        "S3 이벤트 알림은 최소 한 번 전달되도록 설계되었다: Amazon S3 User Guide, Amazon S3 Event Notifications",
        "PutItem은 기본 키가 같은 항목이 있으면 새 항목으로 바꾼다: Amazon DynamoDB Developer Guide, PutItem",
        "예시: photo.jpg, 파일 크기 2 MB, 전부터 있던 항목 두 개(1 MB, 3 MB).",
    ],
    form="AWS 구성도. 요청이 서비스를 차례로 지나가므로 서비스를 왼쪽에서 오른쪽으로 한 줄에 둔다.",
    page="문서와 흰 슬라이드에 넣는다. 흰 배경.",
)

fade, between = p.fade, p.between
FILE, SIZE = "photo.jpg", "2 MB"
PAPER, LINE = "#101418", p.SUB
ICON = (125, 48, 84)                                    # where the icon stands in every scene: middle and size


def box(y=112, h=122):
    """The room below an icon in which the service is seen at work."""
    return p.rect(8, y, 234, h, PAPER, 8, stroke=LINE, sw=1.3, stroke_opacity=.6)


def photo(x, y, size=1.0, opacity=1.0):
    """The file: a small picture of a hill and a sun. x, y: centre."""
    return p.group(p.rect(-15, -12, 30, 24, "#0d1b26", 3, stroke=p.SKY, sw=1.8) + p.circle(6, -4, 3, p.GOLD) + p.path("M-12 8l8 -10l6 7l4 -4l6 7Z", fill=p.SKY), x, y, size, opacity=opacity)


def row(c, y, name, size, tint=LINE, opacity=1.0, shift=0.0):
    """One line of a list or a table."""
    said = p.text(20, 21, name, 15, p.INK, 600, "start") + p.text(206, 21, size, 15, p.SUB, 500, "end") if c.words else p.words(20, 16, (110,), p.SUB) + p.words(170, 16, (34,), p.SUB)
    return p.group(p.rect(0, 0, 218, 31, "#0d1b26", 5, stroke=tint, sw=1.5) + said, 16 + shift, y, opacity=opacity)


@scene(seconds=4, still=2.6, backdrop=None, returns="fades", size=(150, 240))
def picks_a_file(c):
    return p.aws_icon("Res_User_48_Light", 75, 48, 78), photo(75, p.lerp(150, 164, fade(c.t, .2, .5)), 1.7, fade(c.t, .2, .5))


@scene(seconds=5, still=3.6, backdrop=None, returns="fades", size=(250, 240))
def keeps_the_object(c):
    """The file becomes an object; then the bucket writes the event."""
    kept, event = fade(c.t, .5, .6), fade(c.t, 2, .5)
    stage = p.aws_icon("Amazon S3", *ICON) + box()
    out = photo(125, p.lerp(116, 147, kept), 1.3, kept) + (p.text(125, 182, FILE, 15, p.INK, 600) if c.words and kept > .9 else "")
    note = p.rect(-86, -14, 172, 28, "#1d1710", 14, stroke=p.GOLD, sw=1.7) + (p.text(0, 5, "ObjectCreated:Put", 15, p.INK, 600) if c.words else p.words(-50, 0, (100,), p.GOLD))
    return stage, out + p.group(note, 125, 212, opacity=event)


@scene(seconds=5, still=3.6, backdrop=None, returns="fades", size=(250, 240))
def reads_the_event(c):
    """The event is a sheet with many entries; the function takes two of them."""
    again = c.round > 0
    stage = p.aws_icon("AWS Lambda", *ICON) + box()
    out = []
    for k, (key, value) in enumerate((("key", FILE), ("size", SIZE))):
        came, read, y = fade(c.t, .3 + .3 * k), fade(c.t, 1.5 + .7 * k), 122 + 36 * k
        tint = p.mix(p.SUB, p.MINT, read)
        said = p.text(14, 21, key, 15, p.GOLD, 600, "start") + p.text(204, 21, value, 15, p.INK, 600, "end") if c.words else p.words(14, 16, (36,), p.GOLD) + p.words(120, 16, (80,), p.INK)
        out.append(p.group(p.rect(0, 0, 218, 31, "#1d1710", 5, stroke=tint, sw=1.6) + said, 16, y, opacity=came))
    if c.words:
        out.append(p.text(125, 219, "같은 이벤트, 두 번째 실행" if again else "이벤트에서 읽은 값", 15, p.AMBER if again else p.MINT, 600).replace("<text ", f'<text fill-opacity="{fade(c.t, 2.8):.3f}" ', 1))
    else:
        out.append(p.tick(125, 214, 18, p.AMBER if again else p.MINT, fade(c.t, 2.8)))
    return stage, "".join(out)


@scene(seconds=5, still=3.6, backdrop=None, returns="fades", size=(250, 240))
def keeps_one_item(c):
    """A new row comes in. When the same key comes again, it is written over its own row."""
    again, came = c.round > 0, fade(c.t, .5, .6)
    stage = p.aws_icon("Amazon DynamoDB", *ICON) + box() + row(c, 120, "map.png", "1 MB") + row(c, 156, "team.jpg", "3 MB")
    lit = between(c.t, 1.1, 3, .3)
    new = row(c, 192, FILE, SIZE, p.MINT, came, 0 if again else -12 * (1 - came))
    return stage, new + (p.rect(13, 189, 224, 37, "none", 7, stroke=p.AMBER if again else p.MINT, sw=2.4, stroke_opacity=round(lit, 3)) if lit > 0 else "")


def cloud(g):
    return p.aws_group("AWS Cloud", 262, 112, 988, 416)


Y = 218
DIAGRAM = dict(
    id="s3-upload-event",
    title="S3 업로드 이벤트의 처리 과정",
    subtitle="Amazon S3에 업로드한 파일의 정보를 AWS Lambda로 읽어 Amazon DynamoDB에 저장하는 구성",
    page="light",
    canvas=(1280, 630),
    ground=[("bucket", cloud)],
    cards=[
        dict(id="user", name="사용자", term="User", color="grey", number=False, shape="open", at=(132, 290), width=150, scene=picks_a_file),
        dict(id="bucket", name="객체 저장", term="Amazon S3", line="새 객체마다 이벤트 생성", color="green", shape="open", at=(420, 290), width=250, scene=keeps_the_object),
        dict(id="function", name="함수 실행", term="AWS Lambda", line="객체 이름과 크기 확인", color="amber", shape="open", at=(760, 290), width=250, scene=reads_the_event),
        dict(id="table", name="항목 저장", term="Amazon DynamoDB", line="객체 이름이 기본 키", color="violet", shape="open", at=(1100, 290), width=250, scene=keeps_one_item),
    ],
    connectors=[
        dict(source="user", target="bucket", label="파일", color="sky", leave=(178, Y), enter=(372, Y), label_at=(240, Y - 17)),
        dict(source="bucket", target="function", label="이벤트(JSON)", color="gold", leave=(468, Y), enter=(712, Y), label_at=(590, Y - 17)),
        dict(source="function", target="table", label="이름과 크기", color="mint", leave=(808, Y), enter=(1052, Y), label_at=(930, Y - 17)),
    ],
    steps=[
        dict(light=["user", "bucket"], say="사용자가 파일을 S3 버킷에 업로드하면 S3가 객체 생성 이벤트를 만듭니다"),
        dict(light="function", say="S3가 이벤트로 Lambda 함수를 호출하고, 함수는 객체 이름과 크기를 읽습니다"),
        dict(light="table", say="함수가 이름과 크기를 DynamoDB 테이블에 항목으로 저장합니다"),
        dict(light="function", draw=["bucket-to-function"], say="S3는 같은 이벤트를 두 번 이상 전달할 수 있으므로 함수가 다시 실행되기도 합니다"),
        dict(light="table", say="객체 이름이 기본 키이므로 DynamoDB는 같은 항목을 덮어씁니다. 항목은 하나입니다"),
        dict(light="all", say="파일이 업로드될 때마다 함수가 실행되고, 파일마다 항목이 하나씩 저장됩니다"),
    ],
)
