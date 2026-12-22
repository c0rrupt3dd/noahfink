"""Kaufmännische Schule Öhringen: ring, hall and pavilions traced from survey and aerial image."""
import math

import numpy as np
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from kit import SOURCE, Model, Wall, disc, path, rectangle, unit

PALETTE = {
    'white': '#e8e8e4', 'concrete': '#9c9990', 'joint': '#84817a', 'underside': '#4a4f54', 'floor': '#8b8f94', 'metal': '#9aa1a7', 'steel': '#6c7379', 'blind': '#b4b9bd',
    'cream': '#ddd6b4', 'sage': '#b3bf90', 'mist': '#c9d8d8', 'yellow': '#c9a53c', 'blue': '#41589c', 'red': '#a4473a',
    'sun': '#e8a01c', 'azure': '#2f52c0', 'mint': '#8fd6ae', 'haze': '#8fbcdc', 'rust': '#cc3f1e', 'lime': '#c6cc3a',
    'door': '#33373c', 'wood': '#b58a50', 'planted': '#5d6a44', 'gravel': '#8d8984', 'sheet': '#cfd3d6', 'lawn': '#566042', 'paving': '#9b968c', 'asphalt': '#5f5f61',
    'trunk': '#4b4038', 'leaf': '#566f3b', 'glazing': '#26313a', 'glass': '#26313a', 'clear': '#26313a',
}
CX, CZ = -14.2, 12.4
OUTER, INNER = 40, 30
START, END = 119, -95.5
TOP = 11.9
# Storeys on the courtyard side: glazing from the parapet to the band above.
FIRST, SECOND = (4.45, 7.55), (8.65, 11.2)
# The ring is open below between these angles; the lower storey ends before the southern tip.
PASSAGE, LOWER_END = (-6, 42), -79
# Corridor walls painted by Erich Wiesner, as (colour, metres) along the ring.
CORRIDOR = [('sun', 2.9), ('azure', 2.3), ('door', 1.2), ('mint', 2.7), ('rust', 2.5), ('haze', 1.7), ('door', 1.1),
            ('sun', 3), ('door', 1.1), ('mint', 2.2), ('haze', 2.4), ('rust', 1.6), ('lime', 2.6)]
# Terrain model heights in centimetres on a 2 m grid, 84 m around the centre.
GROUND = np.loadtxt(SOURCE / 'ksoe-ground.csv', delimiter=',') / 100
# Pixel position and radius in the aerial image, height from the surface model.
TREES = [
    (440, 90, 45, 8.4), (350, 150, 40, 12.3), (320, 240, 60, 11.1), (350, 300, 45, 10.7), (490, 180, 40, 8.7),
    (510, 240, 35, 7.9), (510, 300, 30, 7.9), (510, 370, 35, 10.2), (670, 110, 45, 11.3), (665, 200, 50, 9.6),
    (650, 330, 38, 9.7), (800, 180, 50, 11.6), (870, 150, 48, 12.2), (870, 60, 40, 12.4), (1010, 210, 30, 9.1),
    (1035, 290, 28, 6.8), (990, 480, 45, 12.6), (1040, 555, 34, 12.2), (920, 590, 34, 13.5), (1050, 710, 35, 13.3),
    (1130, 760, 38, 13.0), (1190, 830, 48, 13.0), (520, 780, 48, 13.7), (420, 820, 45, 15.3), (615, 820, 36, 12.9),
    (575, 635, 25, 2.6), (705, 765, 18, 5.8), (340, 1020, 36, 8.0), (390, 985, 34, 16.1), (210, 810, 45, 9.9),
    (300, 840, 35, 9.4), (900, 1160, 52, 10.2), (1000, 1120, 40, 10.7), (1080, 1100, 36, 10.0), (1020, 980, 38, 10.3),
    (1190, 980, 45, 9.9), (925, 1030, 38, 10.2), (500, 1180, 34, 11.7), (400, 1280, 48, 10.4), (330, 1200, 42, 9.9),
    (80, 1030, 50, 11.3), (170, 1130, 42, 7.3), (485, 1300, 42, 9.7), (700, 1310, 42, 6.7), (1005, 785, 22, 11.5),
    (1100, 970, 28, 10.8),
]


def polar(radius, degrees):
    a = math.radians(degrees)
    return np.array([CX + radius * math.cos(a), CZ - radius * math.sin(a)])


def arc(r0, r1, start, end, steps=90):
    angles = np.linspace(start, end, steps + 1)
    return Polygon([*[polar(r1, a) for a in angles], *[polar(r0, a) for a in reversed(angles)]])


