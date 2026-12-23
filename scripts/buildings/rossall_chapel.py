"""Rossall School Chapel (E. G. Paley 1861, south chapel by Robert Lorimer 1925).

Local frame: u east along the nave ridge, v south, metres. Plan and roof heights follow the 1 m LiDAR,
window tracery, buttresses and tower stages follow photographs from all four sides.
"""
import math

import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
from shapely.prepared import prep

from kit import Wall, polygons, unit

PALETTE = {
    'chapel': '#9a8060', 'chapel dark': '#87705a', 'chapel light': '#a88f6c', 'ashlar': '#8d795d', 'tracery': '#b39c78',
    'nave slate': '#7a817a', 'nave slate dark': '#6e7570', 'old slate': '#6f6d66', 'old slate dark': '#64625c',
    'chapel door': '#64262a', 'leading': '#33413c',
}
STRING = 3.75
NAVE, CHANCEL = 5.3, 4.5
WEST, EAST, END = -13.6, 16.6, 27.1
NORTH, SOUTH = -10.6, 17


def arc(half, rise, steps=7):
    """Right half of a two-centred arch, from the springing to the apex, around x = 0."""
    r = (half ** 2 + rise ** 2) / (2 * half)
    top = math.asin(min(1, rise / r))
    return [(half - r + r * math.cos(top * k / steps), r * math.sin(top * k / steps)) for k in range(steps + 1)]


def arch(t, y0, y1, width, rise):
    curve = arc(width / 2, rise)
    return [(t - width / 2, y0), (t + width / 2, y0), *[(t + x, y1 - rise + y) for x, y in curve],
            *[(t - x, y1 - rise + y) for x, y in reversed(curve[:-1])]]


def foil(x, y, radius, count, turn=math.pi / 2):
    lobe = radius * math.sin(math.pi / count) / (1 + math.sin(math.pi / count))
    lobes = [Point(x + (radius - lobe) * math.cos(turn + i * 2 * math.pi / count), y + (radius - lobe) * math.sin(turn + i * 2 * math.pi / count)).buffer(lobe * 1.06, 4)
             for i in range(count)]
    return unary_union([*lobes, Point(x, y).buffer(radius * .45, 4)])


def tracery(t, y0, y1, width, rise, lights):
    """Openings between the stone bars of a bar tracery window."""
    half, spring, bar = width / 2, y1 - rise, .1 + width * .008
    r = (half ** 2 + rise ** 2) / (2 * half)
    fit = lambda k: r - math.hypot(r - half, k * rise) - bar
    wide = (width - bar * (lights + 1)) / lights
    middle = (lights - 1) / 2
    heads = {2: (.12, .12), 3: (-.02, .16, -.02), 4: (.02, .02, .02, .02), 5: (-.06, .1, .0, .1, -.06)}[lights]
    holes = []
    for i in range(lights):
        x = t + (i - middle) * (wide + bar)
        top = spring + heads[i] * rise
        head = Polygon(arch(x, y0 + bar, top, wide, wide * .85))
        cusps = [Point(x + side * wide * .56, top - wide * .62).buffer(wide * .17, 3) for side in (-1, 1)]
        holes.append(head.difference(unary_union(cusps)))
    if lights == 2:
        circles = [(0, .5, fit(.5), 4)]
    elif lights == 4:
        circles = [(0, .43, fit(.43), 8)]
    else:
        circles = [(-.43, .34, half * .33, 5), (.43, .34, half * .33, 5), (0, .7 if lights == 5 else .68, min(fit(.7), half * .3), 5)]
    rings = [Point(t + dx * half, spring + dy * rise).buffer(radius, 8) for dx, dy, radius, _ in circles]
    holes += [foil(t + dx * half, spring + dy * rise, radius, count) for dx, dy, radius, count in circles]
    inner = Polygon(arch(t, y0, y1, width, rise)).buffer(-bar)
    spare = inner.difference(unary_union([h.buffer(bar) for h in holes[:lights]] + [ring.buffer(bar) for ring in rings])).buffer(-.03).buffer(.03)
    holes += [p for p in polygons(spare) if p.area > .025 and p.centroid.y > spring - .2]
    return [h.intersection(inner) for h in holes]


