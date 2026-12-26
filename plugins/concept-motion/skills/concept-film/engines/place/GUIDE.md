---
name: explainer-film
description: Use when the user wants a technical explanation film set in a realistic 3D place or machine - a machine at work, its inside through a cutaway, its parts pulled apart in an exploded view, material, current or data followed through it, or one film needed in both horizontal and vertical. The result is an mp4 drawn by code, with technical names and captions on screen, synthesised sound, and no voice unless asked. Also use to change, check or re-render a film folder made with this skill. Not for a concept told in several scenes with titles and captions, the default for a bare concept request (use scene-film), one continuous simulation, many moving agents or one object in two states at the same pose (use sim-film), still diagrams, screen recordings or editing footage. Korean triggers - 실물 같은 3D 설명 영상, 단면으로 보여줘, 기계 구조 설명 영상, 내부 구조 영상, 분해해서 보여주는 영상, 세로 영상, 쇼츠용 설명 영상, 가로 세로 둘 다.
---

# Explainer film

A technical explanation set where the thing really works: a machine in its place, opened while it runs, its parts named, the material followed through it. The film is a web page drawn by code, three.js for the place and the machine and a canvas for the words. The picture depends only on the time, so every render is the same, horizontal or vertical. No stock footage, no generated images, no account, no upload.

`$S` below is the folder this file is in. Needs Node 20 or newer, Python 3 with numpy, scipy and Pillow, ffmpeg, and Chrome, Chromium, Brave or Edge. `new-film.mjs` says what is missing.

## Defaults for a short request

A one-line request is enough to start. Make these choices, build the film, and state them with the result.

| | |
|---|---|
| Format | 1920x1080, 30 fps, 24 to 60 s. Vertical (1080x1920) from the same page when it is asked for |
| Text on screen | the language of the request; Pretendard is bundled for Korean |
| Picture | the real place and the real machine in 3D |
| Narration | none, the captions explain |
| Sound | synthesised from the film's own events |
| Numbers | from the user's material or a source you can name, or marked on screen as an example ("예시") |

## Plan the film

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

Look the subject up before filling it in: the user's material first, then official documentation, a standard or the paper. Names and figures from the user's project stay out of a public search. Then decide how it is shown:

| Part | Decide |
|---|---|
| Place | where this really happens, in which light. Software and services get the hardware they run on, or solid objects that carry their real names |
| What is opened | the machine that does the work: whole first, then cut, transparent or pulled apart for the step that needs it, then closed again |
| Drive | one value that moves everything linked to it (a stroke, a lift, an angle), with the real geometry |
| Colour | one for each quantity, one for failure, one for the part the film is about, the same in every shot |
| Camera | from the whole to the part that matters and back; still while something is read or compared |
| Captions | one for each step: what happens, and how or why |

**Words on screen** say literally what happens, in the terms of the field.

| Words | What they are |
|---|---|
| Title of the film | a noun phrase: the subject, and what is shown of it, such as 로봇의 Sim-to-Real 학습 과정. No sentence, comma, question or slogan. For the file, the page and the reply, not on screen |
| Heading | the technical term of the step, such as 어텐션(Attention), or a noun phrase |
| Name, label | the part or the data as the field calls it; on a connection only the data that is passed: 이미지, 관절 각도 |
| Caption | one or two complete sentences, with a full stop only between them. Its subject is the component, program, person or data the sentence is about, its verb the one the field uses: 입력받다, 출력하다, 호출하다, 실행하다, 저장하다, 갱신하다. In Korean 합니다, unless the user writes otherwise |
| Note | a word or two in small type: 예시, 감속 재생, a unit, a source |

A sentence is right when it could stand in the documentation of the system as it is: no metaphor, nothing likened to something else, nothing that sounds translated (에 의해, 을 통해, A가 아니라 B), and the name of a thing instead of 이것 or 여기. Write "LLM은 이전 대화를 저장하지 않습니다" for "LLM은 지난 대화를 기억하지 못해요", and "의미가 비슷하면 벡터 간 거리가 가깝습니다" for "뜻이 가까우면 지도에서 가까이 있어요". The technical term stays on screen and is explained; it is not swapped for a vaguer word.

