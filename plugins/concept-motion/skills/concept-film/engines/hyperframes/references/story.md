<!-- Modified from HyperFrames v0.10.70 (Apache-2.0) for the hyperframes engine: planning starts from a technical explanation; promo, brand and paid parts removed. See ../UPSTREAM.md. -->

# Plan and storylines

The film's job is a technical explanation: afterwards a viewer can say how the thing works and why. The order of the film is the order in which the system works.

Read this before building a new film. Skip it for an edit to an existing one. When the person gave a script, a document or a reference film, fill the plan from it and name the rows it leaves open.

## 1. The plan

The eight rows are in `SKILL.md` of the skill under "Plan the film". Fill all of them before any code.

Look the subject up first: the person's material, then official documentation, the paper or the standard. Memory is not a source for a number, a limit, a product name or the order of the steps.

A row is done when it passes this test:

- **Takeaway** has a mechanism after its "because". "RAG makes answers accurate" is a slogan. "The answer follows the documents because the passages closest in meaning to the question are put into the prompt before the model writes" can be checked against the film step by step.
- **Parts** are three to seven, and every one is used by a step. A part keeps its real name: an embedding model is not "the AI brain", a message broker is not "the middleman".
- **Steps** connect: what comes out of one goes into the next. Where it does not, a step is missing or in the wrong place. A step whose inside you cannot describe is not understood yet; read on. More than six: group them, or make the film about the part that carries the reason.
- **What moves** is one real item, followed from the first step to the last, and its form changes where the system changes it: a sentence becomes tokens, the tokens become a vector, the vector finds three passages.
- **Why** names what is taken away and what then goes wrong on screen. "Before: slow, after: fast" with nothing between them proves nothing.
- **Limit** is a condition, not a disclaimer: "when no stored passage holds the answer, it still writes one".
- **Example** is a task with an input and an output: an on-call engineer looks for the runbook that matches this alarm.
- **Facts** without a source are cut, or carry 예시 ("Example") next to them on screen.

The filled table is the top of `SPEC.md`; `new-film.mjs` puts an empty one in every film folder. A filled one: `../examples/sim-to-real/SPEC.md`.

## 2. Three ways to show it, then one

Write three storylines. They are three different ways to show the same mechanism, not three titles on one film and not different characters or plots. The plan stays the same in all three. What changes is the **device** (how the mechanism becomes visible) and the **form** (how the camera and the cuts carry it). Sketch five or more pairs in a line each, drop those that cannot show every step in order, and keep the three that differ most. Each says, in words only, with nothing built yet:

- its name, device and form, and in two sentences what the viewer sees;
- the step that gets the most time (the one that carries the reason) and how it is opened up;
- the first two seconds, exactly;
- the steps in one line, with seconds;
- its look and its sound, a line each (`look.md`, `sound.md`).

Put your recommendation first, with the reason in one clause: the one in which the viewer sees the cause produce the effect. Save all three as `STORYLINES.md` so a later turn can switch.

- **A request for a film, even in one line:** take your recommendation, build it, and name the other two in one line each in your reply.
- **They asked for options, a plan or a script first:** show the filled plan and the three, and stop once until they pick. A mix ("A's opening with C's middle") is one storyline. Ask nothing else unless only they can answer it.

| Device | What the viewer sees |
|---|---|
| Follow one item through | one request, token, packet or box goes in at one end, and the camera stays with it through every part until it comes out changed |
| The same job, with and without it | two identical systems get the same input, one lacks the part, and they come apart at the step where that part acts |
| Open up the part that matters | the whole system once, then a dive or a cut-away into the one component that carries the reason |
| Take one part out | the running system loses the part, fails the way practitioners know, and gets it back |
| Turn one dial | everything holds still except one setting (batch size, temperature, number of workers), and the output answers |
| Build it up | the simplest version that works, then its failure, then the part that fixes it, until the real system stands |
| The result, then how | the output first, then each step that produced it, in order |
| Slow one moment down | a step too fast to see (a cache lookup, a handshake, a weight update), stretched until each stage is visible |
| The object is the explanation | a machine or a model whose working is the idea; the camera tours through it |

