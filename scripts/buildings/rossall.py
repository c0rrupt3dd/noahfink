"""Rossall School: the main square, read from 1 m LiDAR, OSM footprints and the official aerial photograph."""
import math

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from kit import Model, Wall, disc, path, rectangle, unit
from rossall_chapel import PALETTE as CHAPEL_PALETTE, Chapel
from rossall_hall import PALETTE as HALL_PALETTE, Hall

PALETTE = {
    'brick': '#a0613f', 'dark brick': '#7d4a36', 'stone': '#d2b988', 'grey stone': '#a5a097', 'sandstone': '#ad9672',
    'slate': '#77736b', 'dark slate': '#4c4b4c', 'lead': '#8c9290', 'copper': '#67896f', 'metal': '#5d6062',
    'frame': '#e3ddcd', 'blind': '#d9d2c1', 'pot': '#b0674a', 'lawn': '#5f6349', 'lawn light': '#6d7152',
    'asphalt': '#77736d', 'paving': '#98917f', 'trunk': '#4b4038', 'leaf': '#4f6a35', 'glazing': '#22262b', 'glass': '#22262b', 'door': '#2f3a4c', 'cream': '#e4dcc8', 'iron': '#6b4a36', 'post red': '#a32a22',
    **CHAPEL_PALETTE, **HALL_PALETTE,
}
GROUND = 5.5
ORIGIN = (440, 864)


def spot(east, north):
    return np.array([east - ORIGIN[0], ORIGIN[1] - north], float)


class Range:
    """A gabled volume along a ridge. Coordinates are easting and northing minus 331000 and 444000."""

    def __init__(self, start, end, width, eave, ridge, **style):
        self.a, self.b = spot(*start), spot(*end)
        self.along = unit(self.b - self.a)
        self.side = np.array([-self.along[1], self.along[0]])
        self.half = width / 2
        self.length = float(np.linalg.norm(self.b - self.a))
        self.eave, self.ridge = eave - GROUND, ridge - GROUND
        self.style = style
        s = self.side * self.half
        self.shape = Polygon([self.a + s, self.b + s, self.b - s, self.a - s])

    def at(self, u, v, y):
        p = self.a + self.along * u + self.side * v
        return (float(p[0]), float(y), float(p[1]))

    def slope(self, v):
        return self.ridge - (self.ridge - self.eave) * abs(v) / self.half


def lancets(model, length, eave, style):
    """Window grid: paired sashes with stone dressings, taller on the main floor."""
    storeys = max(1, round(eave / 3.3))
    storey = eave / storeys
    pitch = style.get('pitch', 2.9)
    count = max(1, int((length - 1) / pitch))
    for i in range(count):
        t = length * (i + .5) / count
        wide = .85 if i % 4 != 2 else .6
        for level in range(storeys):
            y = storey * level + .95
            h = min(storey - 1.35, style.get('tall', 9))
            yield {'box': (t - wide, t + wide, y, y + h), 'frame': 'frame', 'width': .1, 'depth': .28,
                   'mullions': (.5,), 'transoms': (.62,), 'blind': model.random.choice([0, 0, 0, 0, .3, .5]),
                   'reveal': style['trim']}


def chapel_windows(model, length, eave, style):
    count = max(1, int((length - 1) / style.get('pitch', 3.6)))
    for i in range(count):
        t = length * (i + .5) / count
        yield {'box': (t - .55, t + .55, 1.5, eave - .7), 'arch': 1.1, 'frame': style['trim'], 'width': .12,
               'depth': .35, 'mullions': (.5,), 'reveal': style['trim']}


def dress(wall, openings, trim):
    for o in openings:
        t0, t1, y0, y1 = o['box']
        wall.ledge(trim, t0 - .22, t1 + .22, y0 - .18, y0, .14)
        if not o.get('arch'):
            wall.ledge(trim, t0 - .22, t1 + .22, y1, y1 + .28, .07)
            for s in (t0 - .2, t1):
                wall.rect(trim, s, s + .2, y0, y1, .04)