Both tables and the shot list go into `film/plan.md`. The template is [toolkit/film/plan.md](toolkit/film/plan.md), a filled one is [examples/sim-to-real/plan.md](examples/sim-to-real/plan.md).

## Build it

1. **Folder.** `node $S/scripts/new-film.mjs <dir>` copies the engine, the font, six demos in `styles/` and a small working film (two gears, 5 s), and installs pinned packages there. `--from ball-valve` starts from a 22 s cutaway (a valve sawn open, its ball turning, water running through), `--from sim-to-real` from the 40 s robot film (two places, split screen), `--from sim-to-real-short` from the 76 s one (both formats). After `--from`, write a new plan from the template.
2. **Machine.** Open the demo that has your problem ([references/styles.md](references/styles.md)), then model the subject with `Kit` ([references/runtime.md](references/runtime.md)); what has to be seen from inside is built from its section with `turned` and `prism`. Take one still at full size. Go on when it is recognisable without a label.
3. **Light and camera.** One world, one sun, a camera path from the whole to the part and back: [references/direction.md](references/direction.md).
4. **Motion.** Compute everything linked from the one drive value. Whatever follows rules (a fall, a queue, a learning curve) is computed once when the page loads.
5. **Names and captions.** Each name beside its part with a line to it (`drawPartName`), each caption on the step it explains.
6. **Look.** Stills in every shot, open them, fix, repeat. Then the text check. A vertical film is composed again, not cropped: [references/aspects-and-checks.md](references/aspects-and-checks.md).
7. **Sound.** One event for each thing that is seen to happen, at the time the motion gives: [references/sound-and-voice.md](references/sound-and-voice.md).
8. **Build**, and check the finished file itself.

```bash
cd <dir>
node core/render/stills.mjs film --sheet out/sheet.jpg                # eight moments; your own: --at 3,7.5
node core/render/stills.mjs film --at 7.5 --scale 1 --out out/full    # one at full size, to judge small text and edges
node core/render/readcheck.mjs film                                   # text, errors and missing files, every format
node core/build-film.mjs film --scale 0.5 --out out/draft.mp4         # timing and sound
node core/build-film.mjs film --out out/film.mp4 --poster out/poster.jpg --poster-time 7.5
node core/build-film.mjs film --aspect 9:16 --out out/film-9x16.mp4   # when a vertical one is wanted
```

**An existing film**: read its `film/plan.md`, change only what was asked, look at stills of the change, run the text check, build again. Update the plan when the explanation changed.

**Voice**: only when the user asks. `--voice-file` (a recording) and `--local-voice` (the macOS voice) stay on this computer. `--online-voice` sends the narration text to Microsoft's speech service: tell the user that, and use it only after they agree.

## Rules for the page

1. `draw(t)` depends on `t` alone: no clock, no `Math.random()`, nothing carried over from the frame before.
2. Words go through `stage.drawText` or a function built on it, inside `stage.safe`. The text check sees nothing else.
3. Every file comes from the film folder. Requests to the internet are blocked and fail the check.
4. Place the camera and update its matrices before projecting a name on to the picture.
5. Meshes, materials and textures are made once, outside `draw`.

## Finished when

- The captions, read alone from first to last, explain how the thing works and why, and every technical term in them is right. The takeaway is on screen.
- The picture without captions (`film?nocap=1`) still shows what causes what, and the part that does the work is open to view in the step that explains it.
- Every name points at its part, and no text covers the thing it explains.
- At 1920x1080 a heading is 72 px or larger, a name 40, a caption 36, a source or "example" line 28. In vertical 80, 40, 42 and 36.
- `readcheck` passes in every format that is delivered.
- The finished mp4 has been probed (size, fps, length, sound), and frames of it and its waveform have been opened and looked at.

## Hand over

- The path of each mp4 and of the poster, and in one line what the film explains: the takeaway.
- The choices made for the user, the source of every number, and which ones are examples.
- Which voice speaks, when there is one.
- What was not checked. The sound is measured here, not heard, so say that.
