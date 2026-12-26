---
name: motion-diagram
description: Use when the user wants one moving diagram that explains a system or process - a loop, two ways side by side, one place, messages between participants, stages in a row, or AWS services with their official icons - whose parts appear in turn, as gif, mp4, png and svg, or one part as its own gif or svg. Not for a film with a camera or changing scenes (concept-film in concept-motion), a still figure (svg-figure), a still AWS diagram or one stepped through in HTML (aws-diagram-design) or .drawio files (aws-drawio-diagram). Korean triggers - 움직이는 그림, 움직이는 다이어그램, 움직이는 구조도, 단계별로 나타나는 구조도, 두 방식 비교 애니메이션, 구조도 GIF, 움직이는 AWS 구성도, AWS 아이콘 GIF, 각 칸 GIF, 칸마다 SVG.
---

# Motion diagram

One picture that shows a mechanism at work. Its parts are small live scenes. They appear one after another, in the order in which things happen, labelled lines between them are drawn in turn, and a caption bar carries cause and effect. A part that has not been told yet is not on the picture at all, so there is always one place to look at.

The picture takes its shape from the mechanism: what goes round is drawn as a ring, a contrast as two sides, work in a place as one scene, a conversation as messages between lines, stages as cards in rows. It takes its colour from the place where it will be shown.

Only the part that is being explained moves: its scene starts as it appears, runs until it has made its point, and stops there before the next step begins. The parts told before stay as still pictures. A process that goes round comes back to a part, which then shows its next round. At the end the whole diagram stands, and only pulses run along the lines. 30 to 45 seconds, no sound, loops cleanly. Frame 0 is the finished diagram, so that a preview or a slide is never empty; it clears in the first third of a second.

The aim is a technical explanation: the viewer should be able to say how it works and why. Look and story serve that.

`$T` below is `scripts/motion_diagram.py` in this skill folder.

## 1. Prepare once

```bash
python3 $T doctor     # what is installed; when it says "ready", go on with the plan
python3 $T setup      # only when it says "not ready": private environment, about 15 s; the only command that uses the network
```

It needs Python 3.10 or later. ffmpeg is taken from the system or installed with setup. No browser and no Korean font are needed: words are drawn as outlines from the bundled Pretendard.

## 2. Plan before drawing

Fill in every row first, in the user's language. If the material does not answer a row, look it up or ask; do not invent it. The rows go into `PLAN` in the diagram file, and `check` reports the ones that are missing.

| Row | Decide before writing the spec | Key |
|---|---|---|
| Takeaway | one sentence of cause and effect the reader can repeat: it works because ... | `takeaway` |
| Parts | the real components, each with the name practitioners use; in Korean the original term beside it, e.g. 도메인 랜덤화(Domain Randomization) | `parts` |
| Steps | as many as the mechanism has, in the order the system does them; for each: what goes in, what happens inside, what comes out | `steps` |
| What moves | the data or material passed between parts, drawn as what it is: a request, a vector, a reward, a joint angle | `moves` |
| Why | the contrast that proves the reason: the same job without this mechanism, or before and after | `why` |
| Limit | one condition under which it fails or costs something | `limit` |
| Example | a work situation a practitioner would recognise | `example` |
| Facts | every number and claim with its source, or marked as an example | `facts` |
| Form | the shape the mechanism itself has, and why: see the next table | `form` |
| Page | where the picture will be shown, and the page colour that follows from it | `page` |

**Form.** Ask what the takeaway turns on, and draw that:

| The takeaway turns on | Form | Example |
|---|---|---|
| a round: the same parts are passed again and again, and something grows or gets better | a ring, with what changes in its middle | `examples/agent-tool-use/diagram.py` |
| a difference: two ways to do the same job | two sides; what both have stands at the same height, and the side with more work is wider | `examples/rag-or-guess/diagram.py` |
| a place: where things stand, move, touch or lie on each other | one picture painted under everything, with the parts in it | `examples/robot-sim-to-real/diagram.py` |
| a conversation: who asks whom, and in which order | an exchange: one line for each participant, messages in the order of time | `examples/tool-exchange/diagram.py` |
| stages that each need a look inside | cards in rows | `examples/rag-answer/diagram.py` |
| a path through AWS services: which service calls which, with what | an AWS architecture: official icons, in the order of the request | `examples/s3-upload-event/diagram.py` |

When the mechanism has another shape, such as layers, a tree, a funnel, a queue or a part seen through a magnifier, draw that shape. [references/forms.md](references/forms.md) tells how each form is placed. The number of parts is the number the mechanism has, three or nine; the part the takeaway is about is the largest. Before any code, write the size of the canvas and the middle, width and height of every part as a list into the comment at the top of `diagram.py`; `PLAN` takes only its ten rows.

