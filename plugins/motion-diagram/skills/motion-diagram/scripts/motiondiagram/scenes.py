"""Ready scenes for software subjects. Call one and give it to a card: scene=scenes.nearest_search()

Each shows a mechanism at work, not an icon that moves. They are also the pattern
for new ones: a timeline in seconds, positions worked out from it, parts to draw.
"""
from __future__ import annotations

import math

from . import parts as p
from .scene import scene

# One meaning for each colour, in all scenes: gold is the question or request, violet the model, mint what was
# found and what is right, rose what is wrong. Mint, amber and sky are also what a piece of text is about.
TOPICS = (p.MINT, p.AMBER, p.SKY)


def documents_to_pieces(stroke=p.SKY, mark=p.GOLD):
    """Chunking: a window slides down a document and copies pieces that overlap by one line."""
    widths, top, step = (60, 48, 62, 40, 58, 50, 62, 44, 34), 33, 11.6
    places = [(196, 46), (272, 46), (196, 112), (272, 112)]

    def lines(x, y, first, count, shared):
        return "".join(p.path(f"M{p.n(x)} {p.n(y + i * step)}h{widths[first + i] * .74:.1f}", mark if shared and (first + i) in (2, 4, 6) else stroke, 3.4,
                              stroke_opacity=.95 if shared and (first + i) in (2, 4, 6) else .6) for i in range(count))

    @scene(seconds=6, still=5.2, backdrop=p.DESK, returns="fades")
    def documents_to_pieces(c):
        paper = "#0d1b26"
        page = (p.path("M24 18q0 -5 5 -5H84l18 18V142q0 5 -5 5H29q-5 0 -5 -5Z", stroke, 1.6, paper) + p.path("M84 13v18h18", stroke, 1.6))
        page += "".join(p.path(f"M36 {top + i * step:.1f}h{w * .74:.1f}", stroke, 3.4, stroke_opacity=.6) for i, w in enumerate(widths))
        at = sum(p.ease((c.t - 1.3 - i * 1.1) / .35) for i in range(3))        # which piece the window is on: 0 to 3
        out = [p.rect(30, top - 7 + at * 2 * step, 66, 2 * step + 14, mark, 4, fill_opacity=.1, stroke=mark, sw=2)]
        for i in (2, 4, 6):                         # a line that two pieces share turns gold in the document too
            out.append(p.path(f"M36 {top + i * step:.1f}h{widths[i] * .74:.1f}", mark, 3.4, stroke_opacity=round(.95 * p.ease((c.t - .75 - i / 2 * 1.1) / .3), 3)))
        for i, (x, y) in enumerate(places):
            u = p.ease((c.t - .75 - i * 1.1) / .55)
            if u <= 0:
                continue
            px, py = p.lerp(63, x, u), p.lerp(top + step + i * 2 * step, y, u) - 14 * math.sin(math.pi * u)
            piece = p.rect(-33, -23, 66, 46, paper, 5, stroke=mark if u < 1 else stroke, sw=1.7) + lines(-24, -step, i * 2, 3, True)
            out.append(p.group(piece, px, py, 1 + .06 * math.sin(math.pi * u), opacity=min(1, u * 5)))
        return page, "".join(out)
    return documents_to_pieces