def pane(wall, y0, y1, model, chance=.3, frame='metal', split=True, colour=None):
    """One curtain wall bay between two mullions."""
    d = -.18
    n = wall.length
    wall.rect('glass', .05, n - .05, y0, y1, d)
    wall.rect(frame, 0, .07, y0, y1, 0)
    wall.model.quad(frame, wall.at(.07, y0), wall.at(.07, y1), wall.at(.07, y1, d), wall.at(.07, y0, d))
    wall.rect(frame, 0, n, y0, y0 + .08, d + .05)
    wall.rect(frame, 0, n, y1 - .08, y1, d + .05)
    if split:
        wall.rect(frame, 0, n, y0 + (y1 - y0) * .32, y0 + (y1 - y0) * .32 + .06, d + .05)
    if colour:
        wall.rect(colour, .1, n - .1, y0 + .1, y0 + (y1 - y0) * .62, d + .02)
    elif model.random.random() < chance:
        drop = model.random.choice([.35, .6, 1, 1])
        wall.rect('blind', .08, n - .06, y1 - (y1 - y0) * drop, y1, d + .09)


def ground(x, z):
    """Height of the terrain, kept below the ring where the survey interpolates through the building."""
    u, v = np.clip((x + 84) / 2, 0, 83.999), np.clip((z + 84) / 2, 0, 83.999)
    i, j = int(u), int(v)
    u, v = u - i, v - j
    y = (GROUND[j, i] * (1 - u) + GROUND[j, i + 1] * u) * (1 - v) + (GROUND[j + 1, i] * (1 - u) + GROUND[j + 1, i + 1] * u) * v
    return min(y, 3.8) if INNER - .5 < math.hypot(x - CX, z - CZ) < OUTER + .5 else y


def corridor(model, r, low, high, end, shift):
    """Painted wall, floor and ceiling behind the courtyard glazing."""
    length = math.radians(1) * r
    angle, i = START, shift
    while angle > end:
        colour, metres = CORRIDOR[i % len(CORRIDOR)]
        until = max(end, angle - metres / length)
        for k in range(2):
            a0, a1 = angle + (until - angle) * k / 2, angle + (until - angle) * (k + 1) / 2
            wall = Wall(model, polar(r, a0), polar(r, a1), polar(0, a0) - polar(1, a0))
            wall.rect(colour, 0, wall.length, low, low + 2.1)
            wall.rect('glazing', 0, wall.length, low + 2.1, high, -.02)
            wall.rect('white', 0, wall.length, low + 2.07, low + 2.15, .03)
        angle, i = until, i + 1
    model.flat('floor', arc(INNER, r, end, START), low)
    model.flat('white', arc(INNER, r, end, START), high)


def courtyard_side(model):
    """White bands and full glazing towards the courtyard."""
    bays = 66
    step = (END - START) / bays
    corridor(model, INNER + 2.5, 4, 7.6, LOWER_END, 0)
    corridor(model, INNER + 2.5, 7.95, 11.25, END, 5)
    for i in range(bays):
        a0, a1 = START + step * i, START + step * (i + 1)
        middle = (a0 + a1) / 2
        wall = Wall(model, polar(INNER, a0), polar(INNER, a1), polar(0, middle) - polar(1, middle))
        n = wall.length
        open_below = PASSAGE[0] < middle < PASSAGE[1]
        sill = 5.75 if middle < 21 else FIRST[0]
        if middle > LOWER_END:
            if 21 <= middle < PASSAGE[1]:
                sill = 4.05
                wall.ledge('underside', 0, n, 3.45, 4.05, -.25, -.6)
            else:
                wall.ledge('white', 0, n, 3.9, sill, .08, -.3)
        for (y0, y1), shown in [((sill, FIRST[1]), middle > LOWER_END), (SECOND, True)]:
            if not shown:
                continue
            split = FIRST[0] + 2.02 if y0 < 8 else y0 + (y1 - y0) * .55
            for low, high in [(y0, split), (split, y1)]:
                wall.rect('clear', .04, n - .04, low, high, -.06)
            for y in (y0 + .03, split, y1 - .03):
                model.beam('white', wall.at(0, y, -.04), wall.at(n, y, -.04), .1, .07)
            model.beam('white', wall.at(0, y0, -.02), wall.at(0, y1, -.02), .08, .14)
            if i % 4 == 1:
                # Tilted ventilation light in the upper row.
                for t0, y, t1, z in [(.1, split + .1, n - .1, split + .1), (.1, y1 - .12, n - .1, y1 - .12),
                                     (.1, split + .1, .1, y1 - .12), (n - .1, split + .1, n - .1, y1 - .12)]:
                    model.beam('metal', wall.at(t0, y, .02), wall.at(t1, z, .02), .06)
            model.beam('wood', wall.at(0, y0 + .55, -.25), wall.at(n, y0 + .55, -.25), .06)
        wall.ledge('white', 0, n, FIRST[1], SECOND[0], .08, -.3)
        wall.ledge('white', 0, n, SECOND[1], TOP + .1, .1, -.5)
        wall.rect('joint', 0, .03, FIRST[1], SECOND[0], .09)
        if i % 3 == 0:
            x, z = polar(INNER + 1.1, a0)
            for y0, y1, shown in [(4, 7.6, middle > LOWER_END), (7.95, 11.25, True)]:
                if shown:
                    model.lathe('concrete', x, z, [(.2, y0), (.2, y1)], 10)
        if (middle >= PASSAGE[1] and middle < 86) or middle <= PASSAGE[0] and middle > LOWER_END:
            low = Wall(model, polar(INNER + .25, a0), polar(INNER + .25, a1), wall.out)
            for y0, y1 in [(.1, 2.55), (2.55, 3.9)]:
                low.rect('clear' if middle > 0 else 'glazing', .04, low.length - .04, y0, y1)
                model.beam('white', low.at(0, y1), low.at(low.length, y1), .1, .08)
            model.beam('white', low.at(0, 0), low.at(0, 3.9), .09, .14)
    # Hall wall behind the lower glazing and the yellow wall beside the passage.
    for k in range(12):
        a0, a1 = 86 - (86 - PASSAGE[1]) * k / 12, 86 - (86 - PASSAGE[1]) * (k + 1) / 12
        back = Wall(model, polar(INNER + 4, a0), polar(INNER + 4, a1), polar(0, a0) - polar(1, a0))
        back.rect('white' if k % 3 else 'lime', 0, back.length, 0, 3.9)
    model.flat('floor', arc(INNER + .25, INNER + 4, PASSAGE[1], 86), .04)
    for angle, colour, sign in [(PASSAGE[1], 'lime', -1), (PASSAGE[0], 'concrete', 1)]:
        side = Wall(model, polar(INNER + .3, angle), polar(OUTER - .8, angle), (polar(35, angle + 1) - polar(35, angle)) * sign)
        side.rect(colour, 0, side.length, 0, 3.9)