**Page.** `page` in the diagram file is `"light"`, `"dark"` or any colour, and lines and words turn to fit it. Take the colour of the place: the user's slide template or web page when it is known, light for documents, print and white slides, dark for a dark room or a dark interface. When nothing is known about the place, take light. Say which page you took; `--page` draws the same diagram for another one.

How the rows become the picture:

- One part is one step or component, and one line is one thing that is passed.
- The scene shows the mechanism at work. An icon that bobs explains nothing.
- The caption says cause and effect. The contrast belongs in the picture, the limit in a late caption.
- A number on screen comes from the user's material or is listed under `facts` as an example.

## 3. Write the words

Every word on the picture says literally what happens, in the terms of the field. Somebody who reads only the title knows what the diagram explains, and somebody who reads only the captions can explain it.

| Words | What they are | Example |
|---|---|---|
| Title | a noun phrase: the subject, and what is shown of it (과정, 구조, 순서, 비교, 방법). One subject, without a comma, a question or a verb at the end | AI 에이전트의 도구 사용 과정 |
| Subtitle | a noun phrase that adds the original term or says what exactly is shown | 시뮬레이션에서 학습한 정책 신경망을 실제 로봇에 배포하는 방법 |
| Name of a zone or part | the technical term | 유사도 검색 |
| Line of a part | what it does, ending in a noun | 검색한 원문을 질문 아래에 추가 |
| Label | the data that is passed, never "다음" | 호출 요청(JSON) |
| Caption | one or two complete sentences; at 960 px wide only one fits. The subject is the component, program, person or data the sentence is about, the verb the one the field uses: 입력받다, 출력하다, 호출하다, 실행하다, 조회하다, 저장하다, 추가하다, 갱신하다. In Korean 합니다, unless the user writes otherwise | 프로그램이 요청을 확인하고 도구를 실행합니다 |

One thing keeps one name from the title to the last caption. A sentence is right when it could stand in the documentation of the system as it is:

| Before | After | What changed |
|---|---|---|
| LLM은 요청만 쓰고, 실행은 프로그램이 한다 | LLM 도구 호출의 요청과 실행 순서 | the title names the subject instead of telling the result |
| LLM은 지난 대화를 기억하지 못해요 | LLM은 이전 대화를 저장하지 않습니다 | a component does what a component does: it stores, computes, puts out |
| 뜻이 가까우면 지도에서 가까이 있어요 | 의미가 비슷하면 벡터 간 거리가 가깝습니다 | the real quantity instead of a comparison |
| 현실도 그중 하나로 보고 버텨요 | 여러 조건에서 학습한 로봇은 실제 바닥에서도 걷습니다 | what is seen to happen instead of a figure of speech |
| 보상에 의해 가중치가 갱신되어진다 | 학습 알고리즘이 보상이 커지도록 가중치를 갱신합니다 | a Korean sentence, with the one that acts as its subject |
| 짐작한 값이 아니라 조회한 값이에요 | 도구가 조회한 값입니다 | only what is the case |
| 이쪽도 틀려요 | 오른쪽 답변도 틀립니다 | the thing itself instead of a word that points |

`check` warns about sentences used as titles, names or labels, and about common figures of speech, translated turns and pointing words. It knows a list of words, not their meaning, so read all words once yourself, from the title to the last caption.

## 4. Write the diagram

Make a folder with a `diagram.py` that defines `PLAN` and `DIAGRAM`. Read the example of the chosen form for how it is placed and drawn; its number of parts, sizes and colours belong to its own subject.

- [references/forms.md](references/forms.md): how to place each form, with the lines of code that do it.
- [references/spec.md](references/spec.md): every entry of `DIAGRAM`, going round again, timing, what to do when a check fails.
- [references/scenes.md](references/scenes.md): ten ready scenes for software subjects, the parts to build your own from, and how to make one loop.

```bash
python3 $T parts                   # every building block and ready scene with its arguments
python3 $T parts chip packet       # only these
```

When several parts follow one example through the system, draw its things once and use them in every scene: the same thing keeps its shape, colour and number from scene to scene.

A diagram file is Python and runs when it is opened, so open only files you wrote or trust.

**AWS services** are shown with their official icons, which come with this skill:

```bash
python3 $T icons lambda            # the official names that hold this word
```

`p.aws_icon("AWS Lambda", x, y, size)` draws one in a scene, `p.aws_group("VPC", x, y, w, h)` a frame with its badge in the ground, and `scenes.aws_service("AWS Lambda")` is a whole part. The icon is a mark of AWS: never draw one yourself, never colour, turn, stretch, crop or imitate it, and never take the icon of another service for one that is missing. When a name is not found the program says so; then give the part its name without an icon, and tell the user. How such a diagram is placed: [references/forms.md](references/forms.md), "AWS architecture".

## 5. Check, then look