def volume(model, r, blockers, small=False):
    style = {'wall': 'brick', 'trim': 'stone', 'roof': 'slate', **r.style}
    base = style['sill'] - .3 if small else 0
    grid = chapel_windows if style.get('chapel') else lancets
    for sign in style.get('sides', (1, -1)):
        wall = Wall(model, r.at(0, sign * r.half, 0)[::2], r.at(r.length, sign * r.half, 0)[::2], r.side * sign, blockers)
        built = [] if small else list(grid(model, r.length, r.eave, style))
        built = wall.build(style['wall'], [(0, base), (r.length, base), (r.length, r.eave), (0, r.eave)], built)
        dress(wall, built, style['trim'])
        if not small:
            wall.ledge(style['trim'], 0, r.length, .55, .72, .1)
            wall.ledge(style['trim'], 0, r.length, r.eave - .3, r.eave, .22)
            storeys = max(1, round(r.eave / 3.3))
            if not style.get('chapel'):
                for level in range(1, storeys):
                    y = r.eave * level / storeys + .38
                    for i in range(max(1, int(r.length))):
                        t0, t1 = r.length * i / int(r.length), r.length * (i + 1) / int(r.length)
                        if wall.free(t0, t1, y + 1) and not any(o['box'][0] - .3 < t1 and o['box'][1] + .3 > t0 and o['box'][2] - .2 < y < o['box'][3] for o in built):
                            wall.rect(style['trim'], t0, t1, y, y + .16, .05)
            if style.get('buttress'):
                n = max(1, int(r.length / style['buttress']))
                for i in range(n + 1):
                    t = .3 + (r.length - .6) * i / n
                    if wall.free(t - .3, t + .3, r.eave):
                        wall.ledge(style['wall'], t - .3, t + .3, 0, r.eave * .55, 1.1)
                        wall.ledge(style['wall'], t - .3, t + .3, r.eave * .55, r.eave * .86, .55)
                        model.quad(style['trim'], wall.at(t - .34, r.eave * .55, 1.15), wall.at(t + .34, r.eave * .55, 1.15),
                                   wall.at(t + .34, r.eave * .55 + .6, .5), wall.at(t - .34, r.eave * .55 + .6, .5))
        # Roof plane with thickness and slate courses.
        over = .4
        drop = (r.ridge - r.eave) / r.half * over
        joined = () if small else style.get('joined', ())
        u0, u1 = -1.6 if -1 in joined else -.02, r.length + (1.6 if 1 in joined else .02)
        eave = lambda u, lift=0: r.at(u, sign * (r.half + over), r.eave - drop + lift)
        model.quad(style['roof'], eave(u0, .2), eave(u1, .2), r.at(u1, 0, r.ridge + .2), r.at(u0, 0, r.ridge + .2))
        model.quad(style['roof'], eave(u0), eave(u1), eave(u1, .2), eave(u0, .2))
        model.quad(style['roof'], eave(u0), eave(u1), r.at(u1, sign * r.half, r.eave), r.at(u0, sign * r.half, r.eave))
        if not small:
            model.beam('lead', eave(u0, .08), eave(u1, .08), .18)
            for k in range(1, 9):
                v = (r.half + over) * k / 9
                y = r.slope(v) + .22
                w = .07
                model.quad('lead' if k == 5 else style['roof'], r.at(u0, sign * v, y), r.at(u1, sign * v, y),
                           r.at(u1, sign * (v - w), y + .09), r.at(u0, sign * (v - w), y + .09))
    model.beam('lead' if style['roof'] != 'dark slate' else 'dark slate', r.at(u0, 0, r.ridge + .24), r.at(u1, 0, r.ridge + .24), .28, .2)
    for u, sign in ((0, -1), (r.length, 1)):
        if not small and sign in style.get('joined', ()):
            continue
        wall = Wall(model, r.at(u, -r.half, 0)[::2], r.at(u, r.half, 0)[::2], r.along * sign, blockers)
        w = r.half * 2
        outline = [(0, base), (w, base), (w, r.eave), (r.half, r.ridge), (0, r.eave)]
        openings = []
        if style.get('chapel'):
            openings = [{'box': (r.half + o - .5, r.half + o + .5, 2, r.eave + e), 'arch': 1, 'frame': style['trim'],
                         'width': .1, 'reveal': style['trim']} for o, e in ((-1.6, .3), (0, 1.6), (1.6, .3))]
        elif small:
            openings = [{'box': (r.half - min(.75, w * .28), r.half + min(.75, w * .28), style['sill'], style['sill'] + 1.5),
                         'frame': 'frame', 'mullions': (.5,), 'transoms': (.6,), 'depth': .15, 'reveal': style['trim']}]
        else:
            openings = list(style['front'](model) if 'front' in style else grid(model, w, r.eave, style))
            if 'front' not in style:
                openings.append({'box': (r.half - .8, r.half + .8, r.eave + .5, r.eave + min(2.4, (r.ridge - r.eave) * .55)),
                                 'frame': 'frame', 'mullions': (.5,), 'transoms': (.6,), 'reveal': style['trim']})
        dress(wall, wall.build(style['wall'], outline, openings), style['trim'])
        if 'front' in style and u:
            for y in STRINGS:
                wall.ledge('dark brick', 0, w, y, y + .2, .1)
        # Stone coping and finial.
        for v in (-r.half - .25, r.half + .25):
            model.beam(style['trim'], r.at(u, v, r.slope(v) + .32), r.at(u, 0, r.ridge + .42), .4 if not small else .22, .3 if not small else .18)
        if not small:
            x, y, z = r.at(u, 0, r.ridge + .4)
            model.lathe(style['trim'], x, z, [(.16, y), (.2, y + .3), (.08, y + .5), (.2, y + .8), (0, y + 1.2)], 6)


def dormers(model, r, sign, pitch, blockers, width=2):
    count = int((r.length - 3) / pitch)
    for i in range(count):
        u = 1.5 + (r.length - 3) * (i + .5) / count
        probe = Point(*r.at(u, sign * (r.half + .6), 0)[::2])
        if any(top > r.eave + .5 and shape.buffer(1).contains(probe) for shape, top in blockers):
            continue
        front, back = r.at(u, sign * (r.half + .06), 0), r.at(u, sign * r.half * .25, 0)
        d = Range.__new__(Range)
        d.a, d.b = np.array(front[::2]), np.array(back[::2])
        d.along = unit(d.b - d.a)
        d.side = np.array([-d.along[1], d.along[0]])
        d.half, d.length = width / 2, float(np.linalg.norm(d.b - d.a))
        d.eave, d.ridge = r.eave + 1.35, r.eave + 2.75
        d.style = {**r.style, 'sill': r.eave - .05}
        volume(model, d, (), small=True)


def lights(model, wall, t, y0, y1, count, wide=.62):
    """A stone window of upright lights with stone mullions and white sashes."""
    pitch = wide + .18
    left = t - pitch * count / 2 + .09
    return [{'box': (left + pitch * i, left + pitch * i + wide, y0, y1), 'frame': 'frame', 'width': .07, 'depth': .22,
             'transoms': (.64,), 'reveal': 'stone', 'blind': model.random.choice([0, 0, 0, 0, 0, .35])} for i in range(count)]


