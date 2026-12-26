# Forms

How each form is placed. All but the rows of cards stand on a `canvas=(width, height)`, where every part has its middle (`at`) and its `width`. The entries used here are explained in [spec.md](spec.md).

Write the places down before any code, as a list in the comment at the top of `diagram.py`. Moving a number is quick, moving finished drawings is not:

```
canvas 1280 x 950, page light          title down to y 92, caption bar from y 882
decide    disc 176 x 176   at 640,256   words above        step 2, 6
call      disc 176 x 176   at 990,492   words right        step 3
context   open 284 x 206   at 640,506   words above        step 1, 5, no number, grows
decide -> call     arc from the top to the right           step 3    선택한 도구
```

- Nothing is prepared for what comes later: no empty frame, no grey outline, no ring drawn in advance. Each piece of the ground is named with the card it comes with.
- The picture shrinks to the place it is shown in, and its words with it. 1280 x 720 fills a slide, and 1280 wide suits a web page that shows it large. For the text column of a document or a blog, about 720 px, take 960 wide or less. The height is free, 700 to 960 for most. Title and subtitle end at y 92, the caption bar takes the last 68 px, the margin is 40.
- A line needs 40 px between its two parts, and beside another part 20 px. Its label finds a free place by itself; `label_at` puts it somewhere else.
- A scene is drawn in its own units, `size=(w, h)`, and scaled to the `width` of the part. Words in it should end up 13 px or larger: a word of 15 in a scene 200 wide is 13 px in a disc 176 wide.
- Make the part the takeaway is about the largest. Things that only go in or come out get `number=False`; in an exchange every message is a step and keeps its number.

## Ring

For a round that is gone through again and again. What stands in the middle is what the rounds change: a context, an error, a policy, a stock.

```python
X, Y, RX, RY = 640, 492, 350, 236                          # an ellipse uses a wide canvas better than a circle
TOP, RIGHT, LOW, LEFT = p.around(X, Y, RX, RY, 4)          # as many places as there are stations, clockwise from the top
cards = [dict(id="decide", name="판단", shape="round", at=TOP, width=176, words="above", scene=...),             # @scene(..., size=(200, 200))
         dict(id="context", name="컨텍스트", shape="open", at=(X, Y), width=284, number=False, still_round="last", scene=...), ...]
connectors = [dict(source="decide", target="call", label="선택한 도구", points=p.arc(X, Y, RX, RY, -90, 0)), ...]     # degrees, 0 is right, 90 is down
```

Do not draw the ring in advance: it closes with the line that leads back. Tell one full round, then go back to the first station and show what is different now (`c.round`). The middle is told together with the station that changes it: `light=["observe", "context"]`. What enters and what leaves stands outside.

The finished diagram shows one round of each part, so a contrast between the first and the last round is gone in it. Give the contrast a place of its own: in the part that leaves the ring, as the example does with the guessed and the looked-up answer, or, in a ring that nothing leaves, in the middle, with both values side by side. Example: `examples/agent-tool-use/diagram.py`.

## Two sides

For a difference. Both sides get the same question, and what both have stands at the same height and looks the same, so the eye finds what only one of them has.

```python
zones = [dict(name="질문만 입력", color="rose", box=(40, 218, 372, 638)), dict(name="질문과 원문 입력", color="mint", box=(436, 218, 804, 638))]
ground = [("alone", nothing_is_looked_up)]                # where one side has its extra part, the other shows an empty frame
```

The side with more work is wider; two equal halves suit two ways that are equally long. Tell the side without the mechanism first and to its end, then the other one, whose frame appears only then. The parts of the first side get `number=False`, so that the numbers count the steps of the mechanism. The last caption says what the difference was. Example: `examples/rag-or-guess/diagram.py`.

## One picture

For a place: a warehouse, a chip, a body, a street, a data centre. `ground` paints what never moves, walls and floor and borders, and the parts stand in it without frames. A place with several rooms or worlds is painted in as many pieces, each with the first part that stands in it.

```python
def simulation(g):                                          # g.width, g.height, g.ink, g.sub, g.box["robot"], g.id("name")
    return p.rect(40, 108, 572, 604, p.SIM) + p.text(64, 137, "시뮬레이션(Simulation)", 20, p.SKY, 700, "start")

def real_world(g):
    return p.rect(612, 108, 628, 604, p.ROOM) + p.text(1216, 137, "실제 환경(Real World)", 20, p.GOLD, 700, "end")

ground = [("randomize", simulation), ("deploy", real_world)]

@scene(seconds=6, still=5.4, backdrop=None, returns="fades", size=(320, 150))      # no backdrop: the ground is seen through it
def carry_boxes(c): ...

dict(id="deploy", name="현장 배포", shape="open", at=(930, 532), width=608, words=(638, 470), scene=carry_boxes)          # words where the picture is empty
dict(source="deploy", target="record", label="센서 로그", leave=(1056, 572), points=[(1070, 480), (1122, 396)], enter="bottom", smooth=True)
```