```bash
python3 $T check  my-topic                      # faults: exit code 1
python3 $T sheet  my-topic -o look.png          # every step on one picture, in its middle and at its end
python3 $T sheet  my-topic --card learn         # twelve moments of one part, for every round it is told
python3 $T sheet  my-topic --start 30 --end 34 --count 16      # a closer look at these seconds
python3 $T frame  my-topic --at 12.5
```

`check` stops on labels that overlap, words wider than their card, a line through a card or a zone name, a card or line that no step shows, a line to a part that is not there yet, a step too short to finish, and any loop, scene or film, whose end does not lead back to its start. In a picture placed by hand it also stops on parts and words that lie on each other or run out of the picture, on a ring round a number that covers words, and on a line that misses its part. An AWS icon that is turned, stretched, cut off, half transparent or under 16 px is an error too. It warns about a line without a label, a caption too long to read, a step that ends before its scene has made its point, a scene that stops too soon to be understood, a step that goes back to a part without a line, a thing cut off by the edge of a disc, a missing plan row, a number without a source, also when a scene writes it, and wording that is not literal. Fix the cause. `render` and `cards` write nothing while there are errors, unless `--force` tells `render` or `cards` to go on, for a draft only; `frame` and `sheet` do not check and always draw. Words that are too wide are reported alone: shorten them and run `check` again, it looks at the places after that.

Passing is not enough. `check` compares the words of a scene with each other and with the edge of the picture, not with its shapes, and it finds things that are cut off only in discs. Open the finished diagram (`frame --at 0`), the sheet of the film and one of every scene you drew yourself, and look for what a program cannot judge:

- Does the shape of the whole picture already say what kind of mechanism it is, and is the part the takeaway is about the first thing the eye finds?
- Can each scene be understood with its text covered, and the film followed along the numbers without a guess?
- Is there in every step only what has been told so far, also in the ground? Nothing stands about that is explained later.
- Does every word stand on its box from the moment it appears, and does no shape or line lie on a word or move across it?
- Is one thing drawn the same way, with the same number, in every scene?
- Does every scene stop on a complete picture that still shows what went in? It keeps this picture for the rest of the film and in the finished diagram.

## 6. Render

```bash
python3 $T render my-topic -o out               # all formats, about 2 minutes: run it in the background
python3 $T render my-topic -o out --formats gif --gif-width 1280
python3 $T render my-topic -o out-dark --page dark             # the same diagram for another page
```

| File | Use |
|---|---|
| `<id>.mp4` | about 1280 px wide, as the layout needs, 25 pictures per second: video, slides |
| `<id>.gif` | 960 px, 12.5 per second: chat, documents, slides |
| `<id>-moving.svg` | the svg that moves: the whole film as one sharp file, for web pages |
| `<id>.svg`, `<id>.png` | the finished diagram; does not move |

Who asks for "a moving svg" gets `<id>-moving.svg`: say so when you name the files, because `<id>.svg` sounds like it and stands still. Only the svg files of single parts (section 7) move without `-moving` in their name.

Before you hand anything over, open the png and one moment of the finished film: `ffmpeg -ss 12 -i out/<id>.mp4 -frames:v 1 look.png`. `doctor` prints where ffmpeg is.

## 7. Single parts

Write the parts as separate files when the user asks for 칸별, 따로, 하나씩 or 각각, or will place them in slides, documents or a web page. Each card, disc or open picture is drawn on its own, without the ground and the lines, and runs in a loop without end.

```bash
python3 $T cards my-topic -o out/cards                          # every part: gif, svg, png
python3 $T cards my-topic -o out/cards --only learn,policy      # just these, by id
python3 $T cards my-topic -o out/cards --picture-only --background transparent
```

The files of a part show its first round, or its last with `still_round="last"` in the diagram file. They sort in story order: `01-randomize.gif`, `01-randomize.svg`, `01-randomize.png`; a part without a number has only its name. Give gif for slides and chat, svg for web pages and documents. The svg moves without scripts and its first picture is complete, so a program that ignores animation still shows the whole card.

| Option | Effect |
|---|---|
| `--no-number` | leave out the number: for a few cards that will stand without the others. When all cards are written, keep it, it shows their order |
| `--picture-only` | the scene without any words or frame |
| `--background COLOUR` or `transparent` | what is behind the drawing |
| `--page COLOUR` | draw it for a page of this colour; the page of the diagram when left out, white for a transparent `--picture-only` |
| `--width 640` | width of gif and svg; the png is twice as wide |
| `--still-svg` | svg files that do not move |

A gif pixel is either seen or clear. A whole card has clean clear corners on any page; a disc or an open picture brings the colour of its page along, because its words stand on it. A transparent gif mixes its soft edges with `--page`, so give it the colour of the slide, or use the svg.

## 8. Hand over

Name the files with their sizes, say which one suits which place, and state the takeaway in one sentence. Say which numbers are examples.
