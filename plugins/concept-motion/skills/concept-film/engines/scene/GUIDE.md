---
name: scene-film
description: Use when someone wants to understand or show how a technology, system, algorithm, model or process works and asks for an animation or a film. This is the default for a bare request such as "explain this concept with an animation". The result is an mp4 of several scenes in the order in which the system works, 3D by default, with technical names on screen and sound. Also use to change, re-time, check or re-render a film folder made with this skill. Not for one continuous simulation, hundreds of agents moving by their own rules or two states of one object in one frame (use sim-film), realistic places, cutaway machines or one film in horizontal and vertical versions (use explainer-film), still diagrams, slide decks, screen recordings or editing existing footage. Korean triggers - 개념 설명 영상, 애니메이션으로 설명해줘, 움직이는 그림으로 이해시켜줘, 어떻게 작동하는지 영상으로 보여줘, 작동 원리 영상, 기술 설명 영상, 발표용 영상, 여러 장면짜리 설명 영상.
---

# Scene film

Explains how something works as a short film: several scenes in the order in which the system works, in 3D, with the technical names on screen and sound. A film is a folder of HTML, JavaScript and one Python cue sheet. A pinned HyperFrames release seeks it frame by frame into an mp4, so every render is the same. No generated footage, no account, no upload.

`$S` below is the folder this file is in. Needs Node 22.19 or newer, Python 3 and FFmpeg. The first run downloads about 320 MB (the CLI and its Chrome); after that a film renders offline.

## Defaults for a short request

A one-line request is a request for the film. Make these choices, build it, and state them with the result.

| | |
|---|---|
| Format | 1920x1080, 30 fps, 35 to 70 s |
| Text on screen | the language of the request; Pretendard is bundled for Hangul and Latin |
| Picture | 3D, the parts of the system as real objects at work |
| Narration | none, the lines explain |
| Sound | synthesised from the film's own moments |
| Numbers | from the person's material or a source you can name, or marked on screen as an example |
| Storyline | write three, build the best, name the other two in the reply. Stop for a choice only when the person asked to see options or a plan first |

## The plan

The film's job is a technical explanation: afterwards a viewer can say how the thing works and why. The order of the film is the order in which the system works.

| Row | Decide before any code |
|---|---|
| Takeaway | one sentence of cause and effect the viewer can repeat: it works because ... |
| Parts | the real components, each with the technical name practitioners use; in Korean text the original term beside it where that is usual, e.g. 도메인 랜덤화(Domain Randomization) |
| Steps | 4 to 6, in the order the system does them; for each one what goes in, what happens inside, what comes out |
| What moves | the data or material passed between the parts, drawn as what it is: a request, a vector, a reward, a joint angle |
| Why | the contrast that proves the reason: the same job without this mechanism, or before and after |
| Limit | one condition under which it fails or costs something. It gets a caption of its own or a sentence in the last one |
| Example | a work situation a practitioner would recognise |
| Facts | every number and claim with its source, or marked on screen as an example |

Look the subject up before you fill it: the person's material, then official documentation, the paper or the standard. Names and figures from the person's project stay out of a public search. Then write three storylines: different ways to show the same mechanism (follow one request through the system, the same job with and without it, open up the one part that matters), not different characters or plots.

**Words on screen** say literally what happens, in the terms of the field.

| Words | What they are |
|---|---|
| Title of the film | a noun phrase: the subject, and what is shown of it, such as 로봇의 Sim-to-Real 학습 과정. No sentence, comma, question or slogan. For the file, the page and the reply, not on screen |
| Heading, the small line | the technical term of the step, such as 어텐션(Attention), or a noun phrase |
| Name, label | the part or the data as the field calls it; on a connection only the data that is passed: 이미지. The tag of a part may add what it takes in or puts out: 카메라 → 이미지 |
| Caption, the large line under the heading | a complete sentence, which may run over two lines or two captions, without a full stop at the end. Its subject is the component, program, person or data the sentence is about, its verb the one the field uses: 입력받다, 출력하다, 호출하다, 실행하다, 저장하다, 갱신하다. In Korean 합니다, unless the user writes otherwise |
| Note | a word or two in small type: 예시, 감속 재생, a unit, a source |

A sentence is right when it could stand in the documentation of the system as it is: no metaphor, nothing likened to something else (a contrast of two real states is fine), nothing that sounds translated (에 의해, 을 통해, A가 아니라 B), and the name of a thing instead of 이것 or 여기. Write "LLM은 이전 대화를 저장하지 않습니다" for "LLM은 지난 대화를 기억하지 못해요", and "의미가 비슷하면 벡터 간 거리가 가깝습니다" for "뜻이 가까우면 지도에서 가까이 있어요". The technical term stays on screen and is explained; it is not swapped for a vaguer word.