A line may start at one thing inside a wide part, `leave=(x, y)`. Choose a thing that stands still: the line does not follow it when a later step moves it. Compute `at` from the floor, so that everybody stands on it: height of the floor minus the part of the scene that is above it. Draw things that are equally large in the world equally large. Example: `examples/robot-sim-to-real/diagram.py`.

## Exchange

For a conversation. `ground` draws one line down for each participant with a sign and a name on top; time runs down. Each participant is a piece of its own and appears with the first message it sends or gets. Each message is a card of its own, an open picture that rides on its line: the line has only a `target`, and its `points` run from one participant to the other.

```python
ground = [("ask", user), ("ask", program), ("send", model), ("run", tool), ("again", loop_frame)]          # five functions
message = dict(id="request", name="도구 호출", term="Tool Call", shape="open", at=(631, 446), width=190, words=(830, 412), scene=...)
line = dict(target="request", color="violet", points=[(791, 446), (472, 446)])
```

Give the scene 30 px of empty room on both sides, so that the message can come in along its line. The words stand on the side where no line passes. A line that passes a participant without touching it hops over, `p.arc(x, y, 14, 14, 180, 360)`. What is repeated gets a frame with a loop arrow in the ground, which appears with the message that goes back. Example: `examples/tool-exchange/diagram.py`.

## Cards in rows

For stages that each need a look inside and follow each other. Leave `canvas` out and list the cards in zones; the generator places them, draws lines between neighbours and keeps labels free. Example: `examples/rag-answer/diagram.py`. When the cards would show the same thing seven times, or when most of the meaning lies between them, one of the other forms says more.

## AWS architecture

For a request that goes through AWS services. The icon says which service it is and stands still; what the service does is drawn below it in shapes of our own, or left to the lines when the path itself is the point.

```python
ICON = (125, 48, 84)                                        # the same place and size in every scene, so all icons stand in one row

@scene(seconds=5, still=3.6, backdrop=None, returns="fades", size=(250, 240))
def reads_the_event(c):
    return p.aws_icon("AWS Lambda", *ICON) + ..., ...        # the icon belongs to what stays, not to what fades

ground = [("bucket", lambda g: p.aws_group("AWS Cloud", 262, 112, 988, 416))]
dict(id="api", name="요청 수신", term="Amazon API Gateway", shape="open", at=(420, 270), width=140, scene=scenes.aws_service("API Gateway"))      # only the icon
dict(source="bucket", target="function", label="이벤트(JSON)", leave=(468, 218), enter=(712, 218))                                                # from icon to icon
```

- Names: the official file name (`Res_Amazon-EC2_Instance_48`), the same without its ends (`AWS Lambda`, `Lambda`), or a short name in daily use (`S3`, `SQS`, `ALB`). A part of a service goes by the service and its own name (`S3 Vectors`, `S3 Object`, `EBS Snapshot`); the part alone (`Snapshot`) is not enough, and the error lists what it could be. The name on screen is the current name of the service, in `term`.
- A service (`Arch_...`) is a coloured square and stands on any page. A resource (`Res_...`) is a drawing without a ground: an instance, a bucket, a user. Many are dark, so take a light page; `check` warns when one can hardly be seen.
- Groups are `AWS Cloud`, `AWS account`, `Region`, `Availability Zone`, `VPC`, `Private subnet`, `Public subnet`, `Security group`, `Auto Scaling group` and `Corporate data center`. The outer frame goes first in the list.
- 48 to 96 px suit a part of its own; 16 px is the least. One icon for each part.
- Colours of icons and frames never follow the page. The colours of parts and lines are yours: keep one meaning for each.

Tell the path once, then what matters about it: a retry, a second reader, a failure. Example: `examples/s3-upload-event/diagram.py`.

## Shapes of your own

| The mechanism has | Draw it as |
|---|---|
| layers: a network stack, a memory hierarchy, a wafer | wide open parts on top of each other, touching, each as wide or as thick as it is large; what passes goes through them from top to bottom |
| a choice of many: a filter, a ranking, a funnel | parts that get narrower from step to step, and what is dropped falls out at the side |
| branches: a tree, a dependency graph, a router | discs, lines with `bend`; the way that is taken in a strong colour, the others `dashed` |
| something small inside something large | the large thing in the ground, and a disc that shows its inside, joined by two thin lines from a small ring to the edge of the disc |
| time: overlap, waiting, latency | a time axis in the ground, and parts as long as they last |
| a relation of two values | axes and the curve in the ground, and the parts at the places on the curve they are about |

When two forms fit, the one the takeaway turns on gives the layout and the other is drawn inside it. Messages that are repeated stay an exchange, with a loop frame round them; a round that happens in a place stays the place, with a line that leads back; a comparison of two loops is two sides with a ring in each.