def surround(wall, boxes):
    t0, t1, y0, y1 = boxes[0]['box'][0], boxes[-1]['box'][1], *boxes[0]['box'][2:]
    wall.ledge('stone', t0 - .24, t1 + .24, y0 - .2, y0, .12)
    wall.ledge('stone', t0 - .24, t1 + .24, y1, y1 + .26, .07)
    for left, right in [(t0 - .22, t0), *[(a['box'][1], b['box'][0]) for a, b in zip(boxes, boxes[1:])], (t1, t1 + .22)]:
        wall.rect('stone', left, right, y0, y1, .05)
    for y in np.arange(y0 + .2, y1 - .2, .75):
        for left, right in ((t0 - .36, t0 - .2), (t1 + .2, t1 + .36)):
            wall.rect('stone', left, right, y, y + .32, .04)


FLOORS = ((1.15, 3.35), (4.75, 7.05))
STRINGS = (3.85, 7.6)


def canted_bay(model, r, sign, u, wide=1.85, front=1.05, reach=1.2):
    """Two-storey brick bay with stone window walls and a stepped stone cap."""
    corner = lambda o, v: np.array(r.at(u + o, sign * (r.half + v), 0)[::2])
    foot = [corner(-wide, 0), corner(-front, reach), corner(front, reach), corner(wide, 0)]
    middle = corner(0, 0)
    for index, (a, b) in enumerate(zip(foot, foot[1:])):
        wall = Wall(model, a, b, (a + b) / 2 - middle)
        w = wall.length
        for low, high, (y0, y1) in ((0, 3.6, FLOORS[0]), (3.6, 7.45, FLOORS[1])):
            wall.rect('brick', 0, w, low, y0 - .2)
            openings = lights(model, wall, w / 2, y0, y1, 2 if index == 1 else 1, .68)
            wall.build('stone', [(0, y0 - .2), (w, y0 - .2), (w, high), (0, high)], openings)
            wall.ledge('stone', 0, w, y0 - .2, y0 - .02, .1)
            wall.ledge('stone', 0, w, high - .14, high + .06, .12)
    for i in range(5):
        k = 1.08 - i * .2
        step = Polygon([middle + (p - middle) * k for p in foot])
        model.prism('stone', step, 7.45 + i * .15, 7.6 + i * .15)


def quad_front(model, r, sign, blockers):
    """The court side of the west range, laid out from the aerial photograph and the LiDAR rows."""
    at = lambda north: (958.06 - north) / .997
    wall = Wall(model, r.at(0, sign * r.half, 0)[::2], r.at(r.length, sign * r.half, 0)[::2], r.side * sign, blockers)
    bays, narrow, plain = (901.7, 916.7), (895.2, 897.7, 904.2, 914.1, 920.7, 923.2), (882, 886.7, 891.5, 926.4, 931.4, 936.2, 940.8)
    doors = (897.7, 920.7)
    dormer = {**{n: (1.12, 2) for n in (875.2, *plain, 896.4, 922)}, **{n: (1.5, 3) for n in bays}}
    low, peak = 10.45, 12.4

    windows = []
    for n in (*plain, 878.5):
        windows += [lights(model, wall, at(n), *floor, 2) for floor in FLOORS]
    for n in narrow:
        windows += [lights(model, wall, at(n), *floor, 1) for floor in FLOORS if not (n in doors and floor == FLOORS[0])]
    windows.append(lights(model, wall, at(875.2), *FLOORS[1], 3))
    for n, (half, count) in dormer.items():
        windows.append(lights(model, wall, at(n), 8.15, 10.15, count))
    openings = [box for group in windows for box in group]
    for n in doors:
        openings.append({'box': (at(n) - .55, at(n) + .55, .1, 2.35), 'arch': .4, 'fill': 'door', 'depth': .3, 'reveal': 'stone'})
        openings.append({'box': (at(n) - .5, at(n) + .5, 2.7, 3.35), 'frame': 'frame', 'mullions': (.5,), 'depth': .2, 'reveal': 'stone'})
    for o in (-.95, .95):
        openings.append({'box': (at(875.2) + o - .8, at(875.2) + o + .8, .06, 3.3), 'arch': 1.1, 'fill': 'glazing', 'depth': 1.6, 'reveal': 'stone'})
    shape = unary_union([Polygon([(0, 0), (r.length, 0), (r.length, r.eave), (0, r.eave)])] + [
        Polygon([(at(n) - h, r.eave - 1), (at(n) + h, r.eave - 1), (at(n) + h, low), (at(n), peak), (at(n) - h, low)]) for n, (h, _) in dormer.items()])
    built = wall.build('brick', list(shape.exterior.coords), openings)
    for group in windows:
        if all(box in built for box in group):
            surround(wall, group)
    for n in doors:
        t = at(n)
        for left, right in ((t - .85, t - .55), (t + .55, t + .85)):
            wall.rect('stone', left, right, 0, 3.4, .05)
        wall.rect('stone', t - .55, t + .55, 2.38, 2.68, .05)
        wall.ledge('stone', t - .9, t + .9, 3.4, 3.65, .12)

    # Runs of wall between the bays, the central gable and the dormers.
    solid = [(at(n) - 1.85, at(n) + 1.85) for n in bays] + [(at(912.9), at(904.9))]
    cuts = sorted((at(n) - h, at(n) + h) for n, (h, _) in dormer.items())
    def runs(gaps):
        t = 0
        for start, end in [*sorted(gaps), (r.length, r.length)]:
            if start > t:
                yield t, start
            t = max(t, end)
    for y in STRINGS:
        for start, end in runs(solid):
            steps = max(1, int(end - start))
            for i in range(steps):
                t0, t1 = start + (end - start) * i / steps, start + (end - start) * (i + 1) / steps
                if wall.free(t0, t1, y + 1):
                    wall.ledge('dark brick', t0, t1, y, y + .2, .1)
    for start, end in runs(solid + [(at(n) - .9, at(n) + .9) for n in (*doors, 874.3, 876.1)]):
        wall.ledge('dark brick', start, end, .5, .66, .08)
    for n in (880.3, 884.4, 889.1, 893.8, 899.4, 919, 924.6, 928.9, 933.8, 938.5):
        model.beam('dark brick', wall.at(at(n), .1, .12), wall.at(at(n), r.eave - .1, .12), .13)

    over = .35
    fall = (r.ridge - r.eave) / r.half
    line = lambda t, v, y: r.at(t, sign * v, y)
    inside = lambda t: any(a <= t <= b for a, b in cuts)
    edges = sorted({-.02, r.length + .02, *[t for cut in cuts for t in cut]})
    for t0, t1 in zip(edges, edges[1:]):
        edge = r.half - .02 if inside((t0 + t1) / 2) else r.half + over
        y = r.ridge - fall * edge
        model.quad('slate', line(t0, edge, y + .2), line(t1, edge, y + .2), line(t1, 0, r.ridge + .2), line(t0, 0, r.ridge + .2))
        if edge > r.half:
            model.quad('slate', line(t0, edge, y), line(t1, edge, y), line(t1, edge, y + .2), line(t0, edge, y + .2))
            model.quad('slate', line(t0, edge, y), line(t1, edge, y), line(t1, r.half, r.eave), line(t0, r.half, r.eave))
            model.beam('lead', line(t0, edge, y + .08), line(t1, edge, y + .08), .16)
    for n, (h, _) in dormer.items():
        t = at(n)
        meet = lambda y: max(0, (r.ridge + .2 - y) / fall)
        rise = (peak - low) / h
        for side in (-1, 1):
            foot, base = t + side * (h + .18), low - rise * .18
            model.quad('slate', line(foot, r.half + .16, base + .14), line(t, r.half + .16, peak + .14), line(t, meet(peak + .14), peak + .14), line(foot, meet(base + .14), base + .14))
            model.quad('brick', line(t + side * h, r.half, r.eave - .3), line(t + side * h, r.half, low), line(t + side * h, meet(low), low), line(t + side * h, meet(r.eave - .1), r.eave - .3))
            model.beam('stone', line(foot, r.half + .14, base + .1), line(t, r.half + .14, peak + .16), .24, .2)
    for n in bays:
        canted_bay(model, r, sign, at(n))


