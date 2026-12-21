"""Kaufmännische Schule Öhringen: ring, hall and pavilions traced from survey and aerial image."""
import math

import numpy as np
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from kit import Model, Wall, disc, path, rectangle, unit

PALETTE = {
    'white': '#e8e8e4', 'concrete': '#aeaca6', 'metal': '#9aa1a7', 'steel': '#6c7379', 'blind': '#b4b9bd',
    'cream': '#ddd6b4', 'sage': '#b3bf90', 'mist': '#c9d8d8', 'yellow': '#c9a53c', 'blue': '#41589c', 'red': '#a4473a',
    'gravel': '#8d8984', 'sheet': '#cfd3d6', 'lawn': '#566042', 'paving': '#9b968c', 'asphalt': '#5f5f61',
    'trunk': '#4b4038', 'leaf': '#566f3b', 'glazing': '#26313a', 'glass': '#26313a',
}
CX, CZ = -14.2, 12.4
OUTER, INNER = 40, 30
START, END = 119, -95.5
TOP = 11.9
TREES = [
    (440, 90, 45), (350, 150, 40), (320, 240, 60), (350, 300, 45), (490, 180, 40), (510, 240, 35), (510, 300, 30),
    (510, 370, 35), (670, 110, 45), (665, 200, 50), (650, 330, 38), (800, 180, 50), (870, 150, 48), (870, 60, 40),
    (1010, 210, 30), (1035, 290, 28), (990, 480, 45), (1040, 555, 34), (920, 590, 34), (1050, 710, 35), (1130, 760, 38),
    (1190, 830, 48), (520, 780, 48), (420, 820, 45), (615, 820, 36), (575, 635, 25), (705, 765, 18), (340, 1020, 36),
    (390, 985, 34), (210, 810, 45), (300, 840, 35), (900, 1160, 52), (1000, 1120, 40), (1080, 1100, 36), (1020, 980, 38),
    (1190, 980, 45), (925, 1030, 38), (500, 1180, 34), (400, 1280, 48), (330, 1200, 42), (80, 1030, 50), (170, 1130, 42),
    (485, 1300, 42), (700, 1310, 42), (1005, 785, 22), (1100, 970, 28),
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


def ring(model):
    bays = 90
    step = (END - START) / bays
    shade = 0
    for i in range(bays):
        a0, a1 = START + step * i, START + step * (i + 1)
        middle = (a0 + a1) / 2
        out = polar(1, middle) - polar(0, middle)
        outer = Wall(model, polar(OUTER, a0), polar(OUTER, a1), out)
        inner = Wall(model, polar(INNER, a0), polar(INNER, a1), -out)
        n, k = outer.length, inner.length
        # Outer side: coloured parapet, two glazed floors, walkway, canopy blades.
        colour = ['cream', 'cream', 'sage', 'mist', 'cream', 'sage'][(i // 7) % 6]
        outer.ledge(colour, .02, n - .02, 3.9, 4.95, .06)
        group = (i // 4) * 7 % 5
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
        # Courtyard side: white bands and full glazing with coloured walls behind.
        inner.ledge('white', 0, k, 3.9, 4.7, .08)
        shade = (i // 5) % 5
        tint = {0: 'yellow', 2: 'blue', 4: 'red'}.get(shade)
        pane(inner, 4.7, 7.4, model, 0, 'white', True, tint if i % 5 in (1, 2) else None)
        inner.ledge('white', 0, k, 7.4, 8.3, .08)
        pane(inner, 8.3, 11, model, 0, 'white', True, {1: 'red', 3: 'yellow'}.get(shade) if i % 5 in (2, 3) else None)
        inner.ledge('white', 0, k, 11, TOP, .1, -.5)
        if middle < 74:
            low = Wall(model, polar(37.4, a0), polar(37.4, a1), out)
            if group in (0, 1, 3):
                low.rect('blind', 0, low.length, 0, 3.9)
                for y in np.arange(.35, 3.8, .35):
                    low.rect('steel', 0, low.length, y, y + .04, .01)
                low.rect('steel', 0, .07, 0, 3.9, .03)
            else:
                pane(low, .1, 3.9, model, 0)
            pane(Wall(model, polar(INNER + .5, a0), polar(INNER + .5, a1), -out), .1, 3.9, model, 0, 'metal')
        if i % 5 == 2:
            for r in (38.9, 31):
                x, z = polar(r, middle)
                model.lathe('concrete', x, z, [(.28, 0), (.28, 3.9)], 12)
    model.flat('white', arc(INNER, OUTER, START, END), 3.9)
    model.flat('gravel', arc(INNER + .5, OUTER - .5, START, END), TOP - .35)
    for r in (INNER + .5, OUTER - .5):
        for a in range(90):
            p, q = polar(r, START + step * a), polar(r, START + step * (a + 1))
            model.quad('white', (p[0], TOP - .35, p[1]), (q[0], TOP - .35, q[1]), (q[0], TOP, q[1]), (p[0], TOP, p[1]))
    for angle, sign in [(START, 1), (END, -1)]:
        tangent = (polar(35, angle + .5 * sign) - polar(35, angle)) * sign
        end = Wall(model, polar(INNER, angle), polar(OUTER, angle), tangent * sign)
        end.build('concrete', [(0, 3.9), (10, 3.9), (10, TOP), (0, TOP)], [
            {'box': (3.8, 6.2, y, y + 2.5), 'frame': 'metal', 'mullions': (.5,), 'transoms': (.4,)} for y in (4.9, 8.4)])
    # Vents and the light patches of the roof drains.
    for i, angle in enumerate(range(104, -90, -13)):
        x, z = polar(34.5 + (i % 3) * 1.2, angle)
        model.prism('sheet', rectangle((x, z), math.radians(-angle), 1.2, 1.2), TOP - .35, TOP + .35)
        x, z = polar(36.5, angle + 4)
        model.lathe('metal', x, z, [(.18, TOP - .35), (.18, TOP + .6), (.3, TOP + .6), (0, TOP + .85)], 8)


def hall(model):
    """Glazed triangular hall under one inclined roof."""
    tip, north, south = np.array([-35.4, 26.3]), np.array([14.9, 13.5]), np.array([2.5, 45.4])
    base = (north + south) / 2
    axis = unit(base - tip)
    height = lambda p: 7.6 + 8 * np.dot(np.asarray(p) - tip, axis) / np.linalg.norm(base - tip)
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
    # Standing seams and glazing bars follow the fall of the roof.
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


def courtyard(model):
    # Leaning glass stair tower in front of the inner facade.
    corners = [(5.6, 1.8), (9.2, 1.8), (9.2, -7.8), (5.6, -7.8)]
    lean = 1.3
    for (x0, z0), (x1, z1) in zip(corners, corners[1:] + corners[:1]):
        model.quad('glazing', (x0, 0, z0), (x1, 0, z1), (x1 - lean, 12.6, z1), (x0 - lean, 12.6, z0))
        n = max(2, round(math.dist((x0, z0), (x1, z1)) / 1.6))
        for i in range(n + 1):
            x, z = x0 + (x1 - x0) * i / n, z0 + (z1 - z0) * i / n
            model.beam('white', (x, 0, z), (x - lean, 12.6, z), .12)
        for y in np.arange(0, 12.7, 2.1):
            s = y / 12.6 * lean
            model.beam('white', (x0 - s, y, z0), (x1 - s, y, z1), .1)
    model.flat('sheet', Polygon([(x - lean, z) for x, z in corners]), 12.6)
    for i in range(16):
        z = -7 + (i % 8) * 1
        y = i * .72 + .3
        model.prism('concrete', rectangle((6.7 - y * .1 + (1 if i > 7 else 0), z if i < 8 else -7 + (15 - i)), 0, 1, .9), y, y + .15)
    # Lean-to conservatory at the northern arm.
    front = Wall(model, (-20.7, -14.9), (-7, -10.8), (-.28, .96))
    back = [np.array([-20, -17.6]), np.array([-5.6, -16.4])]
    for i in range(9):
        p, q = i / 9, (i + 1) / 9
        a, b = front.at(front.length * p, 3.9), front.at(front.length * q, 3.9)
        c, d = back[0] * (1 - q) + back[1] * q, back[0] * (1 - p) + back[1] * p
        model.quad('glazing', a, b, (c[0], 7.3, c[1]), (d[0], 7.3, d[1]))
        model.beam('white', a, (d[0], 7.33, d[1]), .1)
        pane(Wall(model, (a[0], a[2]), (b[0], b[2]), front.out), 0, 3.9, model, 0, 'white')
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
        ridge, foot = 9.6, 7.2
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
            side.rect('glass', j * 2 + .1, j * 2 + 1.9, .4, 5.6, .03)
            side.rect('metal', j * 2 + 1.9, j * 2 + 2.1, .2, 5.8, .05)
    front = Wall(model, origin + down, origin + down + across, down)
    front.build('white', [(0, 0), (front.length, 0), (front.length, 7.2), (0, 7.2)],
                [{'box': (i * 3 + .8, i * 3 + 3.5, 4.2, 6.4), 'frame': 'metal', 'mullions': (.5,)} for i in range(9)])
    # Two pavilions on the planted roof north-east of the ring.
    for x, z, w, d in [(19.8, -47.4, 9.6, 11.6), (27.9, -37.2, 12.6, 11.2)]:
        shape = rectangle((x, z), math.radians(28), w, d)
        body = list(shape.buffer(-.9, join_style='mitre').exterior.coords)
        model.prism('white', shape, 3.5, 3.95, 'sheet')
        for a, b in zip(body, body[1:]):
            out = np.array([b[1] - a[1], a[0] - b[0]])
            if np.dot(out, (np.array(a) + b) / 2 - (x, z)) < 0:
                out = -out
            wall = Wall(model, a, b, out)
            n = round(wall.length / 1.9)
            for i in range(n):
                p, q = wall.at(wall.length * i / n, 0), wall.at(wall.length * (i + 1) / n, 0)
                pane(Wall(model, (p[0], p[2]), (q[0], q[2]), out), .1, 3.5, model, .4)
    building = arc(INNER, OUTER, START, END)
    paths = unary_union([
        path([(-46, -18), (-38, -6), (-35, 5), (-44, 28), (-46, 40), (-44, 55)], 2.2), path([(-38, -7), (-20, -2), (-14, 3)], 2),
        path([(-26, -16), (-15, 2)], 2), Polygon([(-15, 0), (5, -2), (6, 15), (-3, 14), (-4, 6), (-14, 4)]),
        Polygon([(25, -8), (33, 1), (64, 23), (63, 27), (42, 27), (26, 22)]), path([(-14, 52), (-15, 66)], 2.4),
        path([(-60, 58), (-34, 58), (-12, 65), (20, 60)], 3.4), path([(34, 0), (47, -14)], 2.4)])
    street = unary_union([path([(26, -100), (44, -40), (72, 24), (100, 60)], 8), path([(-60, 82), (10, 66), (60, 46), (70, 20)], 7)])
    parking = unary_union([path([(-32, -58), (-28, -36)], 8), path([(-15, -72), (-14, -32), (-30, -32)], 7)])
    model.flat('asphalt', unary_union([street, parking]), .03)
    model.flat('paving', unary_union([paths, building.buffer(1)]).difference(street), .02)
    model.flat('lawn', disc(140), 0)
    for x, y, r in TREES:
        model.tree(x / 8.75 - 80, y / 8.75 - 80, r / 8.75)


def build():
    model = Model('ksoe', PALETTE)
    ring(model)
    hall(model)
    courtyard(model)
    surroundings(model)
    model.save('Ring geometry from LGL Baden-Württemberg LoD2 2026 (DEBW_0010004HBJA) and the DOP20 aerial image; facades from photographs')
