---
name: concept-film
description: Use when the user wants a film (mp4) that explains how a technology, system, algorithm or machine works, drawn by code with captions and sound. The default for a bare request to explain something with an animation. Covers step-by-step scenes, a running simulation of many things, and realistic machines with cutaways, horizontal or vertical, and picks the style from the subject. Also use to change or re-render a film folder it made. Not for one diagram whose parts appear in turn, or a gif or svg (motion-diagram), a recording of a web UI (recording-demo-videos), or a still figure (svg-figure). Korean triggers - 애니메이션으로 설명해줘, 개념 설명 영상, 작동 원리 영상, 시뮬레이션으로 보여줘, 3D로 보여줘, 단면으로 보여줘, 내부 구조 영상, 쇼츠용 설명 영상, 세로 영상.
---

# Concept film

Explains how something works as a short film. The film is a folder of code that draws every frame from the time alone, so every render is the same. It is rendered on this computer: no generated footage, no account, no upload.

There are three engines under `engines/`, each named after the project it comes from, and each explains in its own way. Fill in the plan first, then pick the engine from it, then follow its `GUIDE.md` from start to end. Read one guide, not all three.

**Is there a film folder already?** Then skip to "A film that exists".

## Defaults for a short request

A one-line request is enough to start. Make these choices, build the film, and state them with the result. The guide adds the length, the frame rate and what it needs installed.

| | |
|---|---|
| Format | 1920x1080. Vertical (1080x1920) when the request or the place it is for says so, such as Shorts |
| Text on screen | the language of the request; Pretendard is bundled for Korean |
| Narration | none, the captions explain |
| Sound | synthesised from the film's own moments |
| Numbers | from the user's material or a source you can name, counted from what moves on screen, or marked on screen as an example ("예시") |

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

Look the subject up before filling it in: the user's material first, then official documentation, a standard or the paper. Names and figures from the user's project stay out of a public search. The guide says in which file of the film folder the plan is kept, and which rows its engine adds.

## Pick the engine

Read the rows "Why" and "What moves" and ask what the viewer has to see to believe the takeaway.

| What has to be seen | Engine | Guide |
|---|---|---|
| each step in a view of its own: requests, tokens, vectors, services, a training loop. **Also when nothing below clearly fits** | `hyperframes`: step by step | [engines/hyperframes/GUIDE.md](engines/hyperframes/GUIDE.md) |
| many things at once that move by their own rules, so that the number or the pattern is the proof; one object the camera circles; or one system in two states in the same frame | `claude-motion`: simulation | [engines/claude-motion/GUIDE.md](engines/claude-motion/GUIDE.md) |
| a real machine or place: its inside through a cutaway, its parts pulled apart, material or current followed through it | `explainer-video`: cutaway | [engines/explainer-video/GUIDE.md](engines/explainer-video/GUIDE.md) |

- A word of the user decides before the table does: the name of an engine is that engine, 시뮬레이션 is `claude-motion`, 단면, 분해 and 내부 구조 of a machine are `explainer-video`. "3D" alone decides nothing, `hyperframes` films are in 3D too.
- **Vertical does not decide the engine.** `hyperframes` and `explainer-video` can both draw it; `claude-motion` is laid out wide. Only when one film is wanted in both formats take the explainer-video engine, which draws both from one page.
- When two fit, take the one that proves "Why" with less on screen. Do not mix engines in one film.
- Do not ask the user to choose. Say in the reply which engine it is and why, in half a sentence.

## Words on screen

They say literally what happens, in the terms of the field.

| Words | What they are |
|---|---|
| Title of the film | a noun phrase: the subject, and what is shown of it, such as 로봇의 Sim-to-Real 학습 과정. No sentence, comma, question or slogan. For the file, the page and the reply, not on screen |
| Heading | the technical term of the step, such as 어텐션(Attention), or a noun phrase |
| Name, label | the part or the data as the field calls it; on a connection only the data that is passed: 이미지, 관절 각도 |
| Caption | complete sentences. The subject is the component, program, person or data the sentence is about, the verb the one the field uses: 입력받다, 출력하다, 호출하다, 실행하다, 저장하다, 갱신하다. In Korean 합니다, unless the user writes otherwise. The guide says how long, and whether it ends with a full stop |
| Note | a word or two in small type: 예시, 감속 재생, a unit, a source |

A sentence is right when it could stand in the documentation of the system as it is: no metaphor, nothing likened to something else (a contrast of two real states is fine), nothing that sounds translated (에 의해, 을 통해, A가 아니라 B), and the name of a thing instead of 이것 or 여기. Write "LLM은 이전 대화를 저장하지 않습니다" for "LLM은 지난 대화를 기억하지 못해요", and "의미가 비슷하면 벡터 간 거리가 가깝습니다" for "뜻이 가까우면 지도에서 가까이 있어요". The technical term stays on screen and is explained; it is not swapped for a vaguer word.

## Draft first, then the final

Every guide ends in two renders. Between them stands a word to the user:

1. Render the draft, look at it yourself, and give the user its path. Correct what is wrong now: a change after the final costs the whole time again.
2. Say how long the final will take on this computer, worked out from the draft as the guide tells, and call it an estimate. Without a GPU a minute of film can take the better part of an hour.
3. Start the final in the background and go on without waiting for an answer, unless the user wants to see the draft first or the estimate is over half an hour and somebody is there to answer.

## A film that exists

A film folder is complete in itself: it holds its engine, font and sound, and is changed and rendered with its own files, never with those of this skill. That includes folders made by `scene-film`, `sim-film` or `explainer-film`, the three skills this one replaces. Tell the engine from the folder:

| The folder has | Engine | Its plan |
|---|---|---|
| `tools/hf.mjs` and `compositions/` | [hyperframes](engines/hyperframes/GUIDE.md) | `SPEC.md` |
| `sims/capture.mjs` | [claude-motion](engines/claude-motion/GUIDE.md) | `sims/<film>/plan.md` |
| `core/build-film.mjs` and `film/` | [explainer-video](engines/explainer-video/GUIDE.md) | `film/plan.md` |

Read the plan and the commands of that guide, change only what was asked, look at stills of the change, run the checks, render again. Update the plan when the explanation changed. When packages are missing (`node_modules/`, or `assets/vendor/` in a `hyperframes` film), the guide's `new-film.mjs` prints the install line; run that line in the folder. Do not copy newer engine files over an old film: the picture may change. One file is an exception, `tools/hf.mjs` of a `hyperframes` film: it only starts commands, and the one in [engines/hyperframes/scripts/](engines/hyperframes/scripts/hf.mjs) checks many times faster.

## Hand over

- The path of the mp4, and in one line what the film explains: the takeaway.
- The choices made for the user, the engine among them, the source of every number, and which ones are examples.
- What was not checked. The sound is measured here, not heard, so say that.
