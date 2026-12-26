# Scenes

A scene is a function of time that returns SVG text for a stage, 320 wide and 160 high unless `size` says otherwise. The same moment must always give the same picture: no clock, no random numbers.

## Ready scenes

`from motiondiagram import scenes`, then `scene=scenes.nearest_search()`.

| Scene | Mechanism it shows |
|---|---|
| `documents_to_pieces()` | chunking: a window slides down a document and copies pieces that overlap by one line |
| `pieces_to_vectors()` | embedding: a model turns text into numbers, and like lands near like |
| `nearest_search(found=3)` | vector search: a circle grows round the question until it holds the nearest pieces |
| `answer_with_sources(without=, with_=)` | the same model without and with sources: a guess beside an answer that names its pieces |
| `request_queue()` | a queue takes a burst at once while the worker keeps its pace |
| `tool_call(tools=, use=)` | the model writes a request, the tool runs, the result goes back; tools are `search calculator calendar code mail database` |
| `agent_loop(rounds=3, names=)` | reason, act, observe, and again, until every item of the goal is done |
| `scale_servers()` | the load passes the line, a server joins, the load is shared |
| `context_window()` | a model reads what fits in its window; the oldest part falls out |
| `aws_service(name)` | one AWS service: its official icon, and a line drawn round it while it is told. Square, for an open picture on a canvas |

`python3 $T parts` prints the arguments of each. `stroke=` and `mark=` change their colours; `.but(seconds=, still=, backdrop=)` returns the same scene with a change.

Ready scenes are 320 by 160 and suit cards, and open pictures on a canvas. They show a mechanism in general. To follow one example through the whole picture, write the scenes yourself and share their pieces:

- `examples/rag-answer/diagram.py`: one question goes through six cards. It has what is not in the table, a vector store that keeps vector and text as pairs and a prompt being put together, and one map that both the embedding card and the search card use.
- `examples/agent-tool-use/diagram.py`: scenes in discs. One small job goes round twice: `is_anything_unknown` reads `c.round` and answers in the second round, where it asked for a tool in the first, and `grows_every_round` gets longer.
- `examples/rag-or-guess/diagram.py`: the same sheet and the same model drawn on both sides, with one difference.
- `examples/robot-sim-to-real/diagram.py`: robots at work in a painted place; the second time the floor is wet.
- `examples/tool-exchange/diagram.py`: messages that come in along their line.
- `examples/s3-upload-event/diagram.py`: official AWS icons above, the work of each service below.

## Writing one

```python
from motiondiagram import scene, parts as p

@scene(seconds=4, still=2.7, backdrop=p.DESK)
def cache_hit(c):
    """The first request goes all the way to the slow store; the cache answers the second."""
    kept = p.between(c.t, 1.5, 3.6, .3)     # the copy in the cache
    out = [p.line([(52, 80), (240, 80)], p.SUB, 1.6, stroke_opacity=.4), p.person(32, 98, .9), p.cylinder(272, 48),
           p.rect(126, 54, 52, 52, "#0d1b26", 7, stroke=p.SKY, sw=2), p.packet(152, 80, p.MINT, 18, kept)]
    for start, seconds, far in ((.2, 2.1, 238), (2.4, .9, 136)):
        u = p.span(c.t, start, seconds)
        if 0 < u < 1:                       # out as a request (gold), back as an answer (mint)
            out.append(p.packet(p.lerp(54, far, 1 - abs(2 * u - 1)), 80, p.GOLD if u < .5 else p.MINT, 12))
    return "".join(out)
```

- `size=(200, 200)` is the stage of a disc: draw inside the circle, whose corners are cut off. An open picture has the size its content needs. `backdrop=None` lets the page or the ground be seen through. Rows of cards need the usual size.
- Draw in the colours of the dark page, whatever `page` says: they are turned for it afterwards. `keep=True` leaves a scene as it is drawn, for real colours such as those of a photo-like thing; a scene with a light `backdrop` is left alone as well.
- `seconds` is the length of one loop. `still` is the moment at which the scene has made its point, with what went in still to be seen. In the film the scene runs from its start to this moment and stops there, so nothing important may come later, and a movement that only repeats needs a late one too. The same picture stands for the card everywhere else: in the finished diagram, in the png, and as the first frame of its own files. Reach it 3 to 5 s after the start, and leave a second after it.
- `c.t` seconds, `c.u` 0 to 1, `c.turn(3)`, `c.wave(2)`, `c.swing()` run a whole number of times per loop. `c.id("name")` makes an id no other card uses.
- `c.round` is 0 the first time the film tells the card, 1 when a later step goes back to it, then 2 and so on. The card's own files show one round, the one `still_round` names.
- `c.words` is False when a picture without text is wanted (`--picture-only`): draw a sign instead. Such a picture may stand on a light page, so lines and signs that lie on the background itself take `c.ink` and `c.sub`, which turn dark there. Everything on a box you filled takes a fixed colour such as `p.INK`.
- `p.rect circle path line text group window` are the basic shapes. `p.fade between` turn a moment into a soft 0 to 1, for an opacity or a short move; `p.ease span lerp clamp along` work out the rest. `python3 $T parts` says for each part which point `x, y` is: its centre, its top left corner, or the ground under it.
- Words are 13 px or larger in the diagram, so larger in a scene that is made smaller: the gif of the film, 960 px wide, shows them at 10 px.
- Words have to stay inside the stage at every moment. A box with words may move about inside it. A box that comes from outside fades in near its place, or comes in empty and gets its words once it stands.

Decide in this order: what goes in, what happens to it, what comes out, and what would be different without this step. Write those moments down as seconds, then draw. Take real shapes: a page has lines, a queue has places, a reward has a sign. Most scenes need no words, because the part has a name.

| Subject | Parts |
|---|---|
| Robots and places | `robot walk stand reach limb arm grid_floor floor slope fence conveyor carton shelf` |
| Seeing and learning | `eye beam network warning pill tick cross clipboard` |
| Text and meaning | `page snippet words bubble typing chart_field token ring verdict` |
| AWS | `aws_icon aws_group` |
| Systems | `server chip tool cylinder packet draw_line loop_arrow person` |

`walk(distance)` gives feet, hands and body height for a walked distance, and `robot(...)` solves knees and elbows, so steps never slide: move `x` and `distance` together.

## Closing a loop

In its own gif and svg a card runs without end, and in a long step of the film it goes round again. So the last moment has to lead back to the first.

- Periodic motion: use `c.turn`, `c.wave`, `c.swing`, or a distance that is a whole number of patterns (`walk` repeats every 46, a belt every `ROLLER_TURN`).
- A story with an end: bring everything back before the loop is over, or write `returns="fades"` and return a pair, `(what stays, what acts)`. Only the second part fades out and in. A third entry stays in front of it.
- Turning round: keep the turn inside the loop, not on its seam.
- `check` compares the end of every loop with its start and names the scene that jumps.
