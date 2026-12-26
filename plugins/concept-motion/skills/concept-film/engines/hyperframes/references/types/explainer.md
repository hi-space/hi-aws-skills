<!-- Modified from HyperFrames v0.10.70 (Apache-2.0) for the hyperframes engine: the opening rule is replaced and the table of what moves is new. See ../../UPSTREAM.md. -->

# Explaining how something works

One mechanism the viewer understands by the end. The plan and the storylines come from `../story.md`; this file is about making the mechanism visible. Usually 30–90 s.

## Start from the job

Show the job the mechanism does (the Example row) and let it fail, or cost too much, without the mechanism. Then open the system at the step where the reason lives. Show each part when it starts to work, never a finished diagram at once.

## What moves, drawn as what it is

| Subject | What moves | Drawn as |
|---|---|---|
| Service, API | a request with its method and path, a response with its status | a card that carries its own text into every part and comes back with the status on it |
| Queue, scaling | work items at an arrival rate, handled at a service rate | items in a line whose length is the backlog; workers cycling at their real ratio |
| Search, RAG | passages, embedding vectors, a query | a passage turning into a row of numbers, then a point in space; the query point and its nearest neighbours; the chosen passages sliding into the prompt |
| Training a network | a batch, predictions, loss, gradients | numbers flowing forward, one error measured at the end, corrections flowing back and changing the weights |
| Transformer inference | tokens, attention weights, keys and values | word pieces as tiles; lines whose thickness is the weight; a shelf that grows by one key and value per token |
| Reinforcement learning | state, action, reward | the attempt, the score it earned, the next attempt changed by it |
| Distributed system | messages, log entries, votes, leases | numbered entries copied between machines; a majority counted one by one; a lease running out |
| Cache, storage | a key, a hit or a miss, a block | the key looked up on the near shelf, then on the far one; distance stands for latency |
| Robot, control loop | a camera image, an error, a joint angle | the frame, the number and the angle at the joint, going round the loop |
| Identity, access | a token with its claims, a decision | the token checked claim by claim at the gate, then allowed or refused with the reason |
| Machine, process | force, heat, pressure, material | the thing itself, cut open |

## Devices that explain

- **The object is the explanation.** Build a thing whose working is the idea, drawn so it reads as what it is: its material, its mount, where it sits in the scene. Every number on screen comes from it. Cut it open, pull it apart, dive into the part that matters.
- **One diagram that grows.** Start from the simplest true picture and add one part per beat, each appearing when it is named.
- **Continuous transformation.** Each step grows out of the last (a sentence becomes tokens, a token becomes a row of numbers), so the viewer never loses the thread to a cut.
- **The worked example.** One real input travels through every step to the answer.

## Shapes of information

Most lines worth explaining are one of a few shapes, and each has its own picture: a number that lands (`data.md`); a common belief turned over; before and after; many things converging into a few groups; a network that densifies; one chosen out of many; steps in order; a detail circled on the real thing. Pick the shape first, then the picture, so that similar lines get different pictures.

## Words

- Large lines carry the explanation; the technical term stands above them as a small line (`../story.md` §6).
- A label sits on the part it names, with a leader line, and appears with it. No legends, no bullet slides.
- When the person supplies a recorded narration, the voice is the clock: reveal each part when the voice names it, about 19 spoken words a scene.

## Getting it right

- Every claim, value and step traces to a source; a number without one is left out or marked as an example. One data module drives every figure, so the numbers agree with each other.
- Check the science or the logic of each step before animating it. A beautiful wrong picture is worse than none.
- Simulate what can be simulated (a queue, a search, a gradient step) instead of drawing its result by hand: then the picture cannot contradict the claim.
- End on the takeaway in one line.

## What to avoid

A slide of bullets; icons in circles; three cards in a row; the whole diagram at once; a gear, a brain or a glow where the inside of a step should be.
