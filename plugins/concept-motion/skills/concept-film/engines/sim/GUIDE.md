---
name: sim-film
description: Use when the user wants to see how something works technically, explained by a simulation or by one 3D object in motion - hundreds of robots, agents, requests or particles that move by their own rules, one machine the camera circles or flies through, or the same system shown in two states in one frame (virtual and real, before and after, with and without a mechanism). The result is one continuous film with sound, by default 1920x1080 and 60 fps. Not for a concept told in several separate scenes (scene-film), realistic places, cutaway machines or a vertical cut (explainer-film), a diagram whose parts appear one by one (motion-diagram), or a recording of a web UI (recording-demo-videos). Korean triggers - 시뮬레이션 영상, 시뮬레이션으로 보여줘, 시뮬레이션으로 설명해줘, 작동 원리 3D, 3D로 움직이게 보여줘, 수백 대가 움직이는 영상, 에이전트가 움직이는 영상, 입자가 움직이는 영상, 가상과 현실 비교 영상.
---

# Sim film

A technical explanation by running the thing: one continuous scene in which a system does its real job while the camera moves around it. The scene is a web page whose `render(t)` is a pure function of time. It is captured frame by frame to video, and the same page also plays offline as one HTML file.

`$S` below is the folder this file is in. Needs Node 20 or later, Python 3, ffmpeg and a Chromium (`npx playwright install chromium`, or `$CHROMIUM`).

## Defaults for a short request

A one-line request is enough to start. Make these choices, build the film, and state them with the result.

| | |
|---|---|
| Format | 1920x1080, 60 fps, 40 to 60 s |
| Text on screen | the language of the request; Pretendard is bundled for Korean |
| Narration | none, the captions explain |
| Sound | synthesised from the film's own timeline (`sfx/`) |
| Numbers | counted from what moves on screen and recounted by a small check, or taken from the user's material with its source, or marked on screen as an example |
| AI models, companies, products | drawn as what they do in this film; colours come from the subject or from the user's brand |
| Engine | the `sims/` page. Remotion only when the user asks for it: [references/remotion.md](references/remotion.md) |

## Plan the film

The film's job is a technical explanation: afterwards a viewer can say how the thing works and why. The order of the film is the order in which the system works.

`sims/<film>/plan.md` comes with both tables empty. Fill them in before any code and before opening an example: a plan written next to a finished film turns into that film.

**What it explains** (every row)

| Row | Decide |
|---|---|
| Takeaway | one sentence of cause and effect the viewer can repeat: it works because ... |
| Parts | the real components, each with the technical name practitioners use; in Korean text the original term beside it where that is usual, e.g. 도메인 랜덤화(Domain Randomization) |
| Steps | 4 to 6, in the order the system does them; for each one what goes in, what happens inside, what comes out |
| What moves | the data or material passed between the parts, drawn as what it is: a request, a vector, a reward, a joint angle |
| Why | what on screen proves the reason |
| Limit | one condition under which it fails or costs something. It gets a caption of its own or a sentence in the last one |
| Example | a work situation a practitioner would recognise |
| Facts | every number and claim with its source, or marked on screen as an example |

Check the terms and claims against the user's material or official documentation now, not after the render, and note the sources in `plan.md`. Reading public documentation is fine; names and figures from the user's project stay out of the search.

