"""Justinus-Kerner-Gymnasium: surveyed volumes, facades from photographs, roofs from the aerial image."""
import math
import xml.etree.ElementTree as ET

import numpy as np
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

from kit import SOURCE, Model, Wall, disc, path, rectangle

CENTRE = (520435.065, 5443953.805)
PALETTE = {
    'concrete': '#e4e2dc', 'joint': '#9d9b96', 'base': '#6f7072', 'frame': '#5e2226', 'blind': '#a9adb1',
    'coping': '#54403c', 'gravel': '#b0aca3', 'sedum': '#6e6a51', 'solar': '#20293a', 'metal': '#8f959b',
    'slate': '#4a4e55', 'lawn': '#585c45', 'paving': '#8d887e', 'asphalt': '#5b5b5d', 'trunk': '#4b4038',
    'leaf': '#5c7040', 'glazing': '#252c36', 'glass': '#252c36',
}
FLOOR = 3.6
TREES = [
    (110, 630, 55), (665, 240, 30), (930, 300, 35), (800, 400, 35), (870, 370, 40), (940, 470, 58), (1030, 550, 45),
    (830, 545, 36), (1090, 650, 40), (1180, 740, 38), (275, 610, 42), (1140, 930, 45), (1220, 980, 40), (1060, 1030, 34),
    (790, 1240, 45), (600, 1260, 40), (730, 1120, 30), (575, 1085, 24), (930, 1110, 18), (480, 945, 22), (90, 900, 55),
    (440, 440, 26), (1010, 500, 35), (180, 700, 30), (660, 1290, 34), (480, 1270, 34), (1290, 860, 34), (860, 1010, 16),
]


def survey():
    root = ET.parse(SOURCE / 'jkg-selected.gml').getroot()
    ground = min(float(v) for p in root.findall('.//{*}GroundSurface//{*}posList') for v in p.text.split()[2::3])
    roofs = []
    for pos in root.findall('.//{*}RoofSurface//{*}posList'):
        v = list(map(float, pos.text.split()))
        shape = Polygon([(v[i] - CENTRE[0], CENTRE[1] - v[i + 1]) for i in range(0, len(v), 3)])
        roofs.append((shape.simplify(.15), max(v[2::3]) - ground))
    return root.attrib['{http://www.opengis.net/gml}id'], roofs


def facade(model, a, b, out, bottom, top, solid, others):
    wall = Wall(model, a, b, out)
    length = wall.length
    grounded = bottom < .1
    start = FLOOR if grounded else bottom
    openings = []
    bay = 3.05
    count = int((length - .9) / bay)
    margin = (length - count * bay) / 2
    level = 1 if grounded else math.ceil((bottom - .4) / FLOOR)
    while level * FLOOR + 3 < top:
        for i in range(count):
            if solid and (i % 6 in (0, 5) or count < 5):
                continue
            t = margin + i * bay
            y = level * FLOOR + 1
            if y < start + .15:
                continue
            roll = model.random.random()
            openings.append({
                'box': (t + .05, t + bay - .05, y, y + 1.95), 'frame': 'frame', 'width': .13, 'depth': .32,
                'mullions': (.36,), 'transoms': (.7,), 'blind': 0 if roll < .5 else 1 if roll > .86 else roll * .8,
            })
        level += 1
    built = wall.build('concrete', [(0, start), (length, start), (length, top), (0, top)], openings)
    for row in sorted({o['box'][2] for o in built}):
        line = [o['box'] for o in built if o['box'][2] == row]
        wall.ledge('metal', min(o[0] for o in line), max(o[1] for o in line), row - .09, row, .1)
        wall.ledge('metal', min(o[0] for o in line), max(o[1] for o in line), row + 1.95, row + 2.17, .12)
    for i in range(1, int(length / bay)):
        t = margin + i * bay
        for y0, y1 in [(start, min(start + .95, top))] if not solid else [(start, start + 1), (top - 1.2, top)]:
            wall.rect('joint', t - .025, t + .025, y0, y1, .012)
    for y in np.arange(start + FLOOR, top - .5, FLOOR):
        wall.rect('joint', 0, length, y - .02, y + .02, .012)
    wall.ledge('coping', -.05, length + .05, top, top + .12, .08, -.45)
    if not grounded:
        return
    # The ground floor sits back behind columns.
    inset = 1.5
    low = Wall(model, wall.a - wall.out * inset, wall.b - wall.out * inset, out)
    doors = []
    for i in range(count):
        t = margin + i * bay
        if i % 5 == 4:
            continue
        doors.append({'box': (t + .08, t + bay - .08, .15, 2.95), 'frame': 'metal', 'width': .09, 'depth': .15,
                      'mullions': (.5,), 'transoms': (.72,), 'blind': .9 if model.random.random() > .75 else 0})
    low.build('base', [(0, 0), (length, 0), (length, FLOOR), (0, FLOOR)], doors)
    model.quad('concrete', wall.at(0, FLOOR), wall.at(length, FLOOR), low.at(length, FLOOR), low.at(0, FLOOR))
    for i in range(0, count + 1, 2):
        x, _, z = wall.at(margin + i * bay, 0, -.35)
        model.prism('concrete', rectangle((x, z), math.atan2(wall.along[1], wall.along[0]), .4, .4), 0, FLOOR)