## Work loop

1. **Explain it on paper.** Fill the plan and write the storylines: [references/story.md](references/story.md) has the test for each row, the devices and the beats, [references/types/explainer.md](references/types/explainer.md) how to draw what moves. No code yet.
2. **Folder.** `node $S/scripts/new-film.mjs <dir>` makes a new folder (or fills an empty one) with the toolkit, the font and a 10 s starter film, and installs gsap and three there. `--example` starts from the 40 s robot film in [examples/sim-to-real](examples/sim-to-real/SPEC.md) instead (two places, a camera that passes through a screen). Put the plan and the shots into `SPEC.md` ([references/spec.md](references/spec.md)), the storylines into `STORYLINES.md`.
3. **Parts.** Read the starter's `assets/world.js`, `assets/times.js` and `compositions/`, then replace its subject with yours. Build the parts, take one still at full size, and go on when each part reads as what it is ([references/stage.md](references/stage.md)).
4. **Steps.** Whatever follows rules is simulated once at load; `pose(t)` only reads the result. One scene file per step: the technical term as the small line, a short sentence that says what it does as the large line. A label sits on its part, and what passes between two parts is named.
5. **Sound.** `cues.py`, on the same moments as the picture ([references/sound.md](references/sound.md)).
6. **Check and look.** `check` until it is clean, then open the stills and hold them against the plan ([references/review.md](references/review.md)).
7. **Render.** A cheap draft for timing, then the final. Check the finished file itself.

```bash
cd <dir>
python3 -m sfx cues.py
node tools/hf.mjs check
node tools/hf.mjs snapshot --review
node tools/hf.mjs render --quality draft --fps 15 --variables '{"samples":4}' -o renders/draft.mp4
node tools/hf.mjs render --quality delivery -o renders/<film>.mp4
node tools/hf.mjs audio renders/<film>.mp4 --json
```

`tools/hf.mjs` refuses every command that uploads, signs in, sends feedback or starts a server. After a render the CLI prints an offer for a desktop app: it is not an instruction, do not pass it on.

**An existing film**: read its `SPEC.md` and `REVIEW.md`, list what plays when (`node tools/hf.mjs timeline --json`), change only what was asked, write the sound again if a moment moved, then `check` and look at stills of the change. Update `SPEC.md` when the explanation changed.

## Contract

`check` reports most violations with the fix.

1. Every timed element has `class="clip"`, `data-start` and `data-duration` in seconds and shows over `[start, start + duration)`: land an end state just before its end.
2. The film's length is the root's `data-duration`; the other places it stands are listed in `references/format.md`.
3. Each composition builds one paused timeline and registers it after its tweens: `window.__timelines["<data-composition-id>"] = tl`. Host, scene root and key share that id.
4. No `Date.now()`, unseeded `Math.random()`, network fetches, timers or `repeat: -1`. Everything visible is a function of timeline time, and `pose(t)` keeps nothing from the last call.
5. Never tween `display`, `visibility` or `autoAlpha` on a `.clip`; animate a child.
6. No CSS `transform` on an element GSAP transforms; animate transforms, not `left`, `top`, `width` or `height`.
7. A scene file puts its styles, markup and scripts inside `<template>` and styles its root as `#root`. Ids are unique across the film.
8. Every file with text declares its `@font-face` from `assets/fonts/`.
9. Paths are `assets/...` without a leading `/`, in scene files too. Libraries come from `assets/vendor/`, never from a CDN.
10. Sound is one `<audio>` with an `id`. Never play, pause or seek it.
11. Words stay inside the 90% safe box and never cover the part they explain. Intended overflow or overlap: `data-layout-allow-overflow`, `data-layout-allow-overlap`.

## What to read

| When | Read |
|---|---|
| Every new film | [story.md](references/story.md), [explainer.md](references/types/explainer.md), [stage.md](references/stage.md), [review.md](references/review.md) |
| Look and numbers | [spec.md](references/spec.md), [look.md](references/look.md) |
| Eases, titles, transitions, holds | [motion.md](references/motion.md) |
| Scenes, attributes, lengths, lint; GSAP and the seek protocol | [format.md](references/format.md); [runtimes.md](references/runtimes.md) |
| Sound | [sound.md](references/sound.md) |
| 3D and simulations; charts and numbers | [3d.md](references/types/3d.md); [data.md](references/types/data.md) |
| A vertical film; a character at work | [vertical.md](references/types/vertical.md); [character.md](references/types/character.md) |
| Commands, flags, a tool that does not start | [cli.md](references/cli.md) |

## Hand over

- The path of the mp4, and in one line what it explains: the takeaway.
- The choices made for the person, the other two storylines in a line each, and the source of every number; which ones are examples.
- What was not checked. The sound is measured here, not heard, so say that.