def chimney(model, east, north, base, top, angle, wide=2.2):
    x, z = spot(east, north)
    base, top = base - GROUND, top - GROUND
    model.prism('brick', rectangle((x, z), angle, wide, 1.05), base, top)
    model.prism('stone', rectangle((x, z), angle, wide + .25, 1.3), base + (top - base) * .45, base + (top - base) * .45 + .16)
    model.prism('stone', rectangle((x, z), angle, wide + .35, 1.4), top - .45, top - .2)
    for i in range(int(wide / .55)):
        o = (i - (int(wide / .55) - 1) / 2) * .52
        model.lathe('pot', x + math.cos(angle) * o, z + math.sin(angle) * o,
                    [(.17, top), (.14, top + .75), (.19, top + .78), (.1, top + .8)], 7)


def panel(wall, material, points, forward):
    wall.model.fill(material, Polygon(points), lambda t, y: wall.at(t, y, forward))


def pointed(t, half, y0, y1, rise):
    curve = [(half * (1 - k ** 2.2), y1 - rise + rise * k) for k in (0, .35, .6, .8, 1)]
    return [(t - half, y0), (t + half, y0), *[(t + x, y) for x, y in curve], *[(t - x, y) for x, y in reversed(curve[:-1])]]


def turret(model, x, z, angle, trim):
    """Octagonal gate turret; heights are measured from the front photograph."""
    r, turn = 1.28, math.pi / 8 + angle
    ring = lambda material, profile: model.lathe(material, x, z, profile, 8, turn)
    band = lambda y0, y1, out: ring(trim, [(r, y0), (r + out, y0 + .06), (r + out, y1 - .1), (r, y1)])
    ring('brick', [(r + .1, 0), (r + .1, .75), (r, .8), (r, 13.4), (r + .08, 13.95), (r + .08, 15.05)])
    for y0, y1, out in ((.78, 1.05, .12), (2.55, 2.75, .1), (4.85, 5.4, .16), (7.75, 7.95, .1), (8.65, 8.85, .1), (8.95, 9.25, .1), (12.2, 12.42, .1)):
        band(y0, y1, out)
    ring(trim, [(r, 13.3), (r + .16, 13.42), (r + .16, 14), (r + .06, 14.1)])
    ring(trim, [(r + .06, 14.98), (r + .3, 15.12), (r + .3, 15.27), (r + .02, 15.32)])
    apothem = r * math.cos(math.pi / 8)
    side = 2 * r * math.sin(math.pi / 8)
    for i in range(8):
        a = turn + (i + .5) * math.pi / 4
        out = np.array([math.cos(a), math.sin(a)])
        along = np.array([-out[1], out[0]])
        face = Wall(model, np.array([x, z]) + out * apothem - along * side / 2, np.array([x, z]) + out * apothem + along * side / 2, out)
        m = face.length / 2
        for y0, y1, rise in ((1.08, 1.95, .2), (5.42, 6.75, .25), (9.27, 11.25, .5)):
            panel(face, 'dark brick', pointed(m, .32, y0, y1 + .16, rise + .08), .012)
            panel(face, 'frame', pointed(m, .23, y0, y1, rise), .03)
            panel(face, 'glazing', pointed(m, .165, y0 + .07, y1 - .09, rise), .045)
            face.rect('frame', m - .165, m + .165, (y0 + y1) / 2 - .03, (y0 + y1) / 2 + .03, .055)
        for y, size, heart in ((3.7, .36, 'glazing'), (8.3, .33, 'glazing'), (12.85, .36, 'brick')):
            diamond = lambda k: [(m, y - k), (m + k, y), (m, y + k), (m - k, y)]
            panel(face, trim, diamond(size), .04)
            panel(face, 'brick', diamond(size * .72), .05)
            panel(face, heart, diamond(size * .45), .06)
        for k in range(3):
            t = m + (k - 1) * .3
            panel(face, 'glazing' if trim == 'cream' else 'dark brick', pointed(t, .09, 13.52, 13.85, .14), .16)
        for k in range(4):
            t = .1 + k * (face.length - .2) / 4
            for left, right, y0, y1 in ((0, .04, 14.45, 14.75), (0, .12, 14.71, 14.75), (.1, .14, 14.45, 14.75), (.1, .22, 14.45, 14.49)):
                face.rect(trim, t + left, t + right, y0, y1, .1)
    ring('copper', [(r + .2, 15.3), (r + .1, 15.42), (r + .04, 15.75), (r - .12, 16.1), (r - .42, 16.5), (r - .78, 16.88), (.3, 17.25), (.17, 17.6), (.12, 17.8)])
    for i in range(8):
        a = turn + i * math.pi / 4
        rib = lambda radius, y: (x + math.cos(a) * radius, y, z + math.sin(a) * radius)
        for (r0, y0), (r1, y1) in zip([(r + .06, 15.75), (r - .1, 16.1), (r - .4, 16.5), (r - .76, 16.88)], [(r - .1, 16.1), (r - .4, 16.5), (r - .76, 16.88), (.32, 17.25)]):
            model.beam('copper', rib(r0, y0), rib(r1, y1), .06)
    model.lathe('iron', x, z, [(.13, 17.75), (.17, 17.95), (.07, 18.1), (.05, 18.5), (.13, 18.6), (.05, 18.7), (.03, 19.7)], 6)
    for y, reach in ((19.1, .34), (18.85, .2)):
        model.beam('iron', (x, y, z - reach), (x, y, z + reach), .06)
        model.beam('iron', (x - reach, y, z), (x + reach, y, z), .06)


