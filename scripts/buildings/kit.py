"""Geometry kit for the school models. Units are metres, x east, y up, z south."""
import gzip
import json
import math
import random
import struct
from pathlib import Path

import numpy as np
from shapely import constrained_delaunay_triangles
from shapely.geometry import LineString, Point, Polygon

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'sources/buildings'
OUTPUT = ROOT / 'src/assets/models'
PRECISION = .01


def polygons(geometry):
    return [g for g in getattr(geometry, 'geoms', [geometry]) if g.geom_type == 'Polygon' and g.area > .01]


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


class Model:
    def __init__(self, name, palette, seed=7, relief=False):
        self.name = name
        self.relief = relief
        self.palette = palette
        self.groups = {key: [] for key in palette}
        self.trees = []
        self.flag = None
        self.random = random.Random(seed)

    def tri(self, m, a, b, c):
        self.groups[m].extend([*a, *b, *c])

    def quad(self, m, a, b, c, d):
        self.groups[m].extend([*a, *b, *c, *a, *c, *d])

    def fill(self, m, poly, lift):
        """Triangulate a 2D polygon and map it to 3D with lift(x, y)."""
        for part in polygons(poly.buffer(0)):
            for t in constrained_delaunay_triangles(part).geoms:
                self.tri(m, *[lift(*p) for p in list(t.exterior.coords)[:3]])

    def flat(self, m, poly, y):
        self.fill(m, poly, lambda x, z: (x, y, z))

    def prism(self, m, poly, y0, y1, top=None):
        self.flat(top or m, poly, y1)
        for part in polygons(poly):
            for ring in [part.exterior, *part.interiors]:
                for a, b in zip(ring.coords, ring.coords[1:]):
                    self.quad(m, (a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1]))

    def beam(self, m, a, b, width=.1, height=None):
        """Rectangular bar between two 3D points."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        along = unit(b - a)
        side = np.cross(along, [0, 1, 0])
        side = unit(side) if np.linalg.norm(side) > .01 else np.array([1., 0, 0])
        up = np.cross(side, along) * (height or width) / 2
        side = side * width / 2
        ring = [side + up, -side + up, -side - up, side - up]
        for p, q in zip(ring, ring[1:] + ring[:1]):
            self.quad(m, a + p, b + p, b + q, a + q)
        for end in (a, b):
            self.quad(m, *[end + p for p in ring])

    def lathe(self, m, x, z, profile, sides=8, turn=0):
        """Rotate (radius, height) pairs around a vertical axis."""
        at = lambda r, y, i: (x + r * math.cos(turn + i * 2 * math.pi / sides), y,
                              z + r * math.sin(turn + i * 2 * math.pi / sides))
        for (r0, y0), (r1, y1) in zip(profile, profile[1:]):
            for i in range(sides):
                self.quad(m, at(r0, y0, i), at(r0, y0, i + 1), at(r1, y1, i + 1), at(r1, y1, i))

    def tree(self, x, z, radius, height=None, base=0):
        tree = [round(x, 2), round(z, 2), round(radius, 2), round(height or radius * self.random.uniform(2, 2.6), 2)]
        self.trees.append([*tree, round(float(base), 2)] if base else tree)

    def save(self, provenance):
        order = [key for key in self.palette if self.groups[key]]
        blob = b''.join(np.round(np.array(self.groups[key]) / PRECISION).astype('<i2').tobytes() for key in order)
        header = json.dumps({
            'id': self.name, 'precision': PRECISION, 'provenance': provenance, 'trees': self.trees,
            **({'relief': True} if self.relief else {}),
            **({'flag': self.flag} if self.flag else {}),
            'groups': [{'name': key, 'color': self.palette[key], 'count': len(self.groups[key])} for key in order],
        }, ensure_ascii=False).encode()
        header += b' ' * (-(len(header) + 4) % 4)
        data = gzip.compress(struct.pack('<I', len(header)) + header + blob, 9, mtime=0)
        (OUTPUT / (self.name + '.bin')).write_bytes(data)
        print(self.name, sum(map(len, self.groups.values())) // 9, 'triangles', len(data) // 1024, 'kB',
              len(self.trees), 'trees', flush=True)


class Wall:
    """A vertical wall from a to b (x, z) with its outside along `out`."""

    def __init__(self, model, a, b, out, blockers=()):
        self.model = model
        self.a, self.b = np.asarray(a, float), np.asarray(b, float)
        self.length = float(np.linalg.norm(self.b - self.a))
        self.along = unit(self.b - self.a)
        self.out = unit(out)
        self.blockers = blockers

    def at(self, t, y, forward=0):
        p = self.a + self.along * t + self.out * forward
        return (float(p[0]), float(y), float(p[1]))

    def free(self, t0, t1, y1, reach=.3):
        p, q = self.at(t0, 0, reach), self.at(t1, 0, reach)
        line = LineString([(p[0], p[2]), (q[0], q[2])])
        return not any(top > y1 - 1.2 and shape.intersects(line) for shape, top in self.blockers)

    def rect(self, m, t0, t1, y0, y1, forward=0):
        self.model.quad(m, self.at(t0, y0, forward), self.at(t1, y0, forward),
                        self.at(t1, y1, forward), self.at(t0, y1, forward))

    def ledge(self, m, t0, t1, y0, y1, forward, back=0):
        """A box standing proud of the wall."""
        self.rect(m, t0, t1, y0, y1, forward)
        for y in (y0, y1):
            self.model.quad(m, self.at(t0, y, back), self.at(t1, y, back), self.at(t1, y, forward), self.at(t0, y, forward))
        for t in (t0, t1):
            self.model.quad(m, self.at(t, y0, back), self.at(t, y1, back), self.at(t, y1, forward), self.at(t, y0, forward))

    def build(self, m, outline, openings=(), depth=.3):
        """Fill the outline (t, y) and cut every opening that fits; returns the ones built."""
        face = Polygon(outline).buffer(0)
        safe = face.buffer(-.05, join_style='mitre')
        built = []
        for o in openings:
            t0, t1, y0, y1 = o['box']
            shape = [(t0, y0), (t1, y0)]
            if o.get('arch'):
                middle, spring = (t0 + t1) / 2, y1 - o['arch']
                steps = [i / 5 for i in range(6)]
                bend = [(1 - math.cos(s * math.pi / 2), math.sin(s * math.pi / 2)) if o.get('round') else (s ** 1.8, s) for s in steps]
                shape += [(t1 - (t1 - middle) * k, spring + o['arch'] * s) for k, s in bend]
                shape += [(t0 + (middle - t0) * k, spring + o['arch'] * s) for k, s in reversed(bend[:-1])]
            else:
                shape += [(t1, y1), (t0, y1)]
            hole = Polygon(shape)
            if not safe.contains(hole) or not self.free(t0, t1, y1):
                continue
            face = face.difference(hole)
            d = o.get('depth', depth)
            for p, q in zip(shape, shape[1:] + shape[:1]):
                self.model.quad(o.get('reveal', m), self.at(*p), self.at(*q), self.at(*q, -d), self.at(*p, -d))
            if o.get('open'):
                pass
            elif o.get('arch') or o.get('fill'):
                self.model.fill(o.get('fill', 'glazing'), hole, lambda t, y: self.at(t, y, -d))
            else:
                self.rect('glass', t0, t1, y0, y1, -d)
            self.bars(o, t0, t1, y0, y1, -d + .06)
            built.append(o)
        self.model.fill(m, face, self.at)
        return built

    def bars(self, o, t0, t1, y0, y1, forward):
        frame = o.get('frame')
        if not frame:
            return
        w = o.get('width', .1)
        top = y1 - o.get('arch', 0) * .5
        self.rect(frame, t0, t0 + w, y0, top, forward)
        self.rect(frame, t1 - w, t1, y0, top, forward)
        self.rect(frame, t0, t1, y0, y0 + w, forward)
        if not o.get('arch'):
            self.rect(frame, t0, t1, y1 - w, y1, forward)
        for s in o.get('mullions', ()):
            t = t0 + (t1 - t0) * s
            self.rect(frame, t - w / 2, t + w / 2, y0, y1 - .02, forward + .01)
        for s in o.get('transoms', ()):
            y = y0 + (y1 - y0) * s
            self.rect(frame, t0, t1, y - w / 2, y + w / 2, forward + .02)
        drop = o.get('blind', 0)
        if drop:
            self.rect('blind', t0 + .03, t1 - .03, y1 - (y1 - y0) * drop, y1, forward + .08)


class Frame:
    """A building placed by an origin and a turn; plan points are (u, v), u east and v south before turning."""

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

    def square(self, u, v, size, depth=None):
        s, d = size / 2, (depth or size) / 2
        return self.shape([(u - s, v - d), (u + s, v - d), (u + s, v + d), (u - s, v + d)])


def frame_of(center, angle):
    """Return a function that maps local (u, v) to world (x, z) for a rotated rectangle."""
    c, s = math.cos(angle), math.sin(angle)
    return lambda u, v: (center[0] + u * c - v * s, center[1] + u * s + v * c)


def rectangle(center, angle, width, depth):
    at = frame_of(center, angle)
    return Polygon([at(-width / 2, -depth / 2), at(width / 2, -depth / 2), at(width / 2, depth / 2), at(-width / 2, depth / 2)])


def path(points, width):
    return LineString(points).buffer(width / 2, cap_style='flat', join_style='round')


def disc(radius):
    return Point(0, 0).buffer(radius, 48)