**How it is shown** (this film's own answers)

| Part | Decide |
|---|---|
| Subject and place | the system's own object doing its real job, somewhere that job is done |
| Hero moment | the one change everything builds up to |
| Camera | one path without cuts, and what each move lets the viewer see |
| Ending | what the last frame says that the first could not |
| Captions | each has the step's technical name as a small label, a short heading that is a noun phrase, and one or two sentences: what happens, and how or why. Where they stand and how they look belongs to this film |
| Palette | from the subject or the user's brand |

**Words on screen** say literally what happens, in the terms of the field.

| Words | What they are |
|---|---|
| Title of the film | a noun phrase: the subject, and what is shown of it, such as 로봇의 Sim-to-Real 학습 과정. No sentence, comma, question or slogan. For the file, the page and the reply, not on screen |
| Heading | the technical term of the step, such as 어텐션(Attention), or a noun phrase |
| Name, label | the part or the data as the field calls it; on a connection only the data that is passed: 이미지, 관절 각도 |
| Caption | one or two complete sentences with their full stops. Its subject is the component, program, person or data the sentence is about, its verb the one the field uses: 입력받다, 출력하다, 호출하다, 실행하다, 저장하다, 갱신하다. In Korean 합니다, unless the user writes otherwise |
| Note | a word or two in small type: 예시, 감속 재생, a unit, a source |

A sentence is right when it could stand in the documentation of the system as it is: no metaphor, nothing likened to something else, nothing that sounds translated (에 의해, 을 통해, A가 아니라 B), and the name of a thing instead of 이것 or 여기. Write "LLM은 이전 대화를 저장하지 않습니다" for "LLM은 지난 대화를 기억하지 못해요", and "의미가 비슷하면 벡터 간 거리가 가깝습니다" for "뜻이 가까우면 지도에서 가까이 있어요". The technical term stays on screen and is explained; it is not swapped for a vaguer word.

**Devices, only when the subject asks for one.** None is required, and a film rarely needs more than two.

| Device | Fits when |
|---|---|
| two states in one frame, split or joined by a seam | the point is the difference between them |
| many copies at once | the number itself is the explanation |
| a number the viewer can count along with | a claim about rate or amount has to be believed |
| time slows or stops | too much happens in one instant to follow |
| drawing on the scene itself: paths, ranges, predictions | the mechanism is invisible |
| back to the opening frame | the same view now means something else |

**Not a copy.** Compare the plan with the examples, and with the last film made for this user: subject, place, palette, caption layout, transitions, hero moment, ending. If two or more are the same, change the plan. A topic close to an example (robots, simulation, training) needs this most: choose another machine in another place.

## Build it

1. **Folder.** `node $S/scripts/new-film.mjs <dir>` copies the toolkit and an empty stage into `<dir>` as `sims/film/` and installs pinned packages there. The examples are for technique: look up the one you need in "What to take from the examples" in [references/simulations.md](references/simulations.md) and read that part. Start from a whole example (`--from sim-to-real`, `engine`, `crawlers` or `dossier`) only when the user asks for that film or a variation of it.
2. **Timeline.** Every beat is a named second in `sims/film/timeline.json`. Picture and sound both read it.
3. **Subject.** Model it first and look at one still at full size until it is recognisable and well lit.
4. **Motion.** Anything that moves by its own rules is simulated once when the page loads; `render(t)` only reads the result. The rules live in `sims/film/sim.js`, and `sims/film/check.mjs` recounts what the captions claim. Contract, check, kit and techniques: [references/simulations.md](references/simulations.md). Easing, timing, type and colour in numbers: [references/motion-design.md](references/motion-design.md).
5. **Review.** Stills at every beat, look, fix, repeat: [references/review-loop.md](references/review-loop.md).
6. **Sound.** A cue sheet `sims/film/cues.py` on the same timeline: [references/sound-design.md](references/sound-design.md).
7. **Capture**, add the sound, check the finished file.

```bash
cd <dir>
node sims/build.mjs film
node sims/capture.mjs film --stills 0,6,14,24,32,40,50 --cols 4 --out out/sims/film-review.png
python3 -m sfx sims/film/cues.py                                            # out/sims/film.wav
node sims/capture.mjs film --crf 17 --out out/sims/film-silent.mp4
ffmpeg -y -i out/sims/film-silent.mp4 -i out/sims/film.wav -map 0:v -map 1:a \
  -c:v copy -c:a aac -b:a 256k -movflags +faststart -shortest out/sims/film.mp4
node scripts/sheet.mjs --video out/sims/film.mp4 --timeline sims/film/timeline.json
node scripts/wave.mjs out/sims/film.mp4 --timeline sims/film/timeline.json --lufs -16
```

A long capture finishes sooner in parts that run at the same time: "Long renders" in [references/simulations.md](references/simulations.md).

## Finished when

- The captions, read alone from first to last, explain how the thing works and why, and every technical term in them is right.
- `node sims/film/check.mjs` passes for every number and comparison taken from the simulation.
- Next to the examples it is clearly another film: "Not a copy" still holds for the finished frames.
- Frame 0 is already a complete picture.
- Each caption stays at least 5 s and says what is moving at that moment.
- At 1920x1080 a heading is 72 px or larger, a sentence 34, a label 28, a source or "example" line 24.
- The same second drawn twice gives the same picture (the repeat check in the review loop).
- The finished mp4 has been probed (size, fps, length, sound) and every contact sheet of it has been opened and looked at.

## Hand over

- `out/sims/film.mp4`, `sims/dist/film.html` (the same film without sound, plays offline and loops), and one still for a cover.
- A smaller copy when it will be mailed or put in slides: `ffmpeg -i film.mp4 -c:v libx264 -crf 26 -c:a copy film-small.mp4` brings about 75 MB down to 23 MB.
- In a few lines: what the film shows, the choices made for the user, which numbers are examples, and what was not checked. Sound is measured here, not heard, so say that.
