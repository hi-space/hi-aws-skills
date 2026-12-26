# From the plan to pictures

The plan says what the viewer must understand. This page is about showing it: a real place, a machine at work, and the moment it is opened.

## One sentence for each step

Write it before the code: *the viewer sees [part] do [action] in [place], and from that understands [cause].*

- "The viewer sees oil push the piston inside the cut-open barrel, and from that understands why the blade goes up."
- "The viewer sees three turns of the small gear for one of the large, tooth by tooth, and from that understands the ratio."

Then the test without words: look at the still with the text covered. If only the caption says what happens, the picture is not finished. Usually the part that causes it is missing, too small, or closed.

## Show the whole, then open it

| View | For | How |
|---|---|---|
| Whole machine in its place | what it is, how big, what job it does | first and last shot from nearly the same camera; something of known size near it (a door, a person, a hand) |
| Follow one part | which part does the work | the camera moves to the part while the others fade or leave; the part keeps its colour |
| Cutaway | what happens inside while it runs | half of the shell transparent or gone, the cut face solid and hatched, so the wall has a thickness (`turned` in `runtime.md`); the inside keeps moving |
| Exploded view | what it is made of and in which order | parts move along the axis on which they are assembled, all from the same zero, in order; names appear when they stop; then back together |
| Close-up | the contact where cause becomes effect: a tooth, a valve seat, a junction | hold the camera still, slow the mechanism down and note it on screen (감속 재생) |

Open the machine once, for the step that needs it, and close it again before the end. The last shot is the first one with the reason now known.

One value drives everything that is linked: the lift of the bridge turns the wheels and lowers the weights, the stroke moves the rod and the blade. Compute the rest from it, with the real geometry, so the mechanism cannot contradict itself.

## What moves

| In the system | Draw it as | See |
|---|---|---|
| liquid, air, heat, current | the material itself, with brighter bands travelling along its path (`stream` in `runtime.md`) | ball-valve, exploded-view, industrial-flow, intuitive-physics |
| force and motion | the part, moved by the right angle or stroke; an arrow where the direction could be misread | machine-cutaway, monolith-world |
| a request, a message, a job | one block that keeps its identity from the first part to the last, with what it carries written on it (`POST /orders`, `200`) | |
| a token, a vector, a matrix | a column or a plate with values on it, one colour for each token through the whole film | transformer-interior |
| training, practice, a search | attempts that fail and succeed, the score where it was earned, a path that settles | sim-to-real-short |
| a model, a policy, a configuration | an object that leaves one machine and docks in the other | sim-to-real |
| load, a queue, throughput | things that can be counted; the number on screen is the count | |
| probability | bars or towers whose height and label come from the same number | transformer-interior |
| with and without, before and after | the same machine, the same moment, the same camera, side by side or one after the other | sim-to-real, intuitive-physics |

Software and services need a place too. Use the hardware or the room where they run (a rack, a board, a warehouse line), or build the mechanism as solid objects. Keep the real names on them.

## Order and time

- Start inside the subject: the machine at work, or the job going wrong. No title card, no greeting.
- One idea for each shot. Most shots last 4 to 6 s. After an important change nothing else moves for about 1 s.
- Bring things in when they are needed: the machine, then the part, then the name, then the value.
- Reading while looking takes about 1 s for 12 Korean characters or 3 English words. Give a line that long, and as much again to look at what it describes.
- A cut needs a reason: another place, another scale, another state. Otherwise move the camera.

## Camera

- A move goes somewhere: closer to the part that matters, or back to where the scale is clear. One move for each shot, eased at both ends.
- While something has to be read or compared, the camera rests or drifts by a degree or two.
- For a comparison both sides have the same camera and the same moment.
- Parallel conductors, pipes or layers that are compared by length: an orthographic camera.
- Set the lens narrow for machines (`fov` 28 to 34): straight edges stay straight and the parts keep their proportions.

## Light and material

| World | A place like | Good for |
|---|---|---|
| `sunlit-concrete` | a workshop or hall in the afternoon | machines, factories, mechanics |
| `gallery-daylight` | a bright white room | products, single parts, small devices |
| `stratosphere-noon` | high, clear daylight | towers, aircraft, infrastructure seen from outside |
| `desert-monument` | low warm sun, long shadows | scale, structures, geology |
| `sunset-ocean` | the sun behind the subject | ships, bridges, energy |
| `noir-maquette` | a model under one lamp | small mechanisms, electronics, networks |

- One sun. Shadows and shading tell the shape, so do not light everything from everywhere. When parts look flat, lower `scene.environmentIntensity` to 0.4 to 0.55.
- Each material where it belongs: enamel for housings, brushed metal for shafts, rubber for hoses, glass for what must be seen through.
- Chamfers, bolts, seams and hoses make a shape read as a machine. `Kit` has them.
- A dark blue panel with glowing boxes explains nothing about the thing. Use a grid and glowing edges only when "this is virtual" is the message.

## Colour

- One colour for each quantity, the same in every shot: supply blue, return orange, current red. Nothing else uses it.
- Keep one colour for failure or danger.
- The part the film is about has a colour of its own from the first shot to the last.

## Words

Sizes for a 1920x1080 picture. In portrait (1080x1920) use the second number.

| | Size |
|---|---|
| Heading, one short line | 72 or larger / 80 |
| Caption, one or two lines | 36 / 42 |
| Name on a part | 40 / 40 |
| Second line with the original term | 36 / 42 |
| Value, source, "example" line | 28 / 36 |

- At most one heading, one caption and the names that this shot needs.
- A name stands beside its part, with a line to it: `drawPartName`. The line takes the shortest way and does not run across another name or a part that has one. To a part inside a housing it crosses the housing.
- The technical term stays and is explained: "기어비(Gear Ratio) 3:1" on screen, "톱니 12개 기어가 세 번 회전하면 톱니 36개 기어는 한 번 회전합니다" as the caption. "Words on screen" in SKILL.md has the rule for titles and sentences. The original term is needed once, where the thing first appears.
- Where a light part passes behind light text, give the text an outline in the background colour (`strokeColor`, `strokeWidth`).
- No labels that only decorate ("SYSTEM LIVE", "MODULE 01").
- A caption adds what the picture cannot show alone: the name, the reason, the condition or the number. "톱니가 회전합니다" adds nothing to turning teeth; the sentence with 12 and 36 teeth does.