def gate_oriel(model, at, sign, trim):
    """Two-storey canted oriel over the arch."""
    foot = [at(sign * 6.2, -1.75), at(sign * 7.1, -1), at(sign * 7.1, 1), at(sign * 6.2, 1.75)]
    middle = at(sign * 6.2, 0)
    for index, (a, b) in enumerate(zip(foot, foot[1:])):
        wall = Wall(model, a, b, (a + b) / 2 - middle)
        w = wall.length
        centres = (w / 2 - .46, w / 2 + .46) if index == 1 else (w / 2,)
        half = .36 if index == 1 else .34
        wall.build(trim, [(0, 5.2), (w, 5.2), (w, 11.6), (0, 11.6)], [
            {'box': (t - half, t + half, y0, y1), 'arch': .42, 'frame': 'frame', 'width': .06, 'depth': .16, 'mullions': (.5,), 'transoms': (.42, .74), 'reveal': trim}
            for t in centres for y0, y1 in ((5.65, 7.65), (9.15, 11.2))])
        for y0, y1, out in ((5.2, 5.5, .12), (7.85, 8, .1), (8.72, 9, .12), (11.4, 11.62, .14)):
            wall.ledge(trim, 0, w, y0, y1, out)
        count = 3 if index == 1 else 1
        for k in range(count):
            t, y = w * (k + .5) / count, 8.36
            for dt, dy in ((-.11, 0), (.11, 0), (0, .11), (0, -.11)):
                panel(wall, 'glazing' if trim == 'cream' else 'sandstone', list(Point(t + dt, y + dy).buffer(.1, 2).exterior.coords)[:-1], .02 + abs(dy) * .05)
    ring = [middle + (p - middle) * 1.06 for p in foot]
    crown = [middle + (p - middle) * np.array([.35, .35]) for p in foot]
    for a, b, c, d in zip(ring, ring[1:], crown[1:], crown):
        model.quad(trim, (a[0], 11.62, a[1]), (b[0], 11.62, b[1]), (c[0], 12.1, c[1]), (d[0], 12.1, d[1]))
    model.flat(trim, Polygon(crown), 12.1)