def pieces_to_vectors(stroke=p.VIOLET):
    """Embedding: a model turns each piece into numbers, and the numbers are a place on a map."""
    known = [(226, 44, 0), (286, 62, 1), (238, 122, 2)]
    fresh = [(243, 33, 0), (270, 50, 1), (256, 113, 2)]
    heights = [(12, 5, 9, 15, 7), (6, 14, 10, 4, 12), (15, 9, 4, 11, 6)]

    @scene(seconds=6, still=5.1, backdrop=p.MIND, returns="fades")
    def pieces_to_vectors(c):
        stage = p.chart_field(192, 14, 116, 132, stroke, 23) + "".join(p.token(x, y, k, 6, TOPICS[k], .55) for x, y, k in known)
        glow, out = 0.0, []
        for i, (x, y, k) in enumerate(fresh):
            t = c.t - .35 - i * 1.6
            if t <= 0:
                out.append(p.snippet(32, 124 - i * 37, 44, 26, TOPICS[k]))
                continue
            if t < .7:                                  # into the model
                u = p.ease(t / .7)
                out.append(p.snippet(p.lerp(32, 112, u), p.lerp(124 - i * 37, 80, u), 44, 26, TOPICS[k], opacity=1 - p.ease((t - .5) / .2)))
            glow = max(glow, p.ease((t - .4) / .25) * (1 - p.ease((t - 1.1) / .4)))
            u = p.ease((t - .8) / .75)                  # out as a row of numbers, down to one place
            if 0 < t - .8:
                bars = "".join(p.rect(-14 + 6 * b, -h / 2, 4, h, TOPICS[k], 1) for b, h in enumerate(heights[i]))
                if u < 1:
                    out.append(p.group(bars, p.lerp(112, x, u), p.lerp(80, y, u) - 10 * math.sin(math.pi * u), p.lerp(1.25, .35, p.ease((u - .55) / .45)), opacity=min(1, u * 6)))
                ring = p.span(t, 1.55, .6)
                out.append(p.token(x, y, k, 6.5, TOPICS[k], p.ease((u - .85) / .15), "#ffffff") + (p.ring(x, y, 6 + 13 * ring, TOPICS[k], 1 - ring) if 0 < ring < 1 else ""))
        lit = p.rect(100, 68, 24, 24, stroke, 5, fill_opacity=round(.6 * glow, 3))
        return stage, "".join(out), p.chip(112, 80, 46, stroke) + lit
    return pieces_to_vectors


def nearest_search(found=3, stroke=p.VIOLET, mark=p.GOLD):
    """Vector search: a circle grows around the question until it holds the nearest pieces."""
    crowd = [(130, 38, 0), (98, 66, 0), (161, 80, 0), (180, 42, 0), (92, 118, 0), (226, 34, 1), (252, 54, 1), (214, 66, 1), (280, 30, 1), (290, 70, 1),
             (196, 122, 2), (228, 134, 2), (246, 108, 2), (284, 126, 2)]
    ask = (129, 71)
    near = sorted(range(len(crowd)), key=lambda i: math.dist(ask, crowd[i][:2]))
    reach = math.dist(ask, crowd[near[found - 1]][:2]) + 10

    @scene(seconds=6, still=4.2, backdrop=p.MIND)
    def nearest_search(c):
        stays = 1 - p.ease((c.t - 5.3) / .6)            # the question leaves, the map is as before
        come, grow, link = p.ease((c.t - .2) / .9), p.span(c.t, 1.3, 1.4), p.ease((c.t - 2.9) / .6)
        radius = reach * p.ease(grow)
        stage, out = p.chart_field(48, 12, 256, 136, stroke, 24), []
        for i, (x, y, kind) in enumerate(crowd):
            chosen, away = i in near[:found], math.dist(ask, (x, y))
            hit = p.ease((radius - away + 4) / 8) * stays if chosen and grow > 0 else 0
            faded = .9 - (.58 * p.ease((c.t - 2.6) / .6) * stays if not chosen else 0)
            if link > 0 and chosen:
                end = (p.lerp(ask[0], x, link), p.lerp(ask[1], y, link))
                out.append(p.line([ask, end], mark, 2.2, stroke_opacity=round(stays, 3)))
            out.append(p.token(x, y, kind, 6 + 2.6 * hit, TOPICS[kind], faded) + (p.ring(x, y, 11.5, "#ffffff", hit, 1.8) if chosen else ""))
        if radius > 1:
            out.insert(0, p.circle(*ask, radius, mark, fill_opacity=round(.12 * stays, 3), stroke=mark, sw=2, stroke_opacity=round(stays, 3)))
        qx, qy = p.lerp(26, ask[0], come), p.lerp(136, ask[1], come) - 16 * math.sin(math.pi * come)
        mark_ = p.path("M0 -10L10 0L0 10L-10 0Z", "#0a0a0a", 1.6, mark) + p.path("M-2.6 -2.6a2.7 2.7 0 1 1 3.4 2.6q-.8 .4 -.8 1.6M0 4.6v.2", "#0a0a0a", 1.8)
        out.append(p.group(mark_, qx, qy, 1.15, opacity=min(1, c.t * 4) * stays))
        return stage + "".join(out)
    return nearest_search