class Chapel:
    def __init__(self, model, origin, angle):
        self.model = model
        self.origin = np.asarray(origin, float)
        self.u = np.array([math.cos(angle), math.sin(angle)])
        self.v = np.array([-self.u[1], self.u[0]])
        self.angle = angle

    def flat(self, u, v):
        return self.origin + self.u * u + self.v * v

    def point(self, u, v, y):
        x, z = self.flat(u, v)
        return (float(x), float(y), float(z))

    def shape(self, points):
        return Polygon([self.flat(*p) for p in points])

    def wall(self, a, b, inside):
        a, b, inside = self.flat(*a), self.flat(*b), self.flat(*inside)
        along = unit(b - a)
        out = np.array([-along[1], along[0]])
        return Wall(self.model, a, b, out if np.dot(out, (a + b) / 2 - inside) > 0 else -out)

    def panel(self, wall, material, shape, forward):
        wall.model.fill(material, shape if hasattr(shape, 'geom_type') else Polygon(shape), lambda t, y: wall.at(t, y, forward))

    def chain(self, wall, material, points, forward, width):
        for a, b in zip(points, points[1:]):
            self.model.beam(material, wall.at(*a, forward), wall.at(*b, forward), width)

    def opening(self, wall, t, y0, y1, width, rise, lights=0, hood=True, material='leading', depth=.5):
        """Splayed arch with voussoirs, hoodmould and either tracery or a plain leaf. Returns the hole."""
        m = self.model
        outer, inner = arch(t, y0 - .12, y1 + .2, width + .36, rise + .1), arch(t, y0, y1, width, rise)
        for (a, b), (c, d) in zip(zip(outer, outer[1:] + outer[:1]), zip(inner, inner[1:] + inner[:1])):
            m.quad('tracery', wall.at(*a), wall.at(*b), wall.at(*d, -.24), wall.at(*c, -.24))
            m.quad('ashlar', wall.at(*c, -.24), wall.at(*d, -.24), wall.at(*d, -depth), wall.at(*c, -depth))
        glass = Polygon(inner)
        self.panel(wall, 'glazing' if material == 'leading' else material, glass, -depth)
        if lights:
            holes = tracery(t, y0, y1, width, rise, lights)
            plate = glass.difference(unary_union(holes))
            self.panel(wall, 'tracery', plate, -.26)
            for part in polygons(plate):
                for ring in part.interiors:
                    for a, b in zip(ring.coords, ring.coords[1:]):
                        m.quad('ashlar', wall.at(*a, -.26), wall.at(*b, -.26), wall.at(*b, -.4), wall.at(*a, -.4))
            y = y0 + .75
            while y < y1 - rise * .9:
                wall.rect('leading', t - width / 2, t + width / 2, y, y + .045, -depth + .03)
                y += .75
        ring = Polygon(arch(t, y1 - rise - .1, y1 + .5, width + .84, rise + .24)).difference(Polygon(arch(t, y1 - rise - .2, y1 + .2, width + .36, rise + .1)))
        self.panel(wall, 'ashlar', ring, .02)
        spring = y1 - rise
        for i, y in enumerate(np.arange(y0 - .1, spring - .2, .34)):
            reach = .42 if i % 2 else .24
            for side in (-1, 1):
                a, b = sorted((t + side * (width / 2 + .18), t + side * (width / 2 + .18 + reach)))
                wall.rect('ashlar', a, b, y, min(y + .33, spring), .02)
        if hood:
            curve = arc(width / 2 + .46, rise + .26)
            line = [*[(t + x, spring + y) for x, y in curve], *[(t - x, spring + y) for x, y in reversed(curve[:-1])]]
            self.chain(wall, 'ashlar', line, .08, .15)
            for side in (-1, 1):
                x = t + side * (width / 2 + .48)
                wall.ledge('ashlar', x - .14, x + .14, spring - .2, spring + .06, .2)
        wall.ledge('tracery', t - width / 2 - .24, t + width / 2 + .24, y0 - .3, y0 - .1, .1)
        return Polygon(outer)

    def face(self, wall, outline, holes=(), corners=(0, 1), plinth=True, string=True, blocks=.17):
        """Hammer-dressed wall: coursed stones in three tones, ashlar corners, plinth and string course."""
        m = self.model
        full = Polygon(outline).buffer(0)
        shape = full.difference(unary_union(list(holes))) if holes else full
        self.panel(wall, 'chapel', shape, 0)
        inside = prep(shape.difference(unary_union([h.buffer(.42) for h in holes])) if holes else shape)
        x0, y0, x1, y1 = full.bounds
        y = y0 + .02
        while y < y1:
            high = m.random.choice((.2, .26, .32))
            t = x0 + m.random.uniform(0, 1)
            while t < x1:
                wide = m.random.uniform(.32, .85)
                if m.random.random() < blocks * 2 and inside.contains(box(t, y, t + wide, y + high)):
                    wall.rect(m.random.choice(('chapel dark', 'chapel light', 'chapel light', 'ashlar')), t, t + wide, y, y + high, .012)
                t += wide + .03
            y += high + .03
        solid = prep(full.buffer(.01))
        for c in corners:
            t = c * wall.length
            for i, y in enumerate(np.arange(y0, y1, .36)):
                reach = .5 if i % 2 else .3
                a, b = (t, t + reach) if not c else (t - reach, t)
                if solid.contains(box(a, y, b, y + .34)):
                    wall.ledge('ashlar', a, b, y, y + .34, .035)
        gaps = sorted((h.bounds[0], h.bounds[2]) for h in holes if h.bounds[1] < .6)
        if plinth:
            for a, b in zip([0, *[g[1] for g in gaps]], [*[g[0] for g in gaps], wall.length]):
                wall.ledge('ashlar', a, b, 0, .85, .16)
                m.quad('ashlar', wall.at(a, .85, .16), wall.at(b, .85, .16), wall.at(b, 1.05, 0), wall.at(a, 1.05, 0))
        if string:
            gaps = sorted((h.bounds[0], h.bounds[2]) for h in holes if h.bounds[1] < STRING < h.bounds[3] - .1)
            for a, b in zip([0, *[g[1] for g in gaps]], [*[g[0] for g in gaps], wall.length]):
                wall.ledge('tracery', a, b, STRING - .18, STRING, .13)

    def buttress(self, wall, t, stages, width=.85, head=None):
        """Stages are (top, projection) from the ground up; head is the height of a gablet on the last one."""
        m, low = self.model, 0
        for i, (top, out) in enumerate(stages):
            wall.ledge('chapel', t - width / 2, t + width / 2, low, top, out)
            for k, y in enumerate(np.arange(low + .05, top - .3, .36)):
                reach = .34 if k % 2 else .2
                for a in (t - width / 2, t + width / 2 - reach):
                    wall.rect('ashlar', a, a + reach, y, y + .33, out + .015)
            behind = stages[i + 1][1] if i + 1 < len(stages) else 0
            a, b = t - width / 2 - .05, t + width / 2 + .05
            if i + 1 == len(stages) and head:
                apex = top + head
                m.tri('chapel', wall.at(a, top, out), wall.at(b, top, out), wall.at(t, apex, out))
                for x in (a, b):
                    edge = x + (.08 if x > t else -.08)
                    m.quad('ashlar', wall.at(edge, top - .08, out + .08), wall.at(t, apex + .1, out + .08), wall.at(t, apex + .1, 0), wall.at(edge, top - .08, 0))
                    m.beam('ashlar', wall.at(edge, top - .02, out + .02), wall.at(t, apex + .08, out + .02), .14)
            else:
                rise = (out - behind) * 1.5
                m.quad('ashlar', wall.at(a, top, out + .06), wall.at(b, top, out + .06), wall.at(b, top + rise, behind), wall.at(a, top + rise, behind))
                for x in (a, b):
                    m.tri('ashlar', wall.at(x, top, out + .06), wall.at(x, top, behind), wall.at(x, top + rise, behind))
                for k in range(1, 4):
                    f = k / 4
                    wall.rect('ashlar', a, b, top + rise * f - .05, top + rise * f + .03, out + .06 + (behind - out) * f + .03)
            if not i:
                wall.ledge('ashlar', t - width / 2 - .13, t + width / 2 + .13, 0, .85, out + .14)
                wall.ledge('tracery', t - width / 2 - .08, t + width / 2 + .08, STRING - .18, STRING, out + .1)
            low = top

    def roof(self, a, b, c, d, slate, courses=22):
        """Slated plane; a to b is the eave, d to c the ridge, each (u, v, y)."""
        m = self.model
        a, b, c, d = [np.array(self.point(*p)) for p in (a, b, c, d)]
        normal = unit(np.cross(b - a, d - a))
        normal = normal if normal[1] > 0 else -normal
        at = lambda s, k, lift=0: (a + (b - a) * s) * (1 - k) + (d + (c - d) * s) * k + normal * lift
        m.quad(slate, at(0, 0), at(1, 0), at(1, 1), at(0, 1))
        length = float(np.linalg.norm(b - a))
        for i in range(courses):
            k0, k1 = i / courses, (i + .92) / courses
            m.quad(slate, at(0, k0, .07), at(1, k0, .07), at(1, k1, .01), at(0, k1, .01))
            for _ in range(int(length * .35)):
                s = m.random.uniform(0, 1 - .5 / length)
                w = m.random.uniform(.25, .5) / length
                m.quad(slate + ' dark', at(s, k0, .08), at(s + w, k0, .08), at(s + w, k1, .02), at(s, k1, .02))
        m.beam('ashlar', at(0, 1, .06), at(1, 1, .06), .3, .2)

    def coping(self, low, high, width=.5):
        """Raised gable coping with a kneeler at its foot."""
        a, b = self.point(*low), self.point(*high)
        self.model.beam('ashlar', a, b, width, .24)
        self.model.beam('tracery', (a[0], a[1] - .16, a[2]), (b[0], b[1] - .16, b[2]), width * .7, .12)
        self.model.prism('ashlar', self.square(low[0], low[1], .62), low[2] - .5, low[2] + .16)

    def square(self, u, v, size, depth=None):
        s, d = size / 2, (depth or size) / 2
        return self.shape([(u - s, v - d), (u + s, v - d), (u + s, v + d), (u - s, v + d)])

    def cross(self, u, v, y, across, size=.42):
        """Wheel cross on a small pedestal; `across` is the direction of its arms."""
        m = self.model
        x, _, z = self.point(u, v, y)
        m.lathe('ashlar', x, z, [(.3, y - .1), (.3, y + .16), (.16, y + .3), (.1, y + .42), (.09, y + .9), (.15, y + .96), (.09, y + 1.02)], 8)
        side = (self.u if across == 'u' else self.v)
        middle = y + 1 + size
        at = lambda a, r: (x + side[0] * math.cos(a) * r, middle + math.sin(a) * r, z + side[1] * math.cos(a) * r)
        for i in range(12):
            m.beam('ashlar', at(i * math.pi / 6, size * .72), at((i + 1) * math.pi / 6, size * .72), .1, .12)
        for i in range(4):
            m.beam('ashlar', at(i * math.pi / 2, 0), at(i * math.pi / 2, size * 1.12), .12, .15)

    def parapet(self, wall, t0, t1, y0, y1, corbels=False):
        wall.ledge('ashlar', t0, t1, y1 - .16, y1, .3, -.4)
        wall.ledge('chapel', t0, t1, y0 + .2, y1 - .16, .12, -.3)
        wall.ledge('ashlar', t0, t1, y0, y0 + .2, .26)
        wall.ledge('ashlar', t0, t1, y0 - .1, y0, .14)
        if corbels:
            count = int((t1 - t0) / .36)
            for i in range(count):
                t = t0 + (t1 - t0) * (i + .5) / count
                self.model.beam('tracery', wall.at(t - .1, y0 + .24, .16), wall.at(t + .08, y1 - .2, .22), .13)

    def pipe(self, wall, t, y):
        wall.model.beam('metal', wall.at(t, .1, .14), wall.at(t, y, .14), .12)
        wall.ledge('metal', t - .16, t + .16, y - .1, y + .22, .3)

    def nave(self):
        ridge, foot = 16.1, 8.7
        middle = (0, 0)
        bays, piers = (-5.2, -.7, 3.9), (-7.55, -3, 1.6)
        for sign in (-1, 1):
            wall = self.wall((WEST, sign * NAVE), (EAST, sign * NAVE), middle)
            spots = bays if sign < 0 else (-10.1, *bays)
            holes = [self.opening(wall, u - WEST, 3.98, 7.75, 1.5, 1.35, 2) for u in spots]
            self.face(wall, [(0, 0), (EAST - WEST, 0), (EAST - WEST, 9), (0, 9)], holes)
            for u in piers:
                if sign < 0:
                    self.buttress(wall, u - WEST, [(3.75, 1.25), (6, .85)], .78, .95)
                else:
                    self.buttress(wall, u - WEST, [(3.75, 1.3), (6.3, .95)], .78)
                wall.ledge('chapel', u - WEST - .36, u - WEST + .36, 6.5, 8.4, .2)
            self.buttress(wall, .5, [(3.75, 1.3), (6.3, .95)], .95)
            self.parapet(wall, 0, EAST - WEST, 8.45, 9.35)
            for u in (-2.35, 6.4):
                self.pipe(wall, u - WEST, 8.2)
            self.roof((WEST + .2, sign * 4.95, foot), (EAST - .2, sign * 4.95, foot), (EAST - .2, 0, ridge), (WEST + .2, 0, ridge), 'nave slate', 26)
        for u, sign in ((WEST, -1), (EAST, 1)):
            wall = self.wall((u, -NAVE), (u, NAVE), middle)
            holes = [self.opening(wall, NAVE, 4.7, 12.1, 4.3, 3.7, 4)] if sign < 0 else []
            outline = [(0, 0 if sign < 0 else 8), (2 * NAVE, 0 if sign < 0 else 8), (2 * NAVE, 9.2), (NAVE, 16.75), (0, 9.2)]
            self.face(wall, outline, holes, plinth=sign < 0, string=sign < 0)
            back = self.wall((u - sign * .55, -NAVE), (u - sign * .55, NAVE), (u, 0))
            self.panel(back, 'chapel', [(0, 8), (2 * NAVE, 8), (2 * NAVE, 9.2), (NAVE, 16.75), (0, 9.2)], 0)
            for side in (-1, 1):
                self.coping((u - sign * .27, side * (NAVE + .1), 9.3), (u - sign * .27, 0, 16.85), .72)
            self.cross(u - sign * .27, 0, 16.95, 'v')
        # Tall piers that hold the west gable.
        wall = self.wall((WEST, -NAVE), (WEST, NAVE), middle)
        for t in (1.05, 2 * NAVE - 1.05):
            self.buttress(wall, t, [(3.75, 1.35), (8.6, 1.1), (10.9, .95)], 1.05)

    def chancel(self):
        ridge, foot = 14, 7.75
        middle = (20, 0)
        for sign in (-1, 1):
            wall = self.wall((EAST, sign * CHANCEL), (END, sign * CHANCEL), middle)
            holes = [self.opening(wall, u - EAST, 4.05, 7.1, 1.5, 1.3, 2) for u in (19.7, 23.3)] if sign < 0 else []
            self.face(wall, [(0, 0), (END - EAST, 0), (END - EAST, 8.2), (0, 8.2)], holes)
            self.parapet(wall, 0, END - EAST, 7.6, 8.5, True)
            self.roof((EAST, sign * 4.15, foot), (END - .2, sign * 4.15, foot), (END - .2, 0, ridge), (EAST, 0, ridge), 'old slate')
            if sign < 0:
                self.pipe(wall, .75, 7.4)
        wall = self.wall((END, -CHANCEL), (END, CHANCEL), middle)
        hole = self.opening(wall, CHANCEL, 4.1, 11.3, 4.1, 3.6, 5)
        self.face(wall, [(0, 0), (2 * CHANCEL, 0), (2 * CHANCEL, 8.1), (CHANCEL, 14.55), (0, 8.1)], [hole])
        for side in (-1, 1):
            self.coping((END - .25, side * (CHANCEL + .05), 8.3), (END - .25, 0, 14.65), .7)
        self.cross(END - .25, 0, 14.75, 'v')
        # Square corner turrets with gablets at the string course and above the parapet.
        for v in (-CHANCEL - .25, CHANCEL + .25):
            u, half = END + .1, .85
            self.model.prism('chapel', self.square(u, v, half * 2), 0, 8.7)
            self.model.prism('ashlar', self.square(u, v, half * 2 + .3), 0, .9)
            for y in (STRING - .18, 5.6, 8.1):
                self.model.prism('tracery', self.square(u, v, half * 2 + .24), y, y + .18)
            self.model.prism('ashlar', self.square(u, v, half * 2 + .3), 8.6, 8.8)
            for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
                side = self.wall((u + a[0] * half, v + a[1] * half), (u + b[0] * half, v + b[1] * half), (u, v))
                self.face(side, [(0, 0), (1.7, 0), (1.7, 8.6), (0, 8.6)], plinth=False, string=False)
                for y, w in ((3.75, .62), (7.2, .5)):
                    self.panel(side, 'chapel light', [(.85 - w, y), (.85 + w, y), (.85, y + w * 1.7)], .2)
                    for s in (-1, 1):
                        self.model.quad('ashlar', side.at(.85 + s * (w + .06), y - .06, .26), side.at(.85, y + w * 1.7 + .1, .26), side.at(.85, y + w * 1.7 + .1, 0), side.at(.85 + s * (w + .06), y - .06, 0))
                        self.model.beam('ashlar', side.at(.85 + s * (w + .06), y - .02, .24), side.at(.85, y + w * 1.7 + .08, .24), .1)
                x, y, z = side.at(.85, 9, -.12)
                self.model.lathe('ashlar', x, z, [(.18, 8.75), (.16, 9), (.2, 9.05), (.07, 9.4), (.1, 9.48), (0, 9.6)], 6)

    def transept(self):
        """North transept with its own small porch."""
        m = self.model
        mid, half, eave, ridge = 11.4, 4.55, 7.55, 13.95
        middle = (mid, -7)
        front = self.wall((mid - half, NORTH), (mid + half, NORTH), middle)
        window = self.opening(front, half, 4.35, 10.3, 2.75, 2.5, 3)
        door = Polygon([(half - .95, 0), (half + .95, 0), (half + .95, 2.8), (half - .95, 2.8)])
        self.face(front, [(0, 0), (2 * half, 0), (2 * half, eave), (half, 14.4), (0, eave)], [window, door])
        for x, y in ((0, .32), (.24, 0), (0, -.32), (-.24, 0)):
            self.panel(front, 'glazing', Point(half + x, 12.6 + y).buffer(.16, 3), .02)
        front.rect('glazing', half - .08, half + .08, 12.3, 12.9, .025)
        for side in (-1, 1):
            self.coping((mid + side * (half + .08), NORTH + .25, eave + .1), (mid, NORTH + .25, 14.5), .68)
            u = mid + side * half
            wall = self.wall((u, NORTH), (u, -NAVE), middle)
            length = -NORTH - NAVE
            if side > 0:
                for t, y0, y1, w in ((2.7, 1.6, 2.5, .8), (3.9, 4.7, 5.9, .42)):
                    wall.ledge('tracery', t - w / 2 - .16, t + w / 2 + .16, y0 - .16, y1 + .16, .04)
                    wall.rect('glazing', t - w / 2, t + w / 2, y0, y1, .05)
            self.face(wall, [(0, 0), (length, 0), (length, eave), (0, eave)], corners=(0,))
            wall.ledge('ashlar', 0, length, eave - .25, eave, .16)
            m.beam('metal', wall.at(0, eave + .02, .3), wall.at(length, eave + .02, .3), .16)
            self.roof((mid + side * (half + .3), NORTH + .2, eave - .1), (mid + side * (half + .3), -NAVE + .5, eave - .1), (mid, -1.2, ridge), (mid, NORTH + .2, ridge), 'nave slate')
            self.buttress(front, half + side * (half - .45), [(3.75, 1.2), (6.1, .85)], .9, 1.15)
            self.buttress(wall, .5, [(3.75, 1.1), (6.1, .8)], .9, 1.15)
        self.cross(mid, NORTH + .25, 14.6, 'u')
        self.porch(mid, NORTH, 1.15, 1.55, 2.35, 4.45, 3.0, 1.25)

    def porch(self, mid, v, reach, half, eave, apex, door, width):
        """Gabled doorway standing in front of a wall that faces north."""
        m = self.model
        front = self.wall((mid - half, v - reach), (mid + half, v - reach), (mid, v))
        hole = self.opening(front, half, .32, door, width, width * .95, 0, True, 'chapel door', .7)
        self.face(front, [(0, 0), (2 * half, 0), (2 * half, eave), (half, apex), (0, eave)], [hole], string=False)
        for k in range(1, 4):
            t = half + (k - 2) * width / 4
            front.rect('chapel dark' if k == 2 else 'chapel door', t - .02, t + .02, .35, door - .4, -.68)
        for side in (-1, 1):
            u = mid + side * half
            wall = self.wall((u, v - reach), (u, v), (mid, v))
            self.face(wall, [(0, 0), (reach, 0), (reach, eave), (0, eave)], corners=(0,), string=False)
            edge = mid + side * (half + .16)
            m.quad('ashlar', self.point(edge, v - reach - .1, eave - .1), self.point(edge, v, eave - .1), self.point(mid, v, apex + .12), self.point(mid, v - reach - .1, apex + .12))
            self.coping((edge, v - reach, eave), (mid, v - reach, apex + .2), .36)
        for i in range(3):
            m.prism('paving', self.square(mid, v - reach - .35 - .3 * (2 - i) / 2, width + 1.4 - i * .3, 1.4 - i * .4), 0, .11 * (i + 1))

    def south(self):
        """Lorimer's double-gabled south chapel."""
        m = self.model
        west, east, valley = 6.9, 23.55, 15.33
        mids, ridge = (11.4, 19.25), 13.9
        eaves = (7.15, 7.45)
        middle = (15, 10)
        front = self.wall((west, SOUTH), (east, SOUTH), middle)
        t = lambda u: u - west
        holes = [self.opening(front, t(u), 4.3, 10.1, 2.3, 2.1, 3) for u in mids]
        self.face(front, [(0, 0), (t(east), 0), (t(east), eaves[1]), (t(mids[1]), 14.35), (t(valley), 8.35), (t(mids[0]), 14.35), (0, eaves[0])], holes)
        for u in mids:
            front.rect('tracery', t(u) - .32, t(u) + .32, 12, 13, .02)
            self.panel(front, 'glazing', arch(t(u), 12.1, 12.95, .36, .3), .03)
        for u in (west + .5, valley, east - .5):
            self.buttress(front, t(u), [(3.75, 1.45), (5.9, 1.05)], 1)
        self.pipe(front, t(valley) + .75, 7.6)
        for u, mid, foot in ((west, mids[0], eaves[0]), (valley, mids[0], 8.35), (valley, mids[1], 8.35), (east, mids[1], eaves[1])):
            self.coping((u, SOUTH - .25, foot + .1), (mid, SOUTH - .25, 14.45), .66)
            low = foot - .1
            stop = NAVE - .5 if mid == mids[0] else CHANCEL - .5
            self.roof((u, SOUTH - .2, low), (u, stop, low), (mid, 1.2 if mid == mids[0] else 0, ridge), (mid, SOUTH - .2, ridge), 'old slate')
        for u in mids:
            m.prism('ashlar', self.square(u, SOUTH - .25, .6), 14.3, 14.8)
        side = self.wall((west, NAVE), (west, SOUTH), middle)
        length = SOUTH - NAVE
        door = self.opening(side, 4.6, .1, 3.1, 1.5, .6, 0, False, 'chapel door')
        self.face(side, [(0, 0), (length, 0), (length, eaves[0]), (0, eaves[0])], [door], corners=(1,))
        side.ledge('ashlar', 0, length, eaves[0] - .25, eaves[0], .16)
        m.beam('metal', side.at(0, eaves[0], .3), side.at(length, eaves[0], .3), .16)
        self.buttress(side, length - .5, [(3.75, 1.3), (5.9, .95)], 1)
        self.block([(west - 1.9, NAVE), (west, NAVE), (west, NAVE + 3.4), (west - 1.9, NAVE + 3.4)], 2.6)
        side = self.wall((east, CHANCEL), (east, SOUTH), middle)
        length = SOUTH - CHANCEL
        self.face(side, [(0, 0), (length, 0), (length, eaves[1]), (0, eaves[1])], corners=(1,))
        self.parapet(side, 0, length, 7.2, 8)
        self.buttress(side, length - .5, [(3.75, 1.4), (5.7, 1)], 1, 1.3)
        self.pipe(side, length - 2.3, 6.9)
        # Canted sacristy bay.
        ring = [(east, 13.6), (east + 1.9, 13.6), (east + 3.5, 12.2), (east + 3.5, 8.8), (east + 1.9, 7.3), (east, 7.3)]
        for i, (a, b) in enumerate(zip(ring, ring[1:])):
            wall = self.wall(a, b, (east, 10.5))
            top = 8.1 if i in (0, 4) else 8.75
            holes = []
            if i in (1, 2, 3):
                x = wall.length / 2
                wall.ledge('tracery', x - .52, x + .52, 3.95, 6.6, .05)
                self.panel(wall, 'glazing', arch(x, 4.1, 6.4, .66, .5), .06)
                wall.ledge('ashlar', x - .6, x + .6, 6.6, 6.76, .16)
            self.face(wall, [(0, 0), (wall.length, 0), (wall.length, top), (0, top)], holes)
            wall.ledge('ashlar', -.06, wall.length + .06, top - .1, top + .14, .16, -.35)
        m.flat('lead', self.shape(ring), 7.9)

    def block(self, ring, height, windows=()):
        """Low flat-roofed stone building with a coped parapet."""
        middle = np.mean(ring, axis=0)
        self.model.flat('lead', self.shape(ring), height - .35)
        for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
            wall = self.wall(a, b, middle)
            for index, t in windows:
                if index == i:
                    for k in (-1, 0, 1):
                        self.panel(wall, 'glazing', arch(t + k * .5, 1.55, 2.95, .38, .32), .07)
                    wall.ledge('tracery', t - .85, t + .85, 1.4, 3.1, .05)
            self.face(wall, [(0, 0), (wall.length, 0), (wall.length, height), (0, height)], string=False)
            wall.ledge('ashlar', -.1, wall.length + .1, height - .5, height - .36, .12)
            wall.ledge('ashlar', -.1, wall.length + .1, height, height + .14, .14, -.35)

    def tower(self):
        """Octagonal bell tower with a stone spire over the north-west porch."""
        m = self.model
        u, v, r = -9.8, -6.6, 1.86
        x, _, z = self.point(u, v, 0)
        ring = lambda material, profile: m.lathe(material, x, z, profile, 8, self.angle)
        spot = lambda i, radius: (u + radius * math.cos(i * math.pi / 4), v + radius * math.sin(i * math.pi / 4))
        for i in range(8):
            wall = self.wall(spot(i, r), spot(i + 1, r), (u, v))
            w = wall.length
            self.face(wall, [(0, 0), (w, 0), (w, 12.6), (0, 12.6)], string=False, blocks=.24)
            self.panel(wall, 'ashlar', Point(w / 2, 7.55).buffer(.4, 4), .03)
            self.panel(wall, 'glazing', foil(w / 2, 7.55, .3, 4), .045)
            # Belfry: paired cusped lancets under one arch, open to the sky.
            pair = [Polygon(arch(w / 2 + s * .27, 12.95, 14.45, .4, .42)) for s in (-1, 1)]
            eye = Point(w / 2, 14.7).buffer(.13, 3)
            face = Polygon([(0, 12.6), (w, 12.6), (w, 15.35), (0, 15.35)]).difference(unary_union([*pair, eye]))
            self.panel(wall, 'chapel dark', face, 0)
            self.panel(wall, 'chapel dark', face, -.28)
            for hole in (*pair, eye):
                edge = list(hole.exterior.coords)
                for a, b in zip(edge, edge[1:]):
                    m.quad('ashlar', wall.at(*a), wall.at(*b), wall.at(*b, -.28), wall.at(*a, -.28))
            curve = arc(.56, .72, 5)
            self.chain(wall, 'ashlar', [*[(w / 2 + a, 14.22 + b) for a, b in curve], *[(w / 2 - a, 14.22 + b) for a, b in reversed(curve[:-1])]], .06, .1)
            for t in (.02, w / 2, w - .02):
                bx, _, bz = wall.at(t, 0, .06)
                m.lathe('ashlar', bx, bz, [(.12, 12.85), (.07, 12.95), (.06, 14.0), (.13, 14.2), (.13, 14.28)], 6)
        for y, out, high in ((4.75, .16, .24), (8.95, .13, .2), (12.55, .2, .28), (15.2, .26, .32)):
            ring('ashlar', [(r, y - .1), (r + out, y), (r + out, y + high * .6), (r - .02, y + high)])
        floor = Polygon([self.flat(*spot(i, r - .05)) for i in range(8)])
        m.flat('lead', floor, 12.7)
        m.flat('chapel dark', floor, 15.3)
        base, tip = 15.5, 21.3
        slope = lambda y: (r + .12) * (tip - y) / (tip - base) + .07
        levels = np.linspace(base, tip, 15)
        for i, (y0, y1) in enumerate(zip(levels, levels[1:])):
            ring(('chapel', 'chapel light', 'chapel', 'ashlar')[i % 4], [(slope(y0) + .025, y0), (slope(y1), y1)])
        for i in range(8):
            m.beam('ashlar', self.point(*spot(i, slope(base) + .02), base), self.point(*spot(i, slope(tip) + .02), tip), .1)
        for level, faces in ((16.9, (0, 2, 4, 6)), (18.3, (1, 3, 5, 7))):
            for i in faces:
                near, far = slope(level) * math.cos(math.pi / 8), slope(level + .75) * math.cos(math.pi / 8)
                a = (i + .5) * math.pi / 4
                out, side = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
                at = lambda s, d, y: self.point(*(np.array([u, v]) + out * d + side * s), y)
                m.tri('glazing', at(-.17, near + .1, level), at(.17, near + .1, level), at(0, near + .1, level + .62))
                for s in (-1, 1):
                    m.quad('ashlar', at(s * .26, near + .14, level - .05), at(0, near + .14, level + .78), at(0, far - .1, level + .78), at(s * .26, near - .1, level - .05))
        m.lathe('ashlar', x, z, [(.1, tip - .1), (.2, tip + .06), (.24, tip + .2), (.1, tip + .36), (.05, tip + .5)], 8)
        m.beam('metal', (x, tip + .4, z), (x, tip + 1.9, z), .07)
        for y, reach in ((tip + .95, .3), (tip + 1.55, .22)):
            m.beam('metal', self.point(u - reach, v, y), self.point(u + reach, v, y), .06)
        m.beam('metal', self.point(u, v - .3, tip + 1.25), self.point(u, v + .36, tip + 1.25), .06, .14)

    def entrance(self):
        """North-west porch and the link to the brick range."""
        self.block([(-18, -11.6), (-7.9, -11.6), (-7.9, -5.3), (-18, -5.3)], 4.5, [(0, 4.9)])
        self.block([(-17.5, -5.3), (-13.6, -5.3), (-13.6, -1.8), (-17.5, -1.8)], 4.5)
        front = self.wall((-18, -11.6), (-7.9, -11.6), (-12, -8))
        for t in (.5, 3.2):
            self.buttress(front, t, [(2.9, .6)], .6)
        self.porch(-10.1, -11.6, .9, 2, 3.2, 5.7, 3.45, 1.35)

    def build(self):
        self.nave()
        self.chancel()
        self.transept()
        self.south()
        self.entrance()
        self.tower()
        for u, v, radius in ((24.4, -6.1, 1.2), (20.6, -6.2, 1.1), (-6.4, -7.6, 1.8)):
            x, _, z = self.point(u, v, 0)
            self.model.tree(x, z, radius, radius * 1.4)
