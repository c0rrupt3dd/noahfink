"""Rossall School dining hall and clock tower (Hubert Worthington, around 1930).

Local frame: u east across the hall, v south along its ridge, metres. Plan and heights follow the 1 m LiDAR.
The LiDAR has filtered the tower out, so its place and height come from the aerial photograph.
"""
import math

import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
from shapely.prepared import prep

from kit import Frame, Wall

PALETTE = {
    'hall': '#9c8d78', 'hall light': '#a89982', 'hall dark': '#8e7f6b', 'cast stone': '#bbae96', 'hall base': '#8d8072',
    'hall slate': '#7d7b77', 'hall slate dark': '#73716e', 'terrace': '#6f8583', 'clock': '#20262b', 'gilt': '#c9a24a', 'pole': '#e8e6df',
}
HALF, GABLE = 8.4, 4.65
NORTH, SOUTH = -22.4, 17.6
FRONT, BACK = -23.6, 23.3
BASE, CORNICE, ATTIC = 3.2, 8.95, 10.4


def round_arch(t, y0, y1, width, steps=12):
    r = width / 2
    return [(t - r, y0), (t + r, y0), *[(t + r * math.cos(math.pi * k / steps), y1 - r + r * math.sin(math.pi * k / steps)) for k in range(steps + 1)]]


