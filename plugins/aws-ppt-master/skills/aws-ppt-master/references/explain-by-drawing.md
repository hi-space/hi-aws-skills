# Explain by Drawing

For decks, or runs of pages, that make someone understand how something works. The drawing does the explaining and the words help it: an audience cannot read a paragraph and follow a speaker at once.

This file gives intent, never layouts. When the reason behind a point does not hold for your page, do something else.

## Keep the technical level

A drawing changes how something is explained, never how much of it. The brief sets the audience's level. For engineers, what they need to build the thing or choose between options belongs inside the drawing: real component names, what goes in and out, timing, conditions, the rule or formula, a few lines of code, the setting with its default. Put each where it acts: a value beside the part it controls explains both. When it does not fit, use another page. When the page count is fixed, give up an opening that only restates the title, or a second drawing of the same point, before content.

## Across the pages

Plan the pages as one explanation. Someone in this audience who has not met the topic needs the basic step before the whole that is built from it, and the problem before the part that solves it. A rule everything depends on must be drawn, not left to a subtitle or the notes.

## Before drawing a page

Write two short answers (Default: in §IX beside `Composition`; Quick: in context):

1. What should someone understand after seeing this page?
2. What about it is hard to say but obvious once seen? That is the thing to draw. Two quantities stay equal, or one part waits while another works.

If nothing answers the second question, the page may be better as a sentence or a table.

Draw from the subject: its real parts, proportions, positions, amounts, the moment it fails. For the main pages, think of two or three drawings that rest on different ideas, and take the one whose point shows before any label is read. A form nobody has used before is welcome.

One thing keeps one icon, with its name beside it, so people recognise it. A chart earns the page when the size of a difference is the point, a picture when the audience has not seen the real thing.

## Telling the parts apart

When a page holds more than one thing, people should see how many there are, and where each ends, before reading. Keep a name, its drawing, and its explanation close together, and clearly farther from the next, text or drawing; the eye groups by distance first. A heading over several things needs more room above it than below. Where that is not enough, add a thin line or a surface slightly lighter than the background. Outlined boxes and coloured side or top bars are not the default here, because they are seen first. Compared things carry the same kind of information at the same height; steps in an order look connected; what applies to all of them stands apart, not under one of them.

If there is no room for the distance, do not shrink the text: split the page, or drop a repeated drawing or sentence. A stop condition, limit, default, or command the audience needs is never what goes.

## After drawing it

Coordinates do not show what the audience sees. With the live-preview server running (`svg_editor/server.py <project_path> --no-browser --daemon`):

```bash
python3 ${SKILL_DIR}/scripts/visual_review.py <project_path>   # PNGs in <project_path>/.preview/
```

As someone in this audience who has not met the topic, say in one sentence what the drawing shows, then how many things you see first and where each ends; the count should match what the title promises. If either answer is slow or wrong, or a part serves neither the explanation nor the work people will do with it, redraw. Then list what they would still have to look up to build or configure this, and put it in. When the idea is the problem, moving elements will not fix it. At the end, look at all pages side by side: pages that explain different things but look alike were drawn from habit.

## What stays fixed

Text people can read from their seats, no overflow or collisions, editable shapes and text, true facts. Sources and remarks about the drawing go to the speaker notes; what would be misread stays beside its part ([`plan-core.md`](./plan-core.md) §3).

## Where this replaces the general rules

- Rendering and looking belongs to authoring here, in Default and Quick. It is not the opt-in `visual-review` stage.
- `topology-assembly.md` and the preset vocabulary are aids, not a menu.
- A short script may compute coordinates or repeat marks inside a drawing. You still compose every page.
- If a redraw needs another icon, sync it then (`icon_sync.py`) and add it to the inventory.
- Declare a `label` type role, so names inside a drawing need not take the body size.

## Default look

Unless the user, brand, or template decides: black field, white lines and text placed directly on it, thin line icons (`tabler-outline`, 1.5), and one accent (`#FF9900`) that always means "the thing being explained", so it needs no legend. The page ends with the drawing, without a conclusion bar, because the title already states the point. Change it for print or when the content needs more colours.

[`examples/lambda-invocation/`](../examples/lambda-invocation/README.md) shows how far apart drawings in one deck can be. Do not copy from it.
