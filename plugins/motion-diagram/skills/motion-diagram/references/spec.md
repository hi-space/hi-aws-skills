# The diagram file

`diagram.py` defines two dictionaries: `PLAN` (the ten rows of SKILL.md, keys `takeaway parts steps moves why limit example facts form page`) and `DIAGRAM`. A part of the picture is called a card here, also when it is a disc or an open picture. Without `canvas` the cards stand in rows and are placed by the generator; with it you place them.

```python
from motiondiagram import scenes

DIAGRAM = dict(
    id="rag-answer",                       # file and element names: small letters, digits, hyphens
    title="...", subtitle="...",
    page="light",                          # "dark", or any colour
    zones=[
        dict(name="사전 준비 (Indexing)", color="sky", cards=[
            dict(id="split", name="문서 분할", term="Chunking", line="...", scene=scenes.documents_to_pieces()),
            ...
        ]),
    ],
    connectors=[dict(source="split", target="embed", label="문서 조각"), ...],
    steps=[dict(light="split", say="...", seconds=5), ..., dict(light="all", say="...")],
)
```

| Entry | Needed | Meaning |
|---|---|---|
| `id`, `title` | yes | without `id` the folder name is used |
| `subtitle` | | the original term, or what exactly is shown |
| `page` | | `light` (white), `dark` or any colour that is clearly one or the other. Always draw in the colours of the dark page: dark fills, bright lines and words. The page turns them, also in scenes and ground; skin, cardboard and the body of a robot keep theirs |
| `accent` | | colour of the caption bar and of connectors without their own; `gold` |
| `still_round` | | `first` or `last`: for cards that are told more than once, the round that the finished diagram and their own files show. A card can have its own |
| `flow` | | in rows. `rows`: zones stacked, cards side by side. `columns`: zones side by side |
| `card_width` | | in rows. 320 with three cards in a row, 400 with two, 440 with one |
| `canvas` | | `(width, height)`: everything is placed by hand, see below |
| `ground` | | with `canvas`: what stands under everything, drawn by one function or by several, each with the card it comes with |
| `zones`, `cards` | yes | the cards: in zones, which have a name and a frame, or without zones |
| `connectors`, `steps` | | see below |

What the words on the picture have to be like stands in SKILL.md, under "Write the words".

**Zone**: a frame with a name, which appears with the first of its cards. `id`, `name` (about 12 Korean characters: lines that come down into the first card need the space beside it), `color`, `cards`, and `columns` (cards per row; three at most by default, four become two rows of two).