def answer_with_sources(without="질문만 입력", with_="질문과 원문 입력", stroke=p.VIOLET, mark=p.GOLD, found=p.MINT):
    """Grounded generation beside the same model without sources: a guess, and an answer that names its pieces."""
    @scene(seconds=6, still=4.6, backdrop=p.MIND, returns="fades")
    def answer_with_sources(c):
        ask, think, write = p.ease((c.t - .3) / .7), c.t - .9, p.span(c.t, 1.6, 1.9)
        glow = p.ease(think / .4) * (1 - .6 * p.ease((c.t - 3.5) / .6))
        judged = p.ease((c.t - 3.7) / .4)
        stage, out = p.path("M160 14V146", p.SUB, 1.2, stroke_dasharray="3 5", stroke_opacity=.4), []
        for side, tint in ((0, p.ROSE), (160, p.MINT)):
            x = side + 80
            stage += p.chip(x, 99, 34, stroke, 0)
            if c.words:
                stage += p.text(x, 24, with_ if side else without, 13.5, tint, 600)
            out.append(p.rect(x - 9, 90, 18, 18, stroke, 5, fill_opacity=round(.6 * glow, 3)))
            text = p.words(12, 14, (78, 54), p.INK if side else tint, write, 13, 3.6) if write > 0 else ""
            if side and write > 0:                      # each claim carries the piece it came from
                for k, (px, py, start) in enumerate(((98, 14, .55), (74, 27, .92))):
                    text += p.rect(px - 4, py - 4.5, 9, 9, found, 2, fill_opacity=round(p.ease((write - start) / .08), 3))
            out.append(p.bubble(x - 57, 33, 114, 38, tint, "left", text, "#171226", p.ease((c.t - 1.3) / .3)))
            verdict = p.tick(x + 57, 33, 13, "#0a0a0a", 1, 2.6) if side else p.cross(x + 57, 33, 8, "#0a0a0a", 2.6)
            out.append(p.group(p.circle(x + 57, 33, 10.5, tint) + verdict, opacity=judged))
            question = p.group(p.path("M0 -8L8 0L0 8L-8 0Z", fill=mark), side + p.lerp(18, 56, ask), p.lerp(142, 104, ask), opacity=min(1, c.t * 3) * (1 - p.ease((ask - .8) / .2)))
            out.append(question)
        for k in range(3):                              # the pieces that were found go in with the question
            u = p.ease((c.t - .35 - .15 * k) / .7)
            x, y = 240 + (k - 1) * 44, 143
            stage += p.path(f"M{x} 131Q{x} 124 {240 + (k - 1) * 9} 122", found, 1.4, stroke_opacity=.5)
            stage += p.snippet(x, y, 36, 22, found, "#0d211a")
            out.append(p.packet(p.lerp(x, 240 + (k - 1) * 9, u), p.lerp(131, 121, u), found, 6, math.sin(math.pi * u)))
        return stage, "".join(out)
    return answer_with_sources