def gatehouse(model):
    angle = math.radians(5.3)
    x, z = spot(493, 919)
    c, s = math.cos(angle), math.sin(angle)
    at = lambda u, v: np.array([x + u * c - v * s, z + u * s + v * c])
    point = lambda u, v, y: (float(at(u, v)[0]), y, float(at(u, v)[1]))
    top = 12.7
    for sign, trim in ((1, 'cream'), (-1, 'stone')):
        wall = Wall(model, at(sign * 6.2, -2.9), at(sign * 6.2, 2.9), at(sign, 0) - at(0, 0))
        m = 2.9
        arch = {'box': (m - 1.9, m + 1.9, .06, 3.75), 'arch': 1.25, 'depth': 6.2, 'reveal': 'sandstone', 'open': True, 'round': True}
        wall.build(trim, [(0, 0), (5.8, 0), (5.8, 5.2), (0, 5.2)], [arch])
        wall.build('brick', [(0, 5.2), (5.8, 5.2), (5.8, top), (0, top)])
        # Moulded arch rings, frieze and cornice.
        curve = lambda grow: [(m + (1.9 + grow) * math.cos(k * math.pi / 10), 2.5 + (1.25 + grow) * math.sin(k * math.pi / 10)) for k in range(11)]
        for grow, out in ((.04, .2), (.3, .1)):
            line = [(m + 1.9 + grow, .06), *curve(grow), (m - 1.9 - grow, .06)]
            for (t0, y0), (t1, y1) in zip(line, line[1:]):
                model.beam(trim, wall.at(t0, y0, out), wall.at(t1, y1, out), .16)
        for t in (m - 1.95, m + 1.95):
            panel(wall, 'glazing' if trim == 'cream' else 'sandstone', [(t - .16, 3.75), (t + .16, 3.95), (t - .16, 4.05)] if t < m else [(t + .16, 3.75), (t - .16, 3.95), (t + .16, 4.05)], .03)
        wall.ledge(trim, 0, 5.8, 4.2, 4.36, .22)
        wall.ledge(trim, 0, 5.8, 4.98, 5.24, .34)
        for i in range(10):
            t = .75 + i * .48
            model.beam(trim, wall.at(t - .2, 4.5, .06), wall.at(t + .2, 4.84, .06), .09)
        gate_oriel(model, at, sign, trim)
        wall.ledge(trim, 0, 5.8, 12.12, 12.24, .16)
        for i in range(12):
            wall.ledge(trim, .65 + i * .39, .83 + i * .39, 12.24, 12.44, .13)
        wall.ledge(trim, 0, 5.8, 12.44, 12.6, .2)
        for i in range(8):
            wall.ledge('brick', .7 + i * .58, 1.04 + i * .58, top, top + .42, .06, -.3)
            wall.ledge('grey stone', .67 + i * .58, 1.07 + i * .58, top + .42, top + .52, .1, -.34)
        wall.ledge('grey stone', 0, 5.8, top - .02, top + .06, .08, -.32)
        for v in (-3.45, 3.45):
            turret(model, *map(float, at(sign * 6.6, v)), angle, trim)
    for sign in (1, -1):
        wall = Wall(model, at(-6.2, sign * 2.9), at(6.2, sign * 2.9), at(0, sign) - at(0, 0))
        wall.build('brick', [(0, 0), (12.4, 0), (12.4, 11.8), (0, 11.8)])
        model.quad('slate', point(-5.9, sign * 3.1, 11.75), point(5.9, sign * 3.1, 11.75), point(5.9, 0, 13.4), point(-5.9, 0, 13.4))
    model.beam('lead', point(-5.9, 0, 13.45), point(5.9, 0, 13.45), .24, .16)
    # The red post box beside the outer arch.
    box = rectangle(tuple(at(6.9, 5.1)), angle, .55, .75)
    model.prism('post red', box, 0, 1.55)
    model.prism('post red', rectangle(tuple(at(6.9, 5.1)), angle, .65, .85), 1.55, 1.65)


def tower(model, east, north, size, top, wall, trim, angle=math.radians(5), clock=False):
    x, z = spot(east, north)
    h = top - GROUND
    shape = rectangle((x, z), angle, size, size)
    ring = list(shape.exterior.coords)
    model.flat('lead', shape, h - .6)
    for a, b in zip(ring, ring[1:]):
        out = np.array([b[1] - a[1], a[0] - b[0]])
        if np.dot(out, (np.array(a) + b) / 2 - (x, z)) < 0:
            out = -out
        w = Wall(model, a, b, out)
        m = size / 2
        built = w.build(wall, [(0, 0), (size, 0), (size, h), (0, h)], [
            {'box': (m - .45, m + .45, y, y + 2.2), 'arch': .8, 'frame': trim, 'mullions': (.5,), 'reveal': trim}
            for y in np.arange(3, h - 6, 4)] + [{'box': (m - .8, m + .8, h - 4.6, h - 1.8), 'arch': .9, 'frame': trim, 'mullions': (.33, .66)}])
        dress(w, built, trim)
        for y in (h - 5.2, h - 1.1):
            w.ledge(trim, -.1, size + .1, y, y + .25, .18)
        for i in range(int(size / .9)):
            w.ledge(wall, i * .9 + .1, i * .9 + .6, h, h + .6, .02, -.3)
        for t in (.2, size - .2):
            w.ledge(trim, t - .3, t + .3, 0, h - 5.2, .25)


def flat_block(model, east, north, width, depth, height, blockers, wall='brick', roof='lead'):
    centre = spot(east, north)
    h = height - GROUND
    shape = rectangle(centre, math.radians(5), width, depth)
    ring = list(shape.exterior.coords)
    model.flat(roof, shape, h - .3)
    for a, b in zip(ring, ring[1:]):
        out = np.array([b[1] - a[1], a[0] - b[0]])
        if np.dot(out, (np.array(a) + b) / 2 - centre) < 0:
            out = -out
        w = Wall(model, a, b, out, blockers)
        built = w.build(wall, [(0, 0), (w.length, 0), (w.length, h), (0, h)], list(lancets(model, w.length, h - .2, {'trim': 'stone'})))
        dress(w, built, 'stone')
        w.ledge('stone', -.06, w.length + .06, h, h + .14, .1, -.35)