**Card**: `id`, `name` (about 10 Korean characters), `term` (the original term, small, under the name), `line` (about 20 Korean characters), `color` (the zone's by default), `scene`, `number=False` for something that is not a step, such as what goes in, and `still_round`.

**Connector**: `id`, `source`, `target`, `label`, `color`, `dashed=True` for a way that is only sometimes taken or not the main one; `leave` and `enter` choose a side (`"top"`, `"right"`, `"bottom"`, `"left"`) or a side and a place on it (`("bottom", 0.3)`), and are best left out until a check asks for them. The `id` is `source-to-target`, such as `split-to-embed`; write your own only for a second connector from the same card to the same card. Cards must stand in the same row or in neighbouring rows. Between two cards side by side a label of up to four Korean characters (60 px) fits; a longer one moves the cards apart and makes the whole picture wider, and everything in it smaller on a slide.

**Step**: `light` (the part that is told: a card id, a list, or `"all"` in the last step), `say` (the caption), `seconds`, `draw`, `badge`. A part appears in the first step that names it; until then it is not on the picture. Without `steps` every card is told in the order of the file with its line as the caption, which is enough for a first look.

- `draw` names connectors by id, in the order in which they are drawn, and replaces the default. By default a step draws the lines that lead to its card from cards that are already there, for several cards in the order of `light`, and the last step draws every line that is still missing.
- `badge` is what stands before the caption: by default the number of the card. It can be `"start"` (a triangle, also the default for cards without a number), `"loop"` (a round arrow), `"done"` (a tick) or a short text. In the last step it is `"loop"` when that step draws a line, otherwise `"done"`.

Colours: `gold sky violet mint rose amber green grey white black` or `#rrggbb`. Give one meaning to a colour and keep it in zones, connectors and scenes. The ready scenes use gold for the question or request, violet for the model, mint for what was found or is right, rose for what is wrong, and mint, amber, sky for three topics side by side.

## Placing by hand

[forms.md](forms.md) has a recipe for each form. With `canvas=(1280, 900)`:

| Entry of a card | Meaning |
|---|---|
| `at` | `(x, y)`, the middle of the card, or of the picture of a disc or an open one; needed |
| `width` | needed; the height follows from the `size` of the scene |
| `shape` | `"card"`: picture and words in a frame. `"round"`: a disc, for a scene with a square size. `"open"`: the picture alone, without a frame |
| `words` | where the words of a disc or an open picture stand: `"below"`, `"above"`, `"left"`, `"right"`, `(x, y)` for their top left corner, or `"none"`. The name is still told to screen readers |
| `line` | may be left out for a disc or an open picture, and may have several lines, broken with `\n` |

| Entry of a connector | Meaning |
|---|---|
| `points` | the way itself, as a list of `(x, y)`: straight pieces, or one soft curve with `smooth=True`. `p.arc(...)` gives the points of a ring. Begin and end inside the two cards: the line is cut at their edges |
| `bend` | how far it bows to its left, as a share of its length: `.2` is a soft bow, `-.2` the other way |
| `leave`, `enter` | a side as in rows, or `(x, y)`: exactly there, such as at one thing in a wide open picture. They also work together with `points` |
| `label_at` | `(x, y)`, the middle of the label |

- A connector without `source` belongs to its `target`, which rides on it like a message on its way. Its `id` is then the name of the target. A second line to the same card needs an `id` of its own.
- A zone needs `box=(x, y, width, height)`. Cards need not be listed in it: it appears with the first card that stands in its box.
- `ground` is what never moves: walls, axes, the lines of an exchange. A function gets `g` with `g.width`, `g.height`, `g.box["id"]` (`.x .y .w .h` of a card), `g.ink`, `g.sub` and `g.id("name")`, and returns SVG text. Words in it are checked like all others.
- `ground=function` stands there from the start. `ground=[("plan", axes), ("wait", queue), frame]` draws several, in this order from back to front: a function beside a card id appears with this card, a function alone from the start. Give every piece the card it belongs to, and leave alone only what the first step needs anyway.
- Lines lie under the cards, and the empty parts of an open picture are see-through: a line may pass there, and another part may stand there. Of two parts in the same place, the one further down in `cards` lies on top.

## Going round again

An agent, a training loop or a controller repeats itself, and what changes from round to round is the point. Name the card in `light` a second time:

```python
steps=[..., dict(light="observe", say="..."), dict(light="decide", say="..."), dict(light="finish", say="..."), ...]
```

- The line that leads back is drawn. When it is there already, a pulse runs along it.
- The card glows and its scene starts from the beginning. In the scene `c.round` is 0 the first time, 1 the second time, 2 the third, so it can show what is different: a result that is there now, a smaller error, another choice.
- `light=["call", "run", "observe"]` sends the pulse through three cards in one step, in this order. Their scenes start less than a second apart and play side by side, so this suits a round the viewer knows already. A round with something new to see needs one step for each card.
- Numbers belong to cards: the card keeps its own, and the caption shows it again.
- After each round the card keeps the picture of that round. The finished diagram, with which the film begins and ends, and the card's own files show the first round. When the rounds improve something, write `still_round="last"` in `DIAGRAM` or for that card, so that the film ends on the result.
- A process that is above all a round is a ring, see [forms.md](forms.md). In rows, four cards that go round are two zones side by side, `flow="columns"`: the left one lists the first and the fourth card, the right one the second and the third. For more cards take two rows and list the second from right to left, so that each arrow leads to a neighbour.

## Timing

Only the card that is being explained moves. As it appears, its scene starts from the beginning, runs to its best moment (`still`) and stops there. In a long step it goes round again as often as there is room, and stops at the same moment. From then on the card is a still picture. In the last step no scene moves, only the pulses.

Frame 0 is the finished diagram, for previews and slides. It clears within .3 s, and title and caption bar stand alone until the first part appears at .5 s.

- Leave `seconds` out. A step then lasts until its connectors are drawn, its caption can be read (ten characters per second), and its scene has stood at its best moment for half a second; 3 s at least, 5 s for the last step.
- A film that is too long needs scenes that make their point sooner: 3 to 5 s after their start. Cutting `seconds` only cuts off the point.
- Write `seconds` to hold a step longer. Pulses run through every connector in the last step, 2 s each time, so 6 s shows them two or three times.
- A step takes about 5 s, also a return to a card told before, and the last one 5 or 6 s. Seven or eight steps make a film of 30 to 45 s.

## When a check fails

| Message | Usual cure |
|---|---|
| the name is ... px wide | a shorter name; put the original term in `term` |
| its label lies on ... | another order of cards, or `leave` and `enter` on another side |
| runs through the card | connect neighbours, or go through the card between |
| runs through the zone name | take `enter` out, so that the line looks for a free place, or shorten the name |
| lies on the picture of ..., lies on the words of ... | move one of them, make it smaller, or put the words on another side |
| runs through the picture of ... | lead the line round with `points` or `bend` |
| starts ... px away from ..., ends ... px away from ... | begin and end `points` inside the cards, or name the side with `leave` and `enter` |
| passes ... px away from ..., which should ride on it | put the card on the line: the same `y` for a level line |
| the ring round its number lies on ... | the ring is seen only while the part is told: move the other words away, or put these on another side |
| has no room | move the two cards apart: a line needs 40 px |
| no step lights it | add a step, or take the card out |
| comes only in step ..., so the line would hang in the air | name both cards in `light`, or draw the line in the later step |
| is a sentence, has a comma, ends like a sentence or a question | a noun phrase, see "Write the words" in SKILL.md |
| is a figure of speech, reads like a translation, only points somewhere | say what the part does, with its name as the subject. When the word is meant literally, such as 심장 in a diagram of the heart, leave it |
| goes back to ..., but no connector leads there | add the connector that closes the circle, or name it in `draw` |
| ... s is too short | take `seconds` out, or draw fewer connectors in that step |
| ends before the scene of ... reaches its best moment | take `seconds` out, or let the scene make its point sooner |
| the scene of ... stops after ... s | choose a later `still`, at the end of what the scene has to show |
| the number ... has no source | name it under `facts`, with its source or as an example |
| there is no official AWS icon called ... | look the name up with `icons`; when there is none, take the icon out, do not take another one |
| the AWS icon ... is turned, stretched, cut off, too small | leave `turn` and an uneven `scale` away, draw it whole and larger |
| is cut off by the edge of the disc | draw it nearer to the middle; every corner of a box has to stay inside the circle |
| the loop of ... jumps | see "Closing a loop" in [scenes.md](scenes.md) |