def request_queue(stroke=p.SKY, mark=p.GOLD):
    """A queue takes a burst at once; the worker behind it keeps its own steady pace."""
    arrive = [.10, .24, .38, .52, .66, .80, 2.9, 3.6]
    start, pace = [], .66
    for a in arrive:
        start.append(max(a + .5, start[-1] + pace if start else 0))

    @scene(seconds=6, still=3, backdrop=p.DESK)
    def request_queue(c):
        front, gap, y = 206, 22, 80
        out = [p.path(f"M66 {y - 20}H222M66 {y + 20}H222", stroke, 2, stroke_opacity=.7)]
        out += [p.path(f"M{front - gap * k} {y - 13}v26", stroke, 1, stroke_opacity=.18) for k in range(6)]
        busy = 0.0
        for i, (a, s) in enumerate(zip(arrive, start)):
            if c.t < a:
                continue
            ahead = sum(1 - p.ease((c.t - other) / .3) for other in start[:i])
            seat = front - gap * ahead
            come, go = p.ease((c.t - a) / .5), p.ease((c.t - s) / .3)
            lane = (i % 3 - 1) * 34 * (1 - come)
            x = p.lerp(p.lerp(-12, seat, come), 258, go)
            if go < 1:
                out.append(p.packet(x, y + lane, mark, 14, 1 - p.ease((go - .7) / .3)))
            work = c.t - s - .2
            busy = max(busy, p.clamp(work / .08) * p.clamp((pace - .06 - work) / .08))
            done = p.span(c.t, s + .2 + pace * .8, .5)
            if 0 < done < 1:
                out.append(p.packet(p.lerp(276, 328, done), y, p.MINT, 11, 1 - done * .3))
        turn = 360 * 8 * c.u
        gear = p.group("".join(p.group(p.rect(-2.6, -13.5, 5.2, 7, stroke, 1.4), turn=k * 60) for k in range(6)) + p.circle(0, 0, 8.6, "none", stroke=stroke, sw=4), turn=turn if busy else 0)
        out.append(p.rect(238, y - 32, 52, 64, "#0d1b26", 8, stroke=stroke, sw=2) + p.rect(238, y - 32, 52, 64, mark, 8, fill_opacity=round(.16 * busy, 3)) + p.group(gear, 264, y))
        waiting = sum(1 for a, s in zip(arrive, start) if a + .5 <= c.t < s)
        out += [p.rect(front - 6 - gap * k, y + 32, 12, 4, mark if k < waiting else stroke, 2, fill_opacity=.9 if k < waiting else .22) for k in range(6)]
        return "".join(out)
    return request_queue