def build():
    model = Model('rossall', PALETTE)
    big = {'roof': 'dark slate', 'pitch': 3.6, 'buttress': 7}
    west = Range((382, 958.5), (375, 868), 11.5, 15.2, 20.8, sides=(1,))
    school = Range((346.5, 870), (396, 865.8), 13, 17.4, 23.2, **big)
    north = [Range((380, 947.6), (409, 946), 12, 14.8, 19.3), Range((409, 946), (447, 944), 12, 13.6, 19.6, **big),
             Range((446, 943.8), (475, 941.8), 10.5, 14.3, 18.6), Range((473, 939), (499, 937.6), 9.5, 14.2, 18.1)]
    east = [Range((495.6, 943), (492.76, 921.9), 11, 14.5, 18.5, joined=(1,)), Range((492.68, 916.1), (481.6, 835), 11.5, 14.5, 18.5, joined=(-1,))]
    chapel = Range((431.8, 899.6), (455.6, 897.8), 8.2, 10.2, 16, wall='sandstone', trim='stone', roof='dark slate', chapel=True, buttress=3.4, pitch=3.4)
    ranges = [
        west, school, *north, *east, chapel,
        Range((399.8, 874), (398.7, 858.3), 9.5, 14, 18.6),
        Range((481, 839.6), (511, 837.2), 9.5, 14.3, 18.4, roof='dark slate'), Range((509.8, 834.5), (512.6, 866.5), 9.5, 14.3, 18),
        Range((352.4, 910), (351.2, 890.5), 8.5, 10.6, 13.8),
        Range((504, 902), (502.5, 885), 7.5, 9, 11.8), Range((519, 898), (518, 886), 8.5, 9.6, 13.4),
        Range((513, 883), (511.8, 869), 10, 9.4, 12.8, roof='dark slate'), Range((526, 902), (525.3, 893), 5, 8, 10.4),
        Range((523, 870), (533, 869.2), 7, 8.8, 11.6),
    ]
    gables = [
        Range(*g) for g in [
            ((408.7, 953), (407.8, 938.8), 6, 14.8, 20), ((446.8, 951.6), (445.9, 936.3), 6, 14.8, 20), ((474.5, 946.2), (473.6, 933.6), 7, 14.4, 19.2),
            ((394.6, 947), (394, 940.2), 6, 14.8, 18.8), ((378.5, 913), (369.5, 913.6), 6, 15.2, 19.6), ((378, 904.5), (369, 905.1), 6, 15.2, 19.6), ((376, 880.5), (367.5, 881.1), 6, 15.2, 19.8),
            ((363.8, 868), (363.2, 860.6), 7, 17.4, 22.6), ((490, 903), (497.6, 902.4), 7, 14.4, 18.4), ((485.6, 867), (492.4, 866.4), 7, 14.4, 18.4),
            ((489.4, 899), (482.4, 899.6), 6, 14.4, 18.4), ((487, 880), (480.2, 880.6), 6, 14.4, 18.4), ((495, 940.5), (502.4, 940), 7, 14.4, 18.4)]
    ]
    centre = Range((378.2, 909.1), (385.1, 908.6), 8, 16.3, 20.9, front=lambda m: [
        *[box for t in (2.1, 5.9) for y0, y1 in (*FLOORS, (8.35, 10.4)) for box in lights(m, None, t, y0, y1, 3, .56)],
        {'box': (3.8, 4.2, 12.3, 13.4), 'arch': .3, 'reveal': 'stone'}])
    gables.append(centre)
    everything = [*ranges, *gables]
    footprint = [(r.shape, r.eave) for r in everything]
    gate = (rectangle(spot(493.4, 918.5), math.radians(5), 16, 9), 14)
    for index, r in enumerate(everything):
        volume(model, r, [f for i, f in enumerate(footprint) if i != index] + [gate])
    quad_front(model, west, -1, [f for f in footprint if f[0] is not west.shape and f[0] is not centre.shape])
    for r, signs, pitch in [(west, (1,), 5), (north[0], (1, -1), 4.6), (north[2], (1, -1), 4.6), (north[3], (1, -1), 5), (east[0], (1, -1), 6), (east[1], (1, -1), 5.4),
                            (ranges[10], (1, -1), 5), (ranges[11], (1, -1), 6)]:
        blocked = [f for f in footprint if f[0] is not r.shape] + [gate]
        for sign in signs:
            dormers(model, r, sign, pitch, blocked)
    lean = math.radians(5)
    for e, n, base, top in [(385.4, 944.4, 14, 21.8), (380.7, 908.6, 17, 23.2), (381.4, 899.1, 14, 22.4), (382.9, 919.4, 14, 22.4), (374.4, 902, 15, 20.8), (402, 946.4, 18, 22.6),
                            (460, 942.9, 17, 22), (487, 938.2, 16.5, 21.6), (494.4, 931, 17, 22.4), (492.6, 915.8, 14, 21.6), (493, 922.4, 14, 20.6), (491.2, 907, 17, 22.6), (488.8, 890.5, 17, 22),
                            (486, 872, 17, 22), (484, 853, 17, 22), (497, 838.3, 17, 21.8), (511.2, 850, 16.6, 21.4), (518.6, 892, 12, 16.4), (398.9, 862, 17, 21.6)]:
        chimney(model, e, n, base, top, lean)
    for e, n, base, top in [(483.4, 889, 13, 21.5), (481.9, 871, 13, 21.5)]:
        chimney(model, e, n, base, top, lean + math.pi / 2, 1.7)
    gatehouse(model)
    tower(model, 463.2, 941, 4.2, 21, 'dark brick', 'stone')
    for e, n, w, d, h in [(351, 922, 11.5, 22, 10.6), (495.8, 871, 5.5, 15, 11), (446, 953.5, 14, 7.5, 10.6), (366, 926, 12, 3, 9)]:
        flat_block(model, e, n, w, d, h, footprint, roof='copper' if e == 446 else 'lead')
    # Vestry and bellcote of the old chapel.
    flat_block(model, 425.3, 902.4, 8, 9, 9.4, footprint, 'sandstone')
    x, z = spot(431.9, 899.6)
    for o in (-.75, .75):
        model.prism('sandstone', rectangle((x, z + o), lean, .8, .45), 10.2, 13.2)
    model.prism('stone', rectangle((x, z), lean, 1, 2.2), 13.2, 13.5)
    for side in (-1, 1):
        model.quad('stone', (x - .5, 13.5, z + side * 1.2), (x + .5, 13.5, z + side * 1.2), (x + .5, 14.9, z), (x - .5, 14.9, z))
        model.tri('stone', (x + side * .5, 13.5, z - 1.2), (x + side * .5, 13.5, z + 1.2), (x + side * .5, 14.9, z))
    model.lathe('metal', x, z, [(.45, 11.5), (.35, 11.9), (.2, 12.4), (0, 12.6)], 10)
    # Brick range and changing rooms that adjoin the main chapel.
    low = {'tall': 1.8, 'pitch': 4.2}
    annex = [Range((391.1, 821.5), (390, 804), 9.5, 13, 15.9), Range((390.5, 804), (389.8, 791.5), 7, 12.9, 15), Range((388.2, 792), (387.4, 783), 9.5, 9.8, 12.1, **low),
             Range((375, 787.5), (384, 786.8), 8, 10.2, 11.8, **low), Range((386.2, 784), (385.7, 770), 6.5, 10.2, 12.1, **low), Range((378, 765.6), (395, 764.8), 10.5, 10.3, 12.9, **low),
             Range((390, 806.5), (395.8, 806.1), 5, 13, 15.6)]
    solid = [(r.shape, r.eave) for r in annex]
    for index, r in enumerate(annex):
        volume(model, r, [s for i, s in enumerate(solid) if i != index])
    for e, n in [(391, 819), (390.4, 808.5), (390.2, 799), (389.9, 793)]:
        chimney(model, e, n, 14, 18, lean, 1.7)
    # Grounds: quadrangle lawns, drives and the field beyond.
    p = lambda e, n: tuple(spot(e, n))
    lawns = [Polygon([p(411, 916), (p(463, 912)), p(460, 884), p(409, 888)]), Polygon([p(388.5, 936), p(402, 935), p(397, 879), p(384.5, 880)]),
             Polygon([p(411, 866), p(452, 862), p(450, 848), p(410, 852)]), Polygon([p(409, 846), p(450, 843), p(447, 822), p(408, 826)]),
             Polygon([p(530, 884), p(541, 883), p(540, 872), p(529, 873)])]
    stripes = []
    for lawn in lawns[:4]:
        x0, y0, x1, y1 = lawn.bounds
        stripes += [lawn.intersection(rectangle((x0 + i * 3, (y0 + y1) / 2), lean, 1.5, 90)) for i in range(int((x1 - x0) / 3) + 2)]
    lawn = unary_union(lawns)
    walks = unary_union([path([p(424, 896), p(411, 897)], 2), path([p(383, 920.8), p(402, 919.3)], 1.7), path([p(381, 897.8), p(400, 896.3)], 1.7)]).intersection(lawn)
    court = Polygon([p(340, 962), p(548, 948), p(560, 826), p(503, 826), p(452, 815), p(404, 818), p(402, 856), p(340, 858)])
    drive = path([p(451, 813), p(434, 803), p(434.5, 797), p(442.5, 781), p(443.5, 774), p(443, 762), p(439, 748), p(424, 722)], 3.4)
    court = unary_union([court, drive, Polygon([p(396, 822), p(402, 823), p(410, 819), p(453, 816), p(434, 800), p(431, 788), p(419, 786.5), p(405, 788.5), p(394, 789.5)])])
    model.flat('asphalt', court.difference(lawn), .02)
    model.flat('paving', walks, .05)
    model.flat('lawn light', unary_union(stripes).difference(walks), .03)
    model.flat('lawn', unary_union([lawn, disc(200).difference(court)]).difference(unary_union(stripes)), .02)
    for shape in lawns[:4]:
        ring = list(shape.exterior.coords)
        for a, b in zip(ring, ring[1:]):
            model.beam('stone', (a[0], .06, a[1]), (b[0], .06, b[1]), .25, .14)
    for e, n in [(417, 910), (438, 912), (452, 908), (418, 890), (446, 888)]:
        x, z = spot(e, n)
        for o, y, w in [(0, .75, .7), (-.7, .42, .3), (.7, .42, .3)]:
            model.prism('paving', rectangle((x, z + o), 0, 1.9, w), y, y + .08)
        for o in (-.6, .6):
            model.beam('metal', (x + o, 0, z - .7), (x + o, .75, z + .3), .08)
    for e, n, r in [(523, 927, 5), (519, 911, 4.4), (526, 905, 4), (533, 912, 3.6), (520, 845, 5.4), (527, 853, 4.6), (518, 836, 4.4), (536, 860, 4), (541, 924, 4.2), (548, 905, 4.6)]:
        x, z = spot(e, n)
        model.tree(x, z, r)
    for i in (0, 1, 2, 3, 4, 5, 7, 8):
        x, z = spot(386.5 - i * .5 + model.random.uniform(-.4, .4), 936 - i * 6.2)
        model.tree(x, z, model.random.uniform(.7, 1.2), 1.4)
    edge = LineString([p(452, 809), p(438, 801), p(438.3, 797), p(446, 781), p(447, 774), p(446.4, 762), p(443, 750)])
    for i in range(int(edge.length / 2.4) + 1):
        post = edge.interpolate(i * 2.4)
        model.lathe('cream', post.x, post.y, [(.13, 0), (.13, .75), (.08, .86), (0, .88)], 6)
    for e, n in [(447.5, 803), (400, 815)]:
        x, z = spot(e, n)
        model.lathe('metal', x, z, [(.2, 0), (.2, .5), (.09, .7), (.07, 3.4), (.16, 3.5), (.28, 4.1), (.3, 4.15), (.08, 4.5), (0, 4.7)], 8)
    Chapel(model, spot(412, 772.75), math.radians(6.6)).build()
    hall = Hall(model, spot(463.3, 843.5), math.radians(7.4))
    offset = spot(475.9, 855.6) - hall.origin
    hall.build((float(offset @ hall.u), float(offset @ hall.v)), [p(473.6, 864.2), p(481, 863.6), p(477.5, 832.4), p(469.6, 833)])
    model.save('Gabled volumes read from Environment Agency 1m LiDAR (NERC EIDC) and OpenStreetMap footprints; details from the official aerial photograph')