class Hall(Frame):
    def reveal(self, wall, shape, depth, material='hall dark'):
        for a, b in zip(shape, shape[1:] + shape[:1]):
            self.model.quad(material, wall.at(*a), wall.at(*b), wall.at(*b, -depth), wall.at(*a, -depth))

    def window(self, wall, t, y0, y1, width):
        """Round-headed sash with a brick arch and stone sill. Returns the hole."""
        shape = round_arch(t, y0, y1, width)
        self.reveal(wall, shape, .4)
        self.panel(wall, 'glazing', shape, -.4)
        self.panel(wall, 'frame', Polygon(shape).difference(Polygon(shape).buffer(-.09)), -.3)
        spring = y1 - width / 2
        for x in (-width / 6, width / 6):
            wall.rect('frame', t + x - .035, t + x + .035, y0, y1 - .12, -.29)
        for y in np.arange(y0 + .7, spring + .1, .7):
            wall.rect('frame', t - width / 2, t + width / 2, y - .03, y + .03, -.28)
        ring = Polygon(round_arch(t, spring, y1 + .34, width + .68)).difference(Polygon(round_arch(t, spring - .1, y1, width)))
        self.panel(wall, 'hall dark', ring, .03)
        self.ribs(wall, t, spring, width / 2, width / 2 + .34, 9, .04)
        wall.ledge('cast stone', t - width / 2 - .15, t + width / 2 + .15, y0 - .2, y0, .14)
        return Polygon(shape)

    def ribs(self, wall, t, spring, inner, outer, count, forward):
        for k in range(1, count):
            a = math.pi * k / count
            self.model.beam('hall base', wall.at(t + inner * math.cos(a), spring + inner * math.sin(a), forward), wall.at(t + outer * math.cos(a), spring + outer * math.sin(a), forward), .04)

    def face(self, wall, outline, holes=(), quoins=()):
        """Fine brickwork in three close tones with raised corner blocks."""
        m = self.model
        shape = Polygon(outline).difference(unary_union(list(holes))) if holes else Polygon(outline)
        self.panel(wall, 'hall', shape, 0)
        inside = prep(shape.difference(unary_union([h.buffer(.4) for h in holes])) if holes else shape)
        x0, y0, x1, y1 = shape.bounds
        for y in np.arange(y0 + .02, y1, .3):
            t = x0 + m.random.uniform(0, 3)
            while t < x1:
                wide = m.random.uniform(.6, 1.8)
                if inside.contains(box(t, y, t + wide, y + .28)):
                    wall.rect(m.random.choice(('hall light', 'hall dark')), t, t + wide, y, y + .28, .012)
                t += wide + m.random.uniform(.6, 3.2)
        for end in quoins:
            for i, y in enumerate(np.arange(max(y0, BASE + .5), 8, .5)):
                reach = 1.05 if i % 2 else .75
                t0 = 0 if end == 0 else wall.length - reach
                wall.ledge('hall light', t0, t0 + reach, y, y + .43, .07)

    def base(self, wall, top=BASE, holes=()):
        """Channelled brick courses on a stone plinth, closed by a moulded band."""
        gaps = sorted(holes)
        spans = lambda y: zip([0, *[b for a, b, h in gaps if h > y]], [*[a for a, b, h in gaps if h > y], wall.length])
        self.panel(wall, 'hall dark', box(0, 0, wall.length, top).difference(unary_union([box(a, 0, b, h) for a, b, h in gaps])), 0)
        for a, b in spans(0):
            wall.ledge('cast stone', a, b, 0, .5, .16)
        rows = 6
        step = (top - .5) / rows
        for i in range(rows):
            y = .5 + step * i
            for a, b in spans(y):
                wall.ledge('hall base', a, b, y + .07, y + step - .05, .14)
        for y0, y1, out in ((top, top + .12, .16), (top + .12, top + .3, .3), (top + .3, top + .42, .2)):
            wall.ledge('cast stone', -out, wall.length + out, y0, y1, out)

    def cornice(self, wall, y=CORNICE, attic=ATTIC):
        """Main cornice with the plain attic parapet above it."""
        for y0, y1, out in ((y - 1.05, y - .93, .07), (y - .4, y - .24, .16), (y - .24, y - .06, .42), (y - .06, y + .06, .55)):
            wall.ledge('cast stone', -out, wall.length + out, y0, y1, out)
        if attic:
            wall.ledge('cast stone', -.06, wall.length + .06, attic - .16, attic, .08, -.5)

    def side(self, sign):
        m = self.model
        wall = self.wall((sign * HALF, NORTH), (sign * HALF, SOUTH), (0, 0))
        length = wall.length
        bays = [3.6 + (length - 7.2) * i / 5 for i in range(6)]
        holes = [self.window(wall, t, 4.7, 7.1, 1.15) for t in bays]
        self.face(wall, [(0, BASE), (length, BASE), (length, ATTIC), (0, ATTIC)], holes, (0, 1))
        self.base(wall)
        self.cornice(wall)
        for a, b in zip(bays, bays[1:]):
            t = (a + b) / 2
            wall.ledge('hall light', t - .75, t + .75, 4.7, 7.1, .05)
            wall.ledge('hall', t - .55, t + .55, 4.9, 6.9, .08)
        for t in (bays[1] - 2, bays[3] - 2, bays[4] + 2):
            m.beam('metal', wall.at(t, .1, .2), wall.at(t, 8.4, .2), .12)
            wall.ledge('metal', t - .16, t + .16, 8.2, 8.5, .34)
        # Inner face of the attic: brick panels between posts.
        inner = self.wall((sign * (HALF - .5), NORTH), (sign * (HALF - .5), SOUTH), (sign * HALF, 0))
        inner.rect('dark brick', 0, length, 8.7, ATTIC, 0)
        for i in range(17):
            t = .2 + (length - .4) * i / 16
            inner.ledge('hall', t - .18, t + .18, 8.7, ATTIC, .12)
        # Corner steps next to the south gable.
        step = 6.2
        for a, b in (((sign * HALF, SOUTH), (sign * step, SOUTH)), ((sign * step, SOUTH), (sign * step, 20.4)), ((sign * step, 20.4), (sign * GABLE, 20.4))):
            wall = self.wall(a, b, (0, 10))
            self.face(wall, [(0, BASE), (wall.length, BASE), (wall.length, ATTIC), (0, ATTIC)])
            self.base(wall)
            self.cornice(wall)
        wall = self.wall((sign * GABLE, NORTH), (sign * HALF, NORTH), (0, 0))
        self.face(wall, [(0, BASE), (wall.length, BASE), (wall.length, ATTIC), (0, ATTIC)], (), (1,))
        self.base(wall)
        self.cornice(wall)
        # Slate roof behind the parapet.
        ridge, foot = 12.3, 8.75
        at = lambda k, v, lift=0: self.point(sign * 7.3 * (1 - k), v, foot + (ridge - foot) * k + lift)
        v0, v1 = FRONT + 2, BACK - 2
        m.quad('hall slate', at(0, v0), at(0, v1), at(1, v1), at(1, v0))
        for i in range(20):
            k0, k1 = i / 20, (i + .92) / 20
            m.quad('hall slate', at(k0, v0, .08), at(k0, v1, .08), at(k1, v1, .01), at(k1, v0, .01))
            for _ in range(16):
                v = m.random.uniform(v0, v1 - .6)
                w = m.random.uniform(.3, .6)
                m.quad('hall slate dark', at(k0, v, .09), at(k0, v + w, .09), at(k1, v + w, .02), at(k1, v, .02))
        m.beam('lead', at(1, v0, .1), at(1, v1, .1), .3, .16)

    def roof_floor(self):
        self.model.flat('lead', self.shape([(-HALF, NORTH), (-GABLE, NORTH), (-GABLE, NORTH + 1), (GABLE, NORTH + 1), (GABLE, NORTH), (HALF, NORTH), (HALF, SOUTH), (6.2, SOUTH), (6.2, 20.4), (-6.2, 20.4), (-6.2, SOUTH), (-HALF, SOUTH)]), 8.72)

    def gable(self, v, back, north):
        """Raised centrepiece with a deep arched niche, oculi, arms and a ball finial."""
        m = self.model
        wall = self.wall((-GABLE, v), (GABLE, v), (0, 0))
        mid, shoulder, apex = GABLE, 12.35, 14.2
        half, spring, deep = 1.75, 9.7, 1.5
        niche = Polygon([(mid - half, BASE), (mid + half, BASE), (mid + half, spring), *round_arch(mid, spring, spring + half, half * 2, 16)[2:], (mid - half, spring)]).buffer(0)
        outline = [(0, BASE), (2 * mid, BASE), (2 * mid, 11.9), (2 * mid - .18, shoulder), (mid, apex), (.18, shoulder), (0, 11.9)]
        oculi = [Point(mid + s * 3.35, 10.95).buffer(.3, 5) for s in (-1, 1)]
        self.face(wall, outline, [niche, *oculi])
        edge = list(niche.exterior.coords)[:-1]
        self.reveal(wall, edge, deep, 'hall')
        behind = Wall(m, wall.at(0, 0, -deep)[::2], wall.at(2 * mid, 0, -deep)[::2], wall.out)
        hole = self.window(behind, mid, 4.75, 6.95, 1.5)
        self.face(behind, list(niche.exterior.coords), [hole])
        for o in oculi:
            self.reveal(wall, list(o.exterior.coords)[:-1], .25)
            self.panel(wall, 'glazing', o, -.25)
            self.panel(wall, 'cast stone', o.buffer(.17).difference(o), .05)
        # Voussoirs and scrolled keystone.
        ring = Polygon(round_arch(mid, spring, spring + half + .85, half * 2 + 1.7, 16)).difference(Polygon(round_arch(mid, spring - .1, spring + half, half * 2, 16)))
        self.panel(wall, 'hall light', ring, .06)
        self.ribs(wall, mid, spring, half, half + .85, 19, .075)
        for k in range(3):
            wall.ledge('cast stone', mid - .36 + k * .26, mid - .16 + k * .26, spring + half - .15, spring + half + .95, .34 - .06 * abs(k - 1))
        wall.ledge('cast stone', mid - .42, mid + .42, spring + half + .92, spring + half + 1.05, .42)
        # School arms in a round frame.
        self.panel(behind, 'cast stone', Point(mid, 9.45).buffer(1.02, 8).difference(Point(mid, 9.45).buffer(.84, 8)), .16)
        self.panel(behind, 'hall light', Point(mid, 9.45).buffer(.84, 8), .06)
        self.panel(behind, 'cast stone', [(mid - .45, 9.8), (mid + .45, 9.8), (mid + .42, 9.2), (mid, 8.75), (mid - .42, 9.2)], .18)
        self.panel(behind, 'cast stone', [(mid - .28, 9.86), (mid + .28, 9.86), (mid + .1, 10.3), (mid, 10.62), (mid - .1, 10.3)], .18)
        # Piers with sunk panels carry the cornice on both sides of the niche.
        for t0, t1 in ((0, mid - half), (mid + half, 2 * mid)):
            t = (t0 + t1) / 2
            wall.ledge('hall dark', t - .72, t + .72, 4.3, 8, .05)
            wall.ledge('hall', t - .46, t + .46, 4.5, 7.7, .07)
            for y0, y1, out in ((CORNICE - .4, CORNICE - .24, .2), (CORNICE - .24, CORNICE - .06, .48), (CORNICE - .06, CORNICE + .06, .62)):
                wall.ledge('cast stone', t0 - (out if not t0 else 0), t1 + (out if t0 else 0), y0, y1, out)
        for x, y, w, h in ((0, 13.05, .07, .42), (0, 13.16, .2, .06), (0, 12.94, .2, .06)):
            wall.rect('clock', mid + x - w / 2, mid + x + w / 2, y - h / 2, y + h / 2, .02)
        # Return walls, shallow roof and coping.
        for sign in (-1, 1):
            side = self.wall((sign * GABLE, v), (sign * GABLE, back), (0, (v + back) / 2))
            low = BASE if abs(v) > abs(NORTH) else 8.7
            self.face(side, [(0, low), (side.length, low), (side.length, shoulder), (0, shoulder)])
            self.base(side)
            self.cornice(side, attic=None)
            m.quad('cast stone', self.point(sign * (GABLE + .12), v, shoulder), self.point(sign * (GABLE + .12), back, shoulder), self.point(0, back, apex + .12), self.point(0, v, apex + .12))
            m.beam('cast stone', self.point(sign * (GABLE - .1), v, shoulder + .06), self.point(0, v, apex + .12), .5, .2)
            x, _, z = self.point(sign * (GABLE - .15), v, 0)
            m.lathe('cast stone', x, z, [(.3, shoulder), (.34, shoulder + .2), (.2, shoulder + .42), (0, shoulder + .55)], 8)
        rear = self.wall((-GABLE, back), (GABLE, back), (0, v))
        self.panel(rear, 'hall', [(0, 8.7), (2 * mid, 8.7), (2 * mid, shoulder), (mid, apex), (0, shoulder)], 0)
        x, _, z = self.point(0, v + (.2 if north else -.2), 0)
        m.lathe('cast stone', x, z, [(.5, apex - .1), (.5, apex + .15), (.3, apex + .26), (.26, apex + .4), (.42, apex + .6), (.46, apex + .82), (.34, apex + 1.05), (0, apex + 1.18)], 12)
        if not north:
            door = (mid - .75, mid + .75, 2.5)
            self.base(wall, holes=[door])
            self.door(wall, mid, 1.5, 2.5)

    def door(self, wall, t, width, height):
        a, b = t - width / 2, t + width / 2
        self.reveal(wall, [(a, .06), (b, .06), (b, height), (a, height)], .35, 'cast stone')
        wall.rect('chapel door', a, b, .06, height, -.35)
        for side in (-1, 1):
            for y0, y1 in ((.3, 1.05), (1.25, height - .3)):
                wall.ledge('chapel door', t + side * width / 4 - width * .16, t + side * width / 4 + width * .16, y0, y1, -.3, -.35)
        wall.rect('clock', t - .02, t + .02, .06, height, -.34)
        for p, q in ((a - .36, a), (b, b + .36)):
            wall.ledge('cast stone', p, q, 0, height + .36, .15)
        wall.ledge('cast stone', a, b, height, height + .36, .15)

    def porch(self):
        """Full-width entrance block with a terrace behind its parapet."""
        m = self.model
        front, half, top = -28, 6, 4.15
        ring = [(-half, FRONT), (-half, front + .6), (-4.4, front + .6), (-4.4, front + .3), (-2.2, front + .3), (-2.2, front), (2.2, front), (2.2, front + .3), (4.4, front + .3), (4.4, front + .6), (half, front + .6), (half, FRONT)]
        m.flat('terrace', self.shape(ring), 3.3)
        for i, (a, b) in enumerate(zip(ring, ring[1:])):
            wall = self.wall(a, b, (0, FRONT)) if abs(a[1] - b[1]) < .1 or i in (0, len(ring) - 2) else self.wall(a, b, (0, a[1]))
            centre = i == 5
            self.base(wall, 2.85, [(wall.length / 2 - .85, wall.length / 2 + .85, 2.4)] if centre else ())
            wall.ledge('hall', 0, wall.length, 3.27, top - .14, .04, -.35)
            wall.ledge('cast stone', -.05, wall.length + .05, top - .14, top, .1, -.4)
            if centre:
                self.door(wall, wall.length / 2, 1.7, 2.4)
                wall.ledge('cast stone', wall.length / 2 - 1.05, wall.length / 2 + 1.05, 3.4, top - .18, .07)
                for k in range(9):
                    x, _, z = wall.at(wall.length / 2 - .92 + k * .23, 0, .13)
                    m.lathe('cast stone', x, z, [(.05, 3.42), (.09, 3.58), (.05, 3.78), (.08, 3.95)], 6)
        for i in range(2):
            m.prism('cast stone', self.square(0, front - .35 + i * .1, 3 - i * .5, .9 - i * .3), 0, .1 * (i + 1))
        # Domed stair head on the terrace.
        u, v = 4.9, NORTH - 1.4
        x, _, z = self.point(u, v, 0)
        m.lathe('hall', x, z, [(1.05, 3.2), (1.05, 5.3)], 8, self.angle + math.pi / 8)
        m.lathe('cast stone', x, z, [(1.05, 5.3), (1.22, 5.36), (1.22, 5.48), (.95, 5.6), (.6, 5.85), (0, 6)], 8, self.angle + math.pi / 8)

    def tower(self, centre):
        """Plain clock tower with raised parapet faces and the flag pole."""
        m = self.model
        u, v = centre
        half = 1.9
        size, corner, crown = half * 2, 21, 21.95
        ring = [(u - half, v - half), (u + half, v - half), (u + half, v + half), (u - half, v + half)]
        for i, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1])):
            wall = self.wall(a, b, centre)
            outline = [(0, 0), (size, 0), (size, corner), (size - .75, crown), (.75, crown), (0, corner)]
            slots = [Polygon(round_arch(size / 2 + k * .5, 20.35, 20.9, .26, 6)) for k in (-1, 0, 1)]
            holes = list(slots)
            if i in (0, 2):
                tall = Polygon(round_arch(size / 2, 13.4, 16.3, .85))
                holes.append(tall)
                self.panel(wall, 'cast stone', tall.buffer(.14).difference(tall), .05)
                wall.ledge('cast stone', size / 2 - .65, size / 2 + .65, 13.15, 13.4, .14)
                for y in (14.2, 15, 15.8):
                    wall.rect('frame', size / 2 - .42, size / 2 + .42, y - .03, y + .03, -.24)
            self.face(wall, outline, holes)
            for hole in holes:
                self.reveal(wall, list(hole.exterior.coords)[:-1], .3)
                self.panel(wall, 'glazing', hole, -.3)
            wall.ledge('cast stone', -.05, size + .05, 9.7, 9.86, .07)
            top = [(0, corner), (.75, crown), (size - .75, crown), (size, corner)]
            for (t0, y0), (t1, y1) in zip(top, top[1:]):
                m.beam('cast stone', wall.at(t0, y0 + .06, -.12), wall.at(t1, y1 + .06, -.12), .46, .18)
            inner = Wall(m, wall.at(0, 0, -.35)[::2], wall.at(size, 0, -.35)[::2], -wall.out)
            self.panel(inner, 'hall dark', [(.35, 20.2), (size - .35, 20.2), (size - .35, corner + .3), (size - .75, crown), (.75, crown), (.35, corner + .3)], 0)
            # Clock face with gilt numerals and hands.
            c, y = size / 2, 18.2
            disc = Point(c, y).buffer(.95, 10)
            self.panel(wall, 'cast stone', Point(c, y).buffer(1.08, 10), .04)
            self.panel(wall, 'clock', disc, .07)
            self.panel(wall, 'gilt', disc.difference(Point(c, y).buffer(.88, 10)), .085)
            self.panel(wall, 'gilt', Point(c, y).buffer(.56, 10).difference(Point(c, y).buffer(.52, 10)), .085)
            ray = lambda a, r: wall.at(c + r * math.sin(a), y + r * math.cos(a), .09)
            for k in range(12):
                m.beam('gilt', ray(k * math.pi / 6, .62), ray(k * math.pi / 6, .84), .07 if k % 3 else .11, .02)
            m.beam('gilt', ray(math.radians(310), -.12), ray(math.radians(310), .48), .09, .02)
            m.beam('gilt', ray(math.radians(60), -.16), ray(math.radians(60), .78), .06, .02)
        m.flat('lead', self.shape(ring), 20.25)
        x, _, z = self.point(u, v, 0)
        m.lathe('pole', x, z, [(.09, 20.2), (.075, 24), (.05, 28.3), (.13, 28.34), (.15, 28.46), (.1, 28.58), (0, 28.62)], 8)
        m.flag = [round(x, 2), 28.1, round(z, 2)]

    def link(self, corners):
        """Low corridor between the hall and the east range."""
        m = self.model
        height = 3.3
        shape = Polygon(corners)
        m.flat('lead', shape, height - .2)
        middle = np.mean(corners, axis=0)
        for i, (a, b) in enumerate(zip(corners, corners[1:] + corners[:1])):
            a, b = np.array(a), np.array(b)
            out = np.array([b[1] - a[1], a[0] - b[0]])
            wall = Wall(m, a, b, out if np.dot(out, (a + b) / 2 - middle) > 0 else -out)
            self.panel(wall, 'hall', box(0, 0, wall.length, height), 0)
            wall.ledge('cast stone', 0, wall.length, 0, .45, .1)
            wall.ledge('cast stone', -.05, wall.length + .05, height - .14, height, .1, -.35)
            if i in (0, 2):
                for t, w in ((wall.length * .5, 1.3), (wall.length * .22, .8)):
                    wall.ledge('frame', t - w / 2 - .07, t + w / 2 + .07, 1.15, 2.65, .05)
                    wall.rect('glazing', t - w / 2, t + w / 2, 1.22, 2.58, .06)
                    wall.rect('frame', t - .03, t + .03, 1.2, 2.6, .07)
                    wall.rect('frame', t - w / 2, t + w / 2, 2.05, 2.11, .07)
                wall.rect('chapel door', wall.length * .74, wall.length * .74 + .95, .1, 2.35, .05)

    def build(self, tower, corridor):
        for sign in (-1, 1):
            self.side(sign)
        self.roof_floor()
        self.gable(FRONT, FRONT + 3, True)
        self.gable(BACK, BACK - 3, False)
        self.porch()
        self.tower(tower)
        self.link(corridor)
