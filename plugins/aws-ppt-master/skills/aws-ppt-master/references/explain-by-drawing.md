# Explain by Drawing

For decks, or runs of pages, whose job is to make someone understand how something works. The drawing does the explaining and the words help it: an audience cannot read a paragraph and follow a speaker at once, but it keeps a structure it has seen.

This file gives intent and a way of checking, never layouts. Each point carries its reason; when the reason does not hold for your page, do something else.

## Keep the technical level

A drawing changes how something is explained, never how much of it. The brief sets the audience's level; a picture is no reason to lower it. For engineers, what they need to build the thing or choose between options belongs on the page, inside the drawing: real component names, what goes in and out, timing, conditions, the rule or formula, a few lines of code, the setting with its default. Put each where it acts, because a value beside the part it controls explains both, while the same value in a separate table explains neither. When it does not fit, use another page instead of leaving it out. When the page count is fixed, give up an opening that only restates the title, or a second drawing of the same point, before giving up content.

## Across the pages

Plan the pages as one explanation. Someone in this audience who has not met the topic needs to see the basic step before the whole that is built from it, and the problem before the part that solves it. A deck that opens on the finished structure shows what exists and leaves out why. If a rule everything depends on appears only in a subtitle or in the notes, it has not been drawn yet.

## Before drawing a page

Write two short answers (Default: in §IX beside `Composition`; Quick: in context):

1. What should someone understand after seeing this page?
2. What about it is hard to say but obvious once seen? That is the thing to draw. It may be that two quantities stay equal, that one part waits while another works, that every copy carries the same ID.

If nothing answers the second question, the page may be better as a sentence or a table. Boxes drawn around phrases explain nothing.

Draw from the subject: its real parts, proportions, positions, amounts, the moment it fails. For the pages the deck depends on, think of two or three drawings that rest on different ideas, not one diagram arranged three ways, and take the one whose point shows before any label is read. A form nobody has used before is welcome.

Icons, charts, and images are there for the same reason as the lines. An icon lets people recognise a part again, so one thing keeps one icon, with its name beside it. A chart earns the page when the size of a difference is the point; say who measured it and under what conditions, because the number cannot be judged without that. A picture of the real thing helps when the audience has not seen it.

## After drawing it

Coordinates do not show you what the audience sees, so render and look. With the live-preview server running (`svg_editor/server.py <project_path> --no-browser --daemon`):

```bash
python3 ${SKILL_DIR}/scripts/visual_review.py <project_path>   # PNGs in <project_path>/.preview/
```

Look at the image as someone in this audience who has not met the topic. Say in one sentence what the drawing shows. If that is not your first answer, if two cases have to be untangled from one picture, if it only works after reading the labels, or if a part serves neither the explanation nor the work people will do with it, redraw. Then ask what they would still have to look up before using this, and whether the page should have told them. When the idea is the problem, change the idea; moving elements will not fix it. At the end, look at all pages side by side: pages that explain different things but look alike were probably drawn from habit.

## What stays fixed

Text people can read from their seats, no overflow or collisions, editable shapes and text, true facts with their sources. Mark lengths or values that are only illustrative.

## Where this replaces the general rules

- Rendering and looking belongs to authoring here, in Default and Quick. It is not the opt-in `visual-review` stage and needs no request.
- `topology-assembly.md` and the preset vocabulary are aids, not a menu.
- A short script may compute coordinates or repeat marks inside a drawing. You still compose every page yourself.
- If a redraw needs another icon, sync it then (`icon_sync.py`) and add it to the inventory.
- Declare a `label` type role, so names inside a drawing need not take the body size.

## Default look

Used when the user, brand, or template has not decided: black field, white lines and text placed directly on it, thin line icons (`tabler-outline`, 1.5), and one accent (`#FF9900`) that always means "the thing being explained". On a dark stage the eye goes to the one coloured part, and colour that means one thing needs no legend. The page ends with the drawing, without a conclusion bar, because the title already states the point. Change any of this for a brand, for print, or when the content needs more colours.

[`examples/lambda-invocation/`](../examples/lambda-invocation/README.md) shows how far apart drawings in one deck can be. Do not copy from it. If your page resembles one of them, ask whether the content asked for that.