| Form | What the viewer sees |
|---|---|
| One continuous take | the camera never cuts; it pushes, pulls and travels from one place into the next |
| Object-to-object chain | every shot ends on the thing that opens the next: the output of one step is the input of the following one |
| An endless zoom | the camera dives into a detail that turns out to be the next place: cluster, machine, chip, cell |
| A flight through one world | a set the camera travels across; each step is a stop on the route |
| Match cuts | one shape holds while everything around it changes |
| Split screen to one | two systems play at once, then collapse into the one that matters |
| One frame that rebuilds | a single composition keeps rearranging itself and never leaves the frame |

A pitch where all three are plain cuts between scenes has not tried the forms.

## 3. The first seconds

Frame 0 is the thumbnail and the first two seconds decide whether the viewer stays. Open on the system doing the Example's job, or on that job failing without the mechanism. Never black, never a title card or a logo alone. The first heading names the subject of the film, within about five seconds, also when that part starts to work later: KV 캐시(KV Cache) 미사용.

## 4. Order and time

| Beat | Share | Job |
|---|---|---|
| The job, and how it fails without the mechanism | ~15% | the Example and Why rows; the need is seen, not stated |
| The steps, in order | ~60% | each one shows what goes in, what happens inside, what comes out; a part gets its name when it starts to work |
| The same job again, with it | ~10% | the difference, from the camera position of the first time |
| The limit | ~8% | the condition happening on screen, and what it costs, in a caption of its own |
| The takeaway | ~7% | one caption, held at least 2 s |

Let the storyline bend this: the contrast can sit inside a step, the limit can lead into a last step that answers it. The step that carries the reason gets the most time, transport between parts the least. A step takes about 4–8 s to be seen and read, so a film with 4–6 steps runs about 35–70 s. A length in the request is a range, never padded.

## 5. Places

A film visits one to four places, each with its own ground, light and scale (a server hall, the inside of one chip, a workshop, a virtual practice floor), never one dark canvas with small boxes floating in it. Enter each place through an object already on screen. Keep one home place to return to, one item the eye follows (What moves), and the same palette and type throughout.

Show the part itself, not an everyday object in its place, such as a library for a vector store. The viewer would have to translate it back, and the film would have explained the library.

## 6. Words on screen

- **Keep the technical term and explain it literally.** The term is the heading, the small line; what it does is the caption, the large line under it: 벡터 검색(Vector Search), then "질문과 의미가 비슷한 문단을 검색합니다". No figure of speech and no translated turn: "Words on screen" in SKILL.md has the rule and examples. In Korean text the original stands beside the term at its first mention. Never swap a term for a vaguer word.
- One name per part from start to finish. Do not call it a policy in one scene and a model in the next.
- A caption says what happens and why ("so", "because", "until"), not a slogan. About 10 words at most, on one or two lines, no full stop at the end.
- A caption stays 0.5 s plus 0.3 s a word; the last one at least 2 s.
- A label sits on its part, with a leader line, and appears when the part starts to work. What passes along a connection is named on it: 이미지, 관절 각도. Where there is no line to write on, the tag of the part takes it in: 카메라 → 이미지, 관절 각도 → 모터.
- A number carries its unit, and its source in small type or in the delivery note. The first line is never "Introducing"; no "seamless", "revolutionary", "effortless".
- Read the captions alone: they give the steps in order. Watch the pictures alone: they show the same steps.
- No narration unless the request asks for it (`sound.md`).

## 7. Signs of a film that explains nothing

- a part without a name, or with a vague one; a line between two parts with nothing named on it;
- the inside of a step shown as a glow, a spinning gear, a brain or a loading bar;
- "before" and "after" with nothing between them;
- a number nobody can trace;
- every scene entering the same way; side-by-side panels and floating cards standing in for a scene; text that keeps sliding after it lands.

When a still shows one of them, name it, replace it with the real part at work, and add it to the BANNED line of `SPEC.md` (`spec.md` has the visual defaults).