def tool_call(tools=("search", "calculator", "database"), use=(0, 1), stroke=p.VIOLET, mark=p.GOLD):
    """Tool use: the model writes a request, the tool runs, and the result goes back into the model."""
    spots = [(252, 80 + (k - (len(tools) - 1) / 2) * 48) for k in range(len(tools))]
    part = 3.0

    @scene(seconds=part * len(use), still=part * len(use) - .8, backdrop=p.MIND)
    def tool_call(c):
        turn, t = int(c.t // part) % len(use), c.t % part
        out, home = [], (78, 80)
        for k, (kind, (x, y)) in enumerate(zip(tools, spots)):
            chosen = k == use[turn]
            seen = p.ease(t / .3) * (1 - p.ease((t - 2.6) / .3)) if chosen else 0
            bend = [(home[0] + 32, 80), (160, 80), (182, y), (x - 24, y)]
            out.append(p.line(bend, stroke, 1.6, stroke_opacity=.3) + (p.line(bend, mark, 2, stroke_opacity=round(seen, 3)) if seen > .01 else ""))
            running = p.ease((t - .95) / .2) * (1 - p.ease((t - 1.75) / .2)) if chosen else 0
            out.append(p.tool(kind, x, y, 40, mark, running, 540 * p.span(t, .95, 1.0)))
            if chosen and .3 < t < .95:                 # the request: a small form with two fields
                px, py = p.along(bend, p.ease((t - .3) / .65))
                out.append(p.group(p.rect(-11, -8, 22, 16, "#1d1710", 3, stroke=mark, sw=1.6) + p.path("M-6 -2.5h5M-6 3h11", mark, 2.2), px, py))
            if chosen and 1.8 < t < 2.5:                # the result
                px, py = p.along(bend, 1 - p.ease((t - 1.8) / .7))
                out.append(p.snippet(px, py, 28, 19, p.MINT, "#0d211a"))
        think = max(p.ease(t / .25) * (1 - p.ease((t - .35) / .3)), p.ease((t - 2.3) / .25) * (1 - p.ease((t - 2.75) / .25)))
        return "".join(out) + p.chip(*home, 58, stroke, think)
    return tool_call


def agent_loop(rounds=3, names=("추론", "행동", "관찰"), stroke=p.ROSE, mark=p.GOLD):
    """Think, act, observe, and again, until every item of the goal is done."""
    part, middle, r = 1.7, (104, 82), 50
    spots = [(middle[0] + r * math.cos(a), middle[1] + r * math.sin(a)) for a in (math.radians(d) for d in (-90, 30, 150))]

    @scene(seconds=part * rounds + .9, still=part * rounds + .2, backdrop=p.DESK, returns="fades")
    def agent_loop(c):
        at = min(c.t / part, rounds)
        angle = -90 + 360 * (at % 1 if at < rounds else 0)
        near = [max(0.0, 1 - abs(((at * 3 - k) + 1.5) % 3 - 1.5) * 2) if at < rounds else 0 for k in range(3)]
        stage = p.circle(*middle, r, "none", stroke=stroke, sw=2.4, stroke_opacity=.35)
        icons = [p.chip(0, 0, 27, p.VIOLET, .3), p.tool("code", 0, 0, 34, p.SKY), p.group(p.eye(0, 0, 0, p.MINT), scale=.72)]
        out, front = [], ""
        if at < rounds:
            for k in range(9):                          # a comet that runs round the ring
                a = math.radians(angle - k * 5)
                out.append(p.circle(middle[0] + r * math.cos(a), middle[1] + r * math.sin(a), 5 - k * .45, mark, fill_opacity=round(.95 - k * .1, 2)))
        for (x, y), icon, glow in zip(spots, icons, near):
            out.append(p.circle(x, y, 23.5, mark, fill_opacity=round(.9 * glow, 3)))
            front += p.circle(x, y, 21, "#15120f", stroke=stroke, sw=1.8, stroke_opacity=.6) + p.group(icon, x, y)
        if c.words:
            for (x, y), words, dx, dy, anchor in zip(spots, names, (30, 30, -29), (4, 5, 5), ("start", "start", "end")):
                stage += p.text(x + dx, y + dy, words, 13, c.sub, 600, anchor)
        done = [p.ease((c.t - part * (k + 1) + .25) / .3) for k in range(rounds)]
        goal = p.rect(218, 26, 84, 112, "#0f0c09", 7, stroke=mark, sw=1.6)
        for k in range(rounds):
            y = 52 + k * 28
            goal += p.rect(230, y - 8, 16, 16, "none", 3, stroke=p.SUB, sw=1.5) + p.path(f"M254 {y}h{(34, 26, 31, 28)[k % 4]}", p.SUB, 3, stroke_opacity=.6)
            out.append(p.path(f"M233 {y}l4 5l9 -12", p.MINT, 3.2, stroke_opacity=round(done[k], 3)))
        return stage + goal, "".join(out), front
    return agent_loop


def scale_servers(stroke=p.SKY, mark=p.GOLD):
    """Scaling out: when the load passes the line, another server joins and the load is shared."""
    @scene(seconds=6, still=3.7, backdrop=p.DESK)
    def scale_servers(c):
        demand = .28 + .5 * (.5 - .5 * math.cos(p.TAU * c.u))                   # of three servers together
        second = p.ease((c.t - 1.1) / .5) * (1 - p.ease((c.t - 5.2) / .5))
        third = p.ease((c.t - 1.9) / .5) * (1 - p.ease((c.t - 4.3) / .5))
        load = p.clamp(demand * 3 / (1 + second + third), 0, 1)
        out, seen = [], (1.0, second, third)
        for k, (y, on) in enumerate(zip((80, 34, 126), seen)):
            if on > .01:
                out.append(p.server(220, y - 18, 76, 36, stroke, load, c.turn(4, k * .3), on))
            else:
                out.append(p.rect(220, y - 18, 76, 36, "none", 5, stroke=stroke, sw=1.2, stroke_dasharray="4 4", stroke_opacity=.3))
        ways = [[(150, 80), (180, 80), (180, y), (218, y)] for y in (80, 34, 126)]
        out += [p.line(way, stroke, 1.6, stroke_opacity=round(.15 + .4 * on, 3)) for way, on in zip(ways, seen)]
        stream = 24                                     # requests in one loop; each picks a server that is there
        for k in range(stream):
            born = 6 * (k + .5 + .32 * math.sin(p.TAU * (k + .5) / stream) * stream / p.TAU * .9) / stream
            u = ((c.t - born) % 6) / 1.1
            if u >= 1:
                continue
            here = [i for i, on in enumerate(((True), 1.7 < born + .5 < 5.1, 2.5 < born + .5 < 4.2)) if on]
            way = [(8, 80 + (k % 3 - 1) * 12), (120, 80 + (k % 3 - 1) * 12), *ways[here[k % len(here)]]]
            x, y = p.along(way, u)
            out.append(p.packet(x, y, mark, 9, min(1, u * 8, (1 - u) * 8)))
        balance = p.path("M138 62L156 80L138 98L120 80Z", stroke, 2, "#0d1b26") + p.path("M130 80h16m-5 -5l5 5l-5 5", stroke, 2.4)
        return "".join(out) + balance
    return scale_servers


def context_window(stroke=p.SKY, mark=p.GOLD):
    """A model reads only what fits in its window; as talk goes on, the oldest part falls out."""
    @scene(seconds=6, still=4.8, backdrop=p.DESK)
    def context_window(c):
        step, count, out = 27, 4, []
        moved = sum(p.ease((c.t - .5 - 1.5 * i) / .5) for i in range(count))    # whole steps, so the talk goes on
        for k in range(9):
            place = k - (moved % 2)                     # user and model take turns: two steps repeat
            y = 16 + place * step
            if not -26 < y < 170:
                continue
            user, inside = k % 2 == 0, p.clamp((y - 28) / 12) * p.clamp((142 - y) / 10)
            tint, w = (stroke if user else mark), (84 if user else 104)
            x = 34 if user else 206 - w
            line = p.words(x + 10, y + 10, (w - 20,), tint, 1, 8, 3)
            out.append(p.group(p.rect(x, y, w, 20, "#12181d", 8, stroke=tint, sw=1.5) + line, opacity=.16 + .84 * inside))
        frame = p.rect(20, 36, 200, 111, "none", 10, stroke=p.VIOLET, sw=2.2) + p.rect(20, 36, 200, 111, p.VIOLET, 10, fill_opacity=.06)
        link = p.path("M222 91h20", p.VIOLET, 2.4) + p.packet(222 + 18 * c.turn(6), 91, p.VIOLET, 7, math.sin(math.pi * c.turn(6)))
        return "".join(out) + frame + link + p.chip(272, 91, 46, p.VIOLET, .3 + .4 * c.wave(4))
    return context_window


def aws_service(name, mark=p.GOLD):
    """One AWS service as a part of an architecture: its official icon stands still, and a line round it is drawn while the service is told. For a square open picture."""
    p.aws_icon(name, 0, 0)                              # a wrong name is told when the file is read

    @scene(seconds=4, still=3, backdrop=None, size=(140, 140))
    def aws_service(c):
        corners = [(70, 8), (132, 8), (132, 132), (8, 132), (8, 8), (70, 8)]
        seen = p.between(c.t, .2, 2.4, .3)
        return p.aws_icon(name, 70, 70, 96) + (p.group(p.draw_line(corners, p.ease(p.span(c.t, .3, 1.6)), mark, 3), opacity=seen) if seen > 0 else "")
    return aws_service