def street_side(model):
    """Coloured parapet, two glazed floors, walkway and canopy blades."""
    bays = 90
    step = (END - START) / bays
    for i in range(bays):
        a0, a1 = START + step * i, START + step * (i + 1)
        middle = (a0 + a1) / 2
        out = polar(1, middle) - polar(0, middle)
        outer = Wall(model, polar(OUTER, a0), polar(OUTER, a1), out)
        n = outer.length
        colour = ['cream', 'cream', 'sage', 'mist', 'cream', 'sage'][(i // 7) % 6]
        group = (i // 4) * 7 % 5
        if middle > LOWER_END:
            outer.ledge(colour, .02, n - .02, 3.9, 4.95, .06)
            pane(outer, 4.95, 7.5, model, .12 if group else .9)
        outer.rect('mist', 0, n, 7.5, 8.15)
        pane(outer, 8.15, 11.15, model, .1 if group != 2 else .9)
        outer.ledge('white', 0, n, 11.15, TOP, .1, -.5)
        for f0, f1 in [(.15, .5), (.62, .97)]:
            model.quad('sheet', outer.at(0, 7.72, f0), outer.at(n, 7.72, f0), outer.at(n, 7.72, f1), outer.at(0, 7.72, f1))
        model.beam('steel', outer.at(0, 7.68), outer.at(0, 7.68, 1.05), .07, .12)
        model.beam('steel', outer.at(0, 7.7, 1), outer.at(0, 8.7, 1), .05)
        for y in (8.1, 8.4, 8.7):
            model.beam('steel', outer.at(0, y, 1), outer.at(n, y, 1), .035)
        for f in (0, 1, 2, 3):
            f0, f1 = .1 + f * .62, .56 + f * .62
            model.quad('sheet', outer.at(.04, 11.5 + f0 * .32, f0), outer.at(n - .04, 11.5 + f0 * .32, f0),
                       outer.at(n - .04, 11.5 + f1 * .32, f1), outer.at(.04, 11.5 + f1 * .32, f1))
        model.beam('steel', outer.at(0, 11.45), outer.at(0, 12.28, 2.55), .07, .14)
        if LOWER_END < middle < PASSAGE[0] or PASSAGE[1] < middle < 74:
            low = Wall(model, polar(37.4, a0), polar(37.4, a1), out)
            if group in (0, 1, 3) and middle < -22:
                low.rect('blind', 0, low.length, 0, 3.9)
                for y in np.arange(.35, 3.8, .35):
                    low.rect('steel', 0, low.length, y, y + .04, .01)
                low.rect('steel', 0, .07, 0, 3.9, .03)
            else:
                pane(low, .1, 3.9, model, 0)
        if i % 5 == 2:
            height = 3.9 if middle > LOWER_END else 7.5
            for r in (38.9, 31.4):
                x, z = polar(r, middle)
                model.lathe('concrete', x, z, [(.25, 0), (.25, height)], 14)


def ring(model):
    courtyard_side(model)
    street_side(model)
    model.flat('white', arc(INNER, OUTER, START, LOWER_END), 3.9)
    model.flat('underside', arc(INNER + .6, OUTER - .3, *PASSAGE), 3.45)
    model.flat('azure', arc(INNER, OUTER, LOWER_END, END), 7.5)
    model.flat('gravel', arc(INNER + .5, OUTER - .5, START, END), TOP - .35)
    for r in (INNER + .5, OUTER - .5):
        for a in range(90):
            step = (END - START) / 90
            p, q = polar(r, START + step * a), polar(r, START + step * (a + 1))
            model.quad('white', (p[0], TOP - .35, p[1]), (q[0], TOP - .35, q[1]), (q[0], TOP + .1, q[1]), (p[0], TOP + .1, p[1]))
    # The ends are glazed like the long sides.
    for angle, sign, lower in [(START, 1, True), (LOWER_END, -1, True), (END, -1, False)]:
        out = (polar(35, angle + .5) - polar(35, angle)) * sign
        for i in range(6):
            wall = Wall(model, polar(INNER + i * 10 / 6, angle), polar(INNER + (i + 1) * 10 / 6, angle), out)
            if lower:
                wall.ledge('white', 0, wall.length, 3.9, FIRST[0], .08)
                pane(wall, *FIRST, model, .2, 'white')
            if angle != LOWER_END:
                wall.ledge('white', 0, wall.length, 7.5, SECOND[0], .08)
                pane(wall, *SECOND, model, .2, 'white')
                wall.ledge('white', 0, wall.length, SECOND[1], TOP + .1, .1, -.3)
    # Roof hatch, vents and the light gravel around the drains, from the aerial image.
    model.prism('sheet', rectangle((-15.9, -21.6), 0, 2, 2.6), TOP - .35, TOP + .9)
    for x, z in [(-8.8, -20.2), (0, -17.3), (8.9, -10.7), (16.1, 22.7), (9.1, 37.7)]:
        model.lathe('metal', x, z, [(.18, TOP - .35), (.18, TOP + .4), (.3, TOP + .4), (0, TOP + .65)], 8)
    for x, y in [(503, 508), (634, 503), (697, 525), (755, 555), (805, 600), (842, 657), (868, 715)]:
        spot = Polygon([(x / 8.75 - 80 + (1 + .25 * math.cos(k * 2.1)) * math.cos(k * math.pi / 6),
                         y / 8.75 - 80 + (1 + .25 * math.cos(k * 2.1)) * math.sin(k * math.pi / 6)) for k in range(12)])
        model.flat('concrete', spot, TOP - .33)


def hall(model):
    """Glazed triangular hall under one inclined roof."""
    tip, north, south = np.array([-35.4, 26.3]), np.array([14.9, 13.5]), np.array([2.5, 45.4])
    base = (north + south) / 2
    axis = unit(base - tip)
    # Plane fitted to the surface model: lowest beside the ring, highest at the southern corner.
    height = lambda p: 8.6 + .325 * (p[1] - 20) - .11 * p[0]
    curve = [north, np.array([13.6, 20]), np.array([12, 27.5]), np.array([8.2, 34.5]), south]
    outline = Polygon([tip, *curve])
    strip = Polygon([(4.7, 14.5), (1.2, 15.4), (-14.8, 36.6), (-10.6, 39.2)])
    for shape, m in [(outline.difference(strip), 'sheet'), (outline.intersection(strip), 'glazing')]:
        model.fill(m, shape, lambda x, z: (x, height((x, z)) + .28, z))
    model.fill('white', outline, lambda x, z: (x, height((x, z)) - .28, z))
    edge = list(outline.exterior.coords)
    for a, b in zip(edge, edge[1:]):
        model.quad('white', (a[0], height(a) - .28, a[1]), (b[0], height(b) - .28, b[1]),
                   (b[0], height(b) + .3, b[1]), (a[0], height(a) + .3, a[1]))
    # Standing seams and glazing bars.
    side = np.array([-axis[1], axis[0]])
    for s in np.arange(-22, 22, 1.5):
        line = Polygon([base + side * s - axis * 70, base + side * s + axis * 30, base + side * (s + .07) + axis * 30,
                        base + side * (s + .07) - axis * 70]).intersection(outline.buffer(-.1))
        model.fill('metal', line, lambda x, z: (x, height((x, z)) + .33, z))
    for s in np.linspace(.04, .96, 17):
        p = np.array([4.7, 14.5]) * (1 - s) + np.array([-10.6, 39.2]) * s
        q = np.array([1.2, 15.4]) * (1 - s) + np.array([-14.8, 36.6]) * s
        model.beam('white', (p[0], height(p) + .36, p[1]), (q[0], height(q) + .36, q[1]), .22, .12)
    walls = [np.array(p) for p in [(-28.5, 25.7), (11.3, 15.8), (11.3, 28), (3.2, 40.5)]]
    middle = np.mean(walls, axis=0)
    for a, b in zip(walls, walls[1:] + walls[:1]):
        out = np.array([b[1] - a[1], a[0] - b[0]])
        if np.dot(out, (a + b) / 2 - middle) < 0:
            out = -out
        count = max(1, round(np.linalg.norm(b - a) / 1.7))
        for i in range(count):
            p, q = a + (b - a) * i / count, a + (b - a) * (i + 1) / count
            wall = Wall(model, p, q, out)
            tops = height(p) - .28, height(q) - .28
            model.quad('glazing', wall.at(0, 0), wall.at(wall.length, 0), wall.at(wall.length, tops[1]), wall.at(0, tops[0]))
            model.beam('white', wall.at(0, 0, .06), wall.at(0, tops[0], .06), .1, .16)
            for y in np.arange(1.3, min(tops), 1.9):
                wall.rect('white', 0, wall.length, y, y + .07, .05)


def stair_tower(model):
    """Glazed stair leaning out of the ring towards the south, on a concrete foot and one column."""
    west, middle, east = 5.15, 7.15, 9.2
    north, foot, head = -10.2, -.3, 2
    top = lambda t: 8.8 + 1.3 * t
    along = lambda t, y, y0=0.: (north + (foot - north) * t) + (head - foot) * t * y / 10.1
    # West side: posts fan out, rails fan up, the lower edge follows the stair.
    base = lambda t: float(np.interp(t, [0, .2, .74, 1], [0, 0, 2.6, 2.6]))
    levels = (.3, .54, .78)
    point = lambda x, t, y: (x, y, along(t, y))
    rail = lambda t, f: 2.6 * t + (top(t) - 2.6 * t) * f
    n = 8
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        for f0, f1 in zip((0, *levels), (*levels, 1)):
            a, b = [max(base(t), rail(t, f0) if f0 else 0) for t in (t0, t1)]
            model.quad('clear', point(west, t0, a), point(west, t1, b), point(west, t1, rail(t1, f1)), point(west, t0, rail(t0, f1)))
            if f0 and rail(t1, f0) > base(t1):
                model.beam('metal', point(west, t0, rail(t0, f0)), point(west, t1, rail(t1, f0)), .08, .06)
        model.beam('metal', point(west, t0, base(t0)), point(west, t0, top(t0)), .09, .16)
        model.beam('metal', point(west, t0, top(t0)), point(west, t1, top(t1)), .2, .16)
        model.beam('underside', point(west, t0, base(t0)), point(west, t1, base(t1)), .16, .26)
        model.quad('underside', point(west, t0, base(t0) - .1), point(west, t1, base(t1) - .1),
                   point(middle, t1, base(t1) - .1), point(middle, t0, base(t0) - .1))
        # Glass roof of the lower flight, and the sheet wall that rises to the upper one.
        model.quad('clear', point(west, t0, top(t0)), point(west, t1, top(t1)), point(middle, t1, top(t1)), point(middle, t0, top(t0)))
        model.beam('metal', point(west, t0, top(t0)), point(middle, t0, top(t0)), .08)
    high = lambda t: 11.15 - 1.05 * t
    t0 = .16
    model.quad('sheet', point(middle, t0, top(t0)), point(middle, 1, top(1)), point(middle, 1, high(1) + .02), point(middle, t0, high(t0)))
    # East side and roof start where the ring curves away.
    start = .4
    for i in range(5):
        a, b = start + (1 - start) * i / 5, start + (1 - start) * (i + 1) / 5
        low = lambda t: 3.6 - (t - start) / (1 - start)
        for f0, f1 in zip((0, *levels), (*levels, 1)):
            y = lambda t, f: low(t) + (high(t) - low(t)) * f
            model.quad('clear', point(east, a, y(a, f0)), point(east, b, y(b, f0)), point(east, b, y(b, f1)), point(east, a, y(a, f1)))
            model.beam('metal', point(east, a, y(a, f0)), point(east, b, y(b, f0)), .08, .06)
        model.beam('metal', point(east, a, low(a)), point(east, a, high(a)), .09, .16)
        model.beam('metal', point(east, a, high(a)), point(east, b, high(b)), .16, .12)
        model.quad('underside', point(middle, a, low(a) - .1), point(middle, b, low(b) - .1), point(east, b, low(b) - .1), point(east, a, low(a) - .1))
    for i in range(8):
        a, b = t0 + (1 - t0) * i / 8, t0 + (1 - t0) * (i + 1) / 8
        reach = lambda t: min(east, CX + math.sqrt(max(0, INNER ** 2 - (along(t, high(t)) - CZ) ** 2)))
        model.quad('clear', point(middle, a, high(a)), point(middle, b, high(b)), point(reach(b), b, high(b)), point(reach(a), a, high(a)))
        model.beam('metal', point(middle, a, high(a)), point(reach(a), a, high(a)), .08)
    # South face with its heavy frame.
    for f0, f1 in zip((0, .25, .5, .74), (.25, .5, .74, 1)):
        y0, y1 = 2.6 + 7.5 * f0, 2.6 + 7.5 * f1
        for x0, x1 in [(west, middle), (middle, east)]:
            model.quad('clear', point(x0, 1, y0), point(x1, 1, y0), point(x1, 1, y1), point(x0, 1, y1))
        model.beam('metal', point(west, 1, y0), point(east, 1, y0), .1, .24 if f0 in (0, .5) else .08)
    model.beam('sheet', point(west, 1, 10.1), point(east, 1, 10.1), .3, .24)
    for x, width in [(west, .26), (middle, .1), (east, .26)]:
        model.beam('sheet' if width > .2 else 'metal', point(x, 1, 2.5), point(x, 1, 10.2), width, .2)
    model.beam('sheet', (west, 0, north), (west, 8.9, north), .22, .3)
    # Two flights per storey with landings at the south end.
    lanes = (west + .2, middle - .1), (middle + .1, east - .2)
    for lane, z0, y0, z1, y1 in [(0, -8.3, 0, -3.1, 2.7), (1, -3.1, 2.7, -6, 4), (0, -8.3, 4, -2.7, 6.1), (1, -2.7, 6.1, -6, 7.95)]:
        x0, x1 = lanes[lane]
        steps = round((y1 - y0) / .17)
        for k in range(steps):
            z, y = z0 + (z1 - z0) * (k + .5) / steps, y0 + (y1 - y0) * (k + 1) / steps
            model.prism('white', rectangle(((x0 + x1) / 2, z), 0, x1 - x0, abs(z1 - z0) / steps + .02), y - .17, y)
        model.quad('concrete', (x0, y0 - .2, z0), (x1, y0 - .2, z0), (x1, y1 - .3, z1), (x0, y1 - .3, z1))
        for x in (x0, x1):
            model.quad('concrete', (x, y0 - .2, z0), (x, y0 + .1, z0), (x, y1, z1), (x, y1 - .3, z1))
            model.beam('wood', (x, y0 + 1, z0), (x, y1 + 1, z1), .06)
            for k in range(6):
                z, y = z0 + (z1 - z0) * k / 5, y0 + (y1 - y0) * k / 5
                model.beam('steel', (x, y, z), (x, y + 1, z), .035)
    for y, z0, z1 in [(2.7, -3.1, -.4), (6.1, -2.7, .6)]:
        model.prism('white', Polygon([(west + .1, z0), (east - .1, z0), (east - .1, z1), (west + .1, z1)]), y - .22, y)
    for y in (4, 7.95):
        model.prism('white', Polygon([(west + .1, -10.4), (middle, -8.9), (east - .1, -6.6), (east - .1, -5.9), (middle, -5.9),
                                      (middle, -8.2), (west + .1, -8.2)]), y - .22, y)
    # Wedge-shaped foot and the column below the overhang.
    outline = [(-6.3, 0), (-3.9, 0), (-3, 2.35), (-3.6, 2.35), (-6.9, .65)]
    for x in (5.35, 6.95):
        model.fill('concrete', Polygon(outline), lambda z, y, x=x: (x, y, z))
    for (za, ya), (zb, yb) in zip(outline, outline[1:] + outline[:1]):
        model.quad('concrete', (5.35, ya, za), (6.95, ya, za), (6.95, yb, zb), (5.35, yb, zb))
    model.lathe('concrete', 8.5, -.9, [(.2, 0), (.2, 2.6)], 14)


def leaning_wall(model):
    """Concrete wall leaning back against the ring, with a flat roof behind it."""
    foot = lambda x: (x, ground(x, -15.1 + .32 * (x + 21)) - .3, -15.1 + .32 * (x + 21))
    ridge = lambda x: (x + .3, 13.6, -17.6 + .33 * (x + 21))
    west, east = -21.6, -5.6
    at = lambda x, f, lift=0.: tuple(np.array(foot(x)) * (1 - f) + np.array(ridge(x)) * f + np.array([-.09, .1, .3]) * lift)
    bays = 6
    for i in range(bays):
        x0, x1 = west + (east - west) * i / bays, west + (east - west) * (i + 1) / bays
        model.quad('concrete', at(x0, 0), at(x1, 0), at(x1, 1), at(x0, 1))
        a, b = ridge(x0), ridge(x1)
        model.quad('concrete', a, b, (b[0], b[1], b[2] - .4), (a[0], a[1], a[2] - .4))
        model.quad('concrete', (a[0], a[1], a[2] - .4), (b[0], b[1], b[2] - .4), (b[0], 11.35, b[2] - .4), (a[0], 11.35, a[2] - .4))
        if i:
            model.beam('joint', at(x0, .02, .05), at(x0, 1, .05), .03)
        for f in (.26, .51, .76):
            model.beam('joint', at(x0, f, .05), at(x1, f, .05), .03)
    a, b = ridge(west), ridge(east)
    behind = Polygon([(a[0], a[2] - .4), (b[0], b[2] - .4), *[polar(INNER + .1, d) for d in np.linspace(72.5, 104.5, 14)]]).buffer(0)
    slot = Polygon([(a[0] + 1, a[2] - .4), (b[0] - 1, b[2] - .4), (b[0] - 1, b[2] - 1.2), (a[0] + 1, a[2] - 1.2)])
    model.flat('gravel', behind.difference(slot), 11.4)
    model.flat('glazing', slot.intersection(behind), 11.45)
    for x, angle in [(west, 104.5), (east, 72.5)]:
        p = polar(INNER, angle)
        f, r = foot(x), ridge(x)
        model.quad('glazing', f, (p[0], f[1], p[1]), (p[0], 11.6, p[1]), (r[0], 11.6, r[2] + .4))
        model.beam('white', (p[0], 11.55, p[1]), (r[0], 11.55, r[2]), .2, .3)
        model.quad('concrete', at(x, 0), at(x, 1), (r[0], r[1], r[2] - .4), (f[0], f[1], f[2] - .4))
        for k in (.35, .7):
            model.beam('white', (f[0] + (p[0] - f[0]) * k, 4, f[2] + (p[1] - f[2]) * k),
                       (r[0] + (p[0] - r[0]) * k, 11.5, r[2] + (p[1] - r[2]) * k), .09)


def courtyard(model):
    stair_tower(model)
    leaning_wall(model)
    # Broad steps from the lawn down to the courtyard.
    count = 24
    for i in range(count):
        x = -13.6 + 11.8 * i / count
        y = 3.85 * (1 - (i + .5) / count)
        model.prism('concrete', Polygon([(x, .1), (x + 11.8 / count, .1), (x + 11.8 / count, 4.2), (x, 4.2)]), y - .6, y)
    for z in (.1, 4.2):
        model.beam('metal', (-13.6, 4.8, z), (-1.8, .95, z), .05)
        for k in range(7):
            x, y = -13.6 + 11.8 * k / 6, 3.85 * (1 - k / 6)
            model.beam('metal', (x, y - .1, z), (x, y + .95, z), .045)
    # Spiral escape stair on the street side.
    x, z = polar(42.6, -38)
    model.lathe('steel', x, z, [(.12, 0), (.12, 9)], 8)
    last = None
    for i in range(46):
        a = i * math.pi / 8
        y = .2 + i * .17
        e = lambda r, t: (x + r * math.cos(t), y, z + r * math.sin(t))
        model.quad('metal', e(.12, a), e(1.4, a), e(1.4, a + .38), e(.12, a + .38))
        rail = (x + 1.4 * math.cos(a), y + 1, z + 1.4 * math.sin(a))
        model.beam('steel', e(1.4, a), rail, .035)
        if last:
            model.beam('steel', last, rail, .05)
        last = rail


def surroundings(model):
    # Sports hall with north lights.
    origin, across, down = np.array([-80, -38.3]), np.array([30.2, -6.5]), np.array([6.3, 49])
    for i in range(5):
        a, b = origin + down * i / 5, origin + down * (i + 1) / 5
        ridge, foot = 10.2, 7.9
        cut = a + (b - a) * .28
        c = lambda p: p + across
        three = lambda p, y: (p[0], y, p[1])
        model.quad('glazing', three(a, foot), three(c(a), foot), three(c(cut), ridge), three(cut, ridge))
        for s in np.linspace(0, 1, 15):
            model.beam('metal', three(a + across * s, foot + .05), three(cut + across * s, ridge + .05), .12)
        model.quad('sheet', three(cut, ridge), three(c(cut), ridge), three(c(b), foot), three(b, foot))
        for p, q, r in [(a, cut, b), (c(a), c(cut), c(b))]:
            model.fill('white', Polygon([(0, 0), (1, 0), (1, foot), (.28, ridge), (0, foot)]),
                       lambda t, y, p=p, r=r: three(p + (r - p) * t, y))
        side = Wall(model, c(a) , c(b), across)
        for j in range(5):
            side.rect('glass', j * 2 + .1, j * 2 + 1.9, 4.2, 7.4, .03)
            side.rect('metal', j * 2 + 1.9, j * 2 + 2.1, 4, 7.6, .05)
    front = Wall(model, origin + down, origin + down + across, down)
    front.build('white', [(0, 0), (front.length, 0), (front.length, 7.9), (0, 7.9)],
                [{'box': (i * 3 + .8, i * 3 + 3.5, 4.9, 7.1), 'frame': 'metal', 'mullions': (.5,)} for i in range(9)])
    # Classrooms under a planted deck, with two tilted roofs above it.
    deck = Polygon([(x / 8.75 - 80, y / 8.75 - 80) for x, y in [
        (720, 487), (745, 432), (805, 461), (828, 411), (789, 382), (861, 237), (925, 268), (905, 311), (997, 369), (858, 598)]])
    model.prism('white', deck, 0, 4.2, 'planted')
    for x, z, w, d in [(19.8, -47.4, 9.6, 11.6), (27.9, -37.2, 12.6, 11.2)]:
        turn = math.radians(28)
        lift = lambda px, pz: 5.4 + .09 * ((px - x) * math.cos(turn) + (pz - z) * math.sin(turn)) - .07 * (pz - z)
        shape = rectangle((x, z), turn, w, d)
        for up in (0, .35):
            model.fill('sheet' if up else 'white', shape, lambda px, pz: (px, lift(px, pz) + up, pz))
        for inset, m, low, high in [(0, 'white', None, .35), (-.9, 'glazing', 4.2, 0)]:
            edge = list(shape.buffer(inset, join_style='mitre').exterior.coords) if inset else list(shape.exterior.coords)
            for a, b in zip(edge, edge[1:]):
                model.quad(m, (a[0], low or lift(*a), a[1]), (b[0], low or lift(*b), b[1]), (b[0], lift(*b) + high, b[1]), (a[0], lift(*a) + high, a[1]))
    building = arc(INNER, OUTER, START, END)
    paths = unary_union([
        path([(-46, -18), (-38, -6), (-35, 5), (-44, 28), (-46, 40), (-44, 55)], 2.2), path([(-38, -7), (-20, -2), (-14, 3)], 2),
        path([(-26, -16), (-15, 2)], 2), Polygon([(-15, 0), (5, -2), (6, 15), (-3, 14), (-4, 6), (-14, 4)]),
        Polygon([(25, -8), (33, 1), (64, 23), (63, 27), (42, 27), (26, 22)]), path([(-14, 52), (-15, 66)], 2.4),
        path([(-60, 58), (-34, 58), (-12, 65), (20, 60)], 3.4), path([(34, 0), (47, -14)], 2.4)])
    street = unary_union([path([(26, -100), (44, -40), (72, 24), (100, 60)], 8), path([(-60, 82), (10, 66), (60, 46), (70, 20)], 7)])
    parking = unary_union([path([(-32, -58), (-28, -36)], 8), path([(-15, -72), (-14, -32), (-30, -32)], 7)])
    yard = Polygon([(2.4, -13.6), (1, -8), (-.6, -2), (-1.8, 0), (-1.8, 4.3), (-1, 8), (-1, 13), (12, 16), (18, 12), (18, -8), (8, -14)])
    asphalt = unary_union([street, parking])
    paving = unary_union([paths, yard, arc(INNER, OUTER + 2, *PASSAGE), arc(OUTER - 3, OUTER + 1, LOWER_END, PASSAGE[0])]).difference(asphalt)
    regions = [('asphalt', asphalt), ('paving', paving), ('lawn', disc(82).difference(unary_union([asphalt, paving])))]
    for u in range(-84, 84, 2):
        for v in range(-84, 84, 2):
            cell = Polygon([(u, v), (u + 2, v), (u + 2, v + 2), (u, v + 2)])
            for m, region in regions:
                if region.contains(cell):
                    model.quad(m, *[(x, ground(x, z), z) for x, z in list(cell.exterior.coords)[:4]])
                    break
                model.fill(m, region.intersection(cell), lambda x, z: (x, ground(x, z), z))
    for px, py, r, height in TREES:
        x, z = px / 8.75 - 80, py / 8.75 - 80
        model.tree(x, z, r / 8.75, height, ground(x, z))


def build():
    model = Model('ksoe', PALETTE, relief=True)
    ring(model)
    hall(model)
    courtyard(model)
    surroundings(model)
    model.save('Ring geometry from LGL Baden-Württemberg LoD2 2026 (DEBW_0010004HBJA), DGM1, DOM1 and the DOP20 aerial image; facades from photographs')