def solar(model, area, y, angle, holes=()):
    x0, y0, x1, y1 = area.bounds
    centre = ((x0 + x1) / 2, (y0 + y1) / 2)
    reach = max(x1 - x0, y1 - y0)
    c, s = math.cos(angle), math.sin(angle)
    clear = area.difference(unary_union([Point(*h).buffer(1.8) for h in holes])) if holes else area
    for u in np.arange(-reach, reach, 2.05):
        for v in np.arange(-reach, reach, 1.65):
            p = (centre[0] + u * c - v * s, centre[1] + u * s + v * c)
            panel = rectangle(p, angle, 1.85, 1.15)
            if not clear.contains(panel):
                continue
            q = list(panel.exterior.coords)
            model.quad('solar', (q[0][0], y + .5, q[0][1]), (q[1][0], y + .5, q[1][1]),
                       (q[2][0], y + .16, q[2][1]), (q[3][0], y + .16, q[3][1]))
            model.quad('metal', (q[0][0], y, q[0][1]), (q[1][0], y, q[1][1]),
                       (q[1][0], y + .48, q[1][1]), (q[0][0], y + .48, q[0][1]))


def build():
    gml, roofs = survey()
    model = Model('jkg', PALETTE)
    for index, (shape, height) in enumerate(roofs):
        others = [r for i, r in enumerate(roofs) if i != index]
        ring = list(shape.exterior.coords)
        for a, b in zip(ring, ring[1:]):
            if math.dist(a, b) < .4:
                continue
            edge = np.array(b) - a
            out = np.array([edge[1], -edge[0]]) / np.linalg.norm(edge)
            mid = (np.array(a) + b) / 2
            if shape.contains(Point(*(mid + out * .3))):
                out = -out
            # A side may face a lower neighbour on part of its length.
            cuts = [0, 1]
            for other, _ in others:
                for p in other.exterior.coords:
                    t = np.dot(np.array(p) - a, edge) / np.dot(edge, edge)
                    if .02 < t < .98 and np.linalg.norm(np.array(a) + edge * t - p) < .5:
                        cuts.append(float(t))
            cuts = sorted(set(round(c, 3) for c in cuts))
            for s, e in zip(cuts, cuts[1:]):
                p, q = np.array(a) + edge * s, np.array(a) + edge * e
                probe = Point(*((p + q) / 2 + out * .4))
                neighbour = max([h for other, h in others if other.contains(probe)], default=0)
                if neighbour < height - .5 and math.dist(p, q) > .4:
                    facade(model, p, q, out, neighbour, height, 11 < height < 11.5, others)
        green = 11 < height < 11.5
        inner = shape.buffer(-.4, join_style='mitre')
        model.flat('sedum' if green else 'gravel', shape, height - .35)
        for p, q in zip(inner.exterior.coords, inner.exterior.coords[1:]):
            model.quad('concrete', (p[0], height - .35, p[1]), (q[0], height - .35, q[1]), (q[0], height, q[1]), (p[0], height, p[1]))
    turn = math.radians(45)
    top, green = 14.4, 10.85
    # Plant room with a shallow gabled roof, lift shaft and vents.
    model.prism('metal', rectangle((-13, 9.6), turn, 12.2, 8.4), top, top + 2.3)
    at = lambda u, v, y: (-13 + (u - v) * math.sqrt(.5), y, 9.6 + (u + v) * math.sqrt(.5))
    for side in (-1, 1):
        model.quad('slate', at(-6.5, side * 4.6, top + 2.2), at(6.5, side * 4.6, top + 2.2), at(6.5, 0, top + 3.7), at(-6.5, 0, top + 3.7))
        for i in range(-6, 7):
            model.beam('metal', at(i, side * 4.6, top + 2.26), at(i, 0, top + 3.76), .08)
    for u in (-6.1, 6.1):
        model.tri('metal', at(u, -4.2, top + 2.2), at(u, 4.2, top + 2.2), at(u, 0, top + 3.6))
    model.prism('concrete', rectangle((-25, .6), turn, 2.4, 3.6), top, top + 2.2, 'metal')
    for x, y in [(-8, 15.5), (-5.2, 17.5), (-2.5, 19), (-6, 21), (-18, -28), (2, -8), (-2, -16), (-30, -8)]:
        model.prism('metal', rectangle((x, -y), turn, 1.1, 1.1), top, top + .8)
        model.lathe('metal', x + 1.6, -y + .4, [(.22, top), (.22, top + 1.1), (.34, top + 1.1), (.05, top + 1.4)], 8)
    solar(model, Polygon([(-43, -5.5), (-36.8, -11), (-31, -3), (-22.5, 11.5), (-26, 14), (-37.5, 1)]), top, turn)
    solar(model, Polygon([(-23, 34.5), (-16.5, 27), (-12.5, 31), (-19.5, 38)]), top, turn)
    domes = [(17, 20), (28.5, 19.5), (23.6, 24.4), (34, 14.5), (26, 8.7), (23.5, 1)]
    solar(model, Polygon([(10.5, 21), (16.5, 15), (27, 16), (26, 1), (29, .5), (42, 13), (41, 16.5), (24, 34), (21, 34)]), green, turn, [*domes, (22, 13.7)])
    for x, z in domes:
        model.prism('concrete', rectangle((x, z), turn, 1.7, 1.7), green, green + .5)
        model.lathe('metal', x, z, [(1, green + .5), (.75, green + .85), (0, green + 1)], 8)
    base = rectangle((22, 13.7), turn, 4.6, 4.6)
    model.prism('concrete', base, green, green + .5)
    corners = list(base.buffer(-.15, join_style='mitre').exterior.coords)
    for p, q in zip(corners, corners[1:]):
        model.tri('glazing', (p[0], green + .5, p[1]), (q[0], green + .5, q[1]), (22, green + 2, 13.7))
        model.beam('metal', (p[0], green + .5, p[1]), (22, green + 2.03, 13.7), .12)
    # Steel pergola along the north court and entrance canopy.
    for i in range(12):
        s = i / 11
        p, q = (-26 + 14.5 * s + .8, -4.2 - 14.5 * s - .8), (-26 + 14.5 * s - 1.4, -4.2 - 14.5 * s - 3)
        model.beam('metal', (p[0], 3.6, p[1]), (q[0], 3.6, q[1]), .12, .2)
        if i % 3 == 0:
            model.beam('metal', (q[0], 0, q[1]), (q[0], 3.6, q[1]), .14)
    model.beam('metal', (-27.4, 3.6, -7.2), (-12.9, 3.6, -21.7), .14, .24)
    footprint = unary_union([s for s, _ in roofs])
    plaza = unary_union([Polygon([(5, 20), (-8, 34), (4, 47), (22, 40), (21, 37)]), path([(-13, -43), (-28, -28), (-42, -17), (-60, -20)], 8),
                         Polygon([(-24, -8), (-12, -21), (-22, -33), (-36, -20)])])
    street = path([(-20, -90), (8, -63), (35, -35), (60, -8), (100, 12)], 8)
    lane = path([(20, 90), (30, 60), (58, 32), (90, 5)], 4)
    yard = Point(-2, 58).buffer(17)
    model.flat('asphalt', street, .03)
    model.flat('paving', unary_union([plaza, yard, lane]).difference(footprint.buffer(-3)).difference(street), .02)
    model.flat('lawn', disc(145).difference(unary_union([plaza, yard, lane, street])), 0)
    for x, y, r in TREES:
        model.tree(x / 8.75 - 80, y / 8.75 - 80, r / 8.75)
    for i in range(9):
        model.tree(8 + i * 1.5, 40.5 - i * .5, model.random.uniform(.9, 1.5), 1.8)
    model.save('LGL Baden-Württemberg LoD2 2026, ' + gml + '; facades and roof fittings interpreted from photographs and the DOP20 aerial image')
