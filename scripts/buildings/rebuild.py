"""Build solid school models from retained survey sources; all units are metres.
See sources/buildings/README.md for provenance and fidelity limits.
"""
from pathlib import Path
import json
import math
import xml.etree.ElementTree as ET
import numpy as np
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union
from shapely import constrained_delaunay_triangles

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'sources/buildings'
OUTPUT = ROOT / 'public/models'


def polygons(geometry):
    return [g for g in getattr(geometry, 'geoms', [geometry]) if g.geom_type == 'Polygon' and g.area > .01]


def newell(ring):
    p = np.asarray(ring, float)
    p = p - p[0]
    normal = np.cross(p, np.roll(p, -1, axis=0)).sum(axis=0)
    length = np.linalg.norm(normal)
    return normal / length if length > 1e-9 else normal


class Model:
    def __init__(self, name):
        self.name = name
        self.solid, self.glass = [], []

    def quad(self, a, b, c, d, target=None):
        (self.solid if target is None else target).extend([*a, *b, *c, *a, *c, *d])

    def surface(self, rings, target=None):
        target = self.solid if target is None else target
        p = np.asarray(rings[0], float)
        normal = newell(rings[0])
        drop = int(np.argmax(np.abs(normal)))
        if abs(normal[drop]) < 1e-8:
            return
        axes = [a for a in range(3) if a != drop]
        poly = Polygon([[v[a] for a in axes] for v in rings[0]],
                       [[[v[a] for a in axes] for v in ring] for ring in rings[1:]]).buffer(0)
        for part in polygons(poly):
            for tri in constrained_delaunay_triangles(part).geoms:
                for xy in list(tri.exterior.coords)[:3]:
                    v = np.zeros(3)
                    v[axes] = xy
                    v[drop] = p[0, drop] - sum(normal[a] * (v[a] - p[0, a]) for a in axes) / normal[drop]
                    target.extend(v.tolist())

    def flat(self, poly, height):
        for part in polygons(poly):
            self.surface([[[x, height, z] for x, z in list(r.coords)[:-1]]
                          for r in [part.exterior, *part.interiors]])

    def prism(self, poly, bottom, top):
        self.flat(poly, top)
        for part in polygons(poly):
            for r in [part.exterior, *part.interiors]:
                for a, b in zip(r.coords, r.coords[1:]):
                    self.quad([a[0], bottom, a[1]], [b[0], bottom, b[1]], [b[0], top, b[1]], [a[0], top, a[1]])

    def wall(self, ring, normal, layout, depth=.35, mullions=1, blocked=None):
        """Vertical wall with recessed openings. layout(length, low, high) yields t0, t1, y0, y1."""
        low, high = min(p[1] for p in ring), max(p[1] for p in ring)
        base = [p for p in ring if p[1] - low < .05]
        if len(base) < 2:
            return self.surface([ring])
        a, b = max(((a, b) for a in base for b in base), key=lambda q: math.dist(q[0], q[1]))
        length = math.hypot(b[0] - a[0], b[2] - a[2])
        if length < .05:
            return
        ux, uz = (b[0] - a[0]) / length, (b[2] - a[2]) / length
        nx, nz = normal[0], normal[2]

        def pt(t, y, inset=0):
            return [a[0] + ux * t - nx * inset, y, a[2] + uz * t - nz * inset]

        face = Polygon([((p[0] - a[0]) * ux + (p[2] - a[2]) * uz, p[1]) for p in ring]).buffer(0)
        safe = face.buffer(-.04, join_style='mitre')
        for t0, t1, y0, y1 in layout(length, low, high):
            hole = box(t0, y0, t1, y1)
            if t1 - t0 < .3 or y1 - y0 < .3 or not safe.contains(hole):
                continue
            p, q = pt(t0, 0, -.1), pt(t1, 0, -.1)
            if blocked is not None and blocked.intersects(LineString([(p[0], p[2]), (q[0], q[2])]).buffer(.25)):
                continue
            face = face.difference(hole)
            corners = [(t0, y0), (t1, y0), (t1, y1), (t0, y1)]
            for c, d in zip(corners, corners[1:] + corners[:1]):
                self.quad(pt(*c), pt(*d), pt(*d, depth), pt(*c, depth))
            self.quad(*[pt(*c, depth) for c in corners], target=self.glass)
            for i in range(1, mullions + 1):
                t = t0 + (t1 - t0) * i / (mullions + 1)
                self.quad(*[pt(*c, depth - .12) for c in
                            [(t - .06, y0), (t + .06, y0), (t + .06, y1), (t - .06, y1)]])
        for part in polygons(face):
            self.surface([[pt(*c) for c in list(r.coords)[:-1]] for r in [part.exterior, *part.interiors]])

    def column(self, x, z, bottom, top, radius=.3, sides=16, cap=0):
        ring = [[x + radius * math.cos(i * 2 * math.pi / sides), z + radius * math.sin(i * 2 * math.pi / sides)]
                for i in range(sides)]
        self.prism(Polygon(ring), bottom, top)
        for a, b in zip(ring, ring[1:] + ring[:1]):
            if cap:
                grow = lambda p: [x + (p[0] - x) * 1.2, top, z + (p[1] - z) * 1.2]
                self.solid.extend([*grow(a), *grow(b), x, top + cap, z])

    def save(self, provenance):
        coords = np.array(self.solid).reshape(-1, 3)
        center = (coords.min(axis=0) + coords.max(axis=0)) / 2
        center[1] = coords[:, 1].min()
        result = {'id': self.name, 'units': 'metres', 'provenance': provenance}
        for key in ['solid', 'glass']:
            result[key] = np.round(np.array(getattr(self, key)).reshape(-1, 3) - center, 2).reshape(-1).tolist()
        (OUTPUT / (self.name + '.json')).write_text(json.dumps(result, separators=(',', ':')) + '\n')
        print(self.name, 'triangles', (len(self.solid) + len(self.glass)) // 9,
              'size', np.round(np.ptp(coords, axis=0), 1), flush=True)


def survey(name):
    """Yield (kind, rings) from CityGML in x east, y up, z south."""
    root = ET.parse(SOURCE / (name + '-selected.gml')).getroot()
    result = []
    for kind in ['GroundSurface', 'RoofSurface', 'WallSurface']:
        for surface in root.findall('.//{*}' + kind):
            for polygon in surface.findall('.//{*}Polygon'):
                rings = []
                for pos in polygon.findall('.//{*}posList'):
                    v = list(map(float, pos.text.split()))
                    ring = [[v[i], v[i + 2], -v[i + 1]] for i in range(0, len(v), 3)]
                    rings.append(ring[:-1] if ring[0] == ring[-1] else ring)
                if rings:
                    result.append((kind, rings))
    ground = min(p[1] for kind, rings in result if kind == 'GroundSurface' for p in rings[0])
    return root.attrib['{http://www.opengis.net/gml}id'], ground, result


def plan(rings):
    return Polygon([(p[0], p[2]) for p in rings[0]], [[(p[0], p[2]) for p in r] for r in rings[1:]]).buffer(0)


def parapet_roof(model, rings, rim=.45, drop=.55):
    """Flat roof set below a parapet that keeps the surveyed roof height."""
    outer = plan(rings)
    inner = outer.buffer(-rim, join_style='mitre')
    normal, origin = newell(rings[0]), rings[0][0]

    def height(x, z):
        return origin[1] - (normal[0] * (x - origin[0]) + normal[2] * (z - origin[2])) / normal[1]

    def lift(poly, offset):
        for part in polygons(poly):
            model.surface([[[x, height(x, z) - offset, z] for x, z in list(r.coords)[:-1]]
                           for r in [part.exterior, *part.interiors]])

    lift(outer.difference(inner), 0)
    lift(inner, drop)
    for part in polygons(inner):
        for a, b in zip(part.exterior.coords, part.exterior.coords[1:]):
            ha, hb = height(*a), height(*b)
            model.quad([a[0], ha - drop, a[1]], [b[0], hb - drop, b[1]], [b[0], hb, b[1]], [a[0], ha, a[1]])


GERMAN = {'geometry': 'LGL Baden-Württemberg LoD2 2026; CityGML building ',
          'facade': 'Openings and roof details interpreted from photographs; positions are not surveyed.',
          'license': 'Datenlizenz Deutschland Namensnennung 2.0',
          'accuracy': 'Survey-derived generalized building shell, not a complete 1:1 architectural model.'}


def jkg():
    gml_id, ground, surfaces = survey('jkg')
    model = Model('jkg')

    def windows(length, low, high):
        step = 3.1
        count = int((length - 1.2) / step)
        start = (length - count * step) / 2
        y = ground + .9
        while y + 1.9 < high - .7:
            for i in range(count):
                if count < 4 or i % 4 != 3:
                    yield start + i * step + .12, start + (i + 1) * step - .12, y, y + 1.9
            y += 3.48

    for kind, rings in surfaces:
        if kind == 'RoofSurface':
            parapet_roof(model, rings)
        elif kind == 'WallSurface':
            model.wall(rings[0], newell(rings[0]), windows)
    model.save({**GERMAN, 'geometry': GERMAN['geometry'] + gml_id})


def ksoe():
    gml_id, ground, surfaces = survey('ksoe')
    model = Model('ksoe')
    centre = np.array([535795.5, -5450495.0])
    lifted = box(535700, -5450600, 535829, -5450510)

    def bands(length, low, high):
        bays = max(1, round(length / 1.65))
        for y0, y1 in [(.35, 3.3), (4.75, 7.25), (8.6, 11.25)]:
            for i in range(bays):
                yield length * i / bays + .07, length * (i + 1) / bays - .07, ground + y0, ground + y1

    for kind, rings in surfaces:
        if kind == 'GroundSurface':
            # The north wing stands on columns, so it needs an underside.
            under = plan(rings).intersection(lifted)
            model.flat(under, ground + 3.8)
            for edge in [LineString([(535700, -5450510), (535829, -5450510)]),
                         LineString([(535829, -5450510), (535829, -5450600)])]:
                cut = edge.intersection(plan(rings))
                for part in getattr(cut, 'geoms', [cut]):
                    if part.length > .1:
                        a, b = part.coords[0], part.coords[-1]
                        model.quad([a[0], ground, a[1]], [b[0], ground, b[1]],
                                   [b[0], ground + 3.8, b[1]], [a[0], ground + 3.8, a[1]])
        elif kind == 'RoofSurface':
            parapet_roof(model, rings, .35, .4)
        else:
            ring = rings[0]
            mid = np.mean(ring, axis=0)
            if mid[2] < -5450510 and mid[0] < 535829:
                ring = [[x, max(y, ground + 3.8), z] for x, y, z in ring]
            model.wall(ring, newell(ring), bands, depth=.3, mullions=0)
            radial = mid[[0, 2]] - centre
            radius = np.linalg.norm(radial)
            if 37 < radius < 43:
                # Outer sunshade blades at the roof edge and above the first floor.
                low = min(p[1] for p in ring)
                base = [p for p in ring if p[1] - low < .05]
                a, b = max(((a, b) for a in base for b in base), key=lambda q: math.dist(q[0], q[1]))
                out = [np.array([p[0], p[2]]) - centre for p in (a, b)]
                blade = lambda r0, r1: Polygon([centre + out[0] * r0, centre + out[1] * r0,
                                                centre + out[1] * r1, centre + out[0] * r1]).buffer(0)
                model.prism(blade(1, 1.045), ground + 11.6, ground + 11.75)
                model.prism(blade(1, 1.022), ground + 7.9, ground + 8.02)
    for angle in np.linspace(35, 118, 8):
        theta = math.radians(angle)
        model.column(535795.5 + 35 * math.cos(theta), -(5450495 + 35 * math.sin(theta)), ground, ground + 3.8, .4)
    # Inclined roof slab over the triangular central hall.
    slab = [[535780, 12.4, -5450482], [535807, 12.4, -5450464], [535825, 16.3, -5450490]]
    top = [[x, ground + y, z] for x, y, z in slab]
    bottom = [[x, y - .5, z] for x, y, z in top]
    model.surface([top])
    model.surface([bottom])
    for i in range(3):
        j = (i + 1) % 3
        model.quad(bottom[i], bottom[j], top[j], top[i])
        wall = [[p[0] + (535804 - p[0]) * .12, p[1], p[2] + (-5450479 - p[2]) * .12] for p in (bottom[i], bottom[j])]
        model.quad([wall[0][0], ground + 11.4, wall[0][2]], [wall[1][0], ground + 11.4, wall[1][2]],
                   wall[1], wall[0], target=model.glass)
    model.save({**GERMAN, 'geometry': GERMAN['geometry'] + gml_id})


# Rossall's ranges as gabled volumes: ridge start, ridge end, width, eave, ridge height.
# Local metres are OSGB easting - 331000 and northing - 444000. Positions and
# heights are read from the 1 m LiDAR surface model, not from drawings.
RANGES = [
    ((382, 958.5), (375, 868), 11.5, 16.3, 20.8),
    ((346.5, 870), (396, 865.8), 13, 18, 23.2),
    ((399.8, 874), (398.7, 858.3), 9.5, 14.5, 18.6),
    ((380, 947.6), (447, 944), 12, 14.8, 19.3),
    ((446, 943.8), (475, 941.8), 10.5, 14.3, 18.6),
    ((473, 939), (499, 937.6), 9.5, 14.2, 18.1),
    ((495.6, 943), (481.6, 835), 11.5, 14.5, 18.5),
    ((481, 839.6), (511, 837.2), 9.5, 14.3, 18.4),
    ((509.8, 834.5), (512.6, 866.5), 9.5, 14.3, 18),
    ((465, 866), (461, 821), 15.5, 12, 18.3),
    ((431.5, 899.6), (455.6, 897.8), 8.6, 10.6, 16),
    ((352.4, 910), (351.2, 890.5), 8.5, 10.6, 13.8),
    ((519.5, 898), (517, 868), 9, 9.6, 13.2),
]
CROSS_GABLES = [
    ((363.8, 868), (363.2, 860.8), 7, 18, 22.6),
    ((408.7, 952.6), (407.8, 939), 5, 14.8, 19),
    ((446.8, 951.6), (445.9, 936.3), 5.5, 14.8, 19.2),
    ((474.5, 946.2), (473.6, 933.6), 6.5, 14.4, 18.8),
    ((395.5, 947), (394.8, 939.7), 5, 14.8, 18.4),
    ((427, 945), (426.4, 937.9), 5, 14.8, 18.4),
    ((378.5, 913), (369.5, 913.6), 5.5, 16, 19.6),
    ((378, 905.5), (369, 906.1), 5.5, 16, 19.6),
    ((376, 880.5), (367.5, 881.1), 6, 16, 19.8),
    ((379, 925), (386, 924.5), 5, 16, 19.6),
    ((377, 893), (383.8, 892.5), 5, 16, 19.6),
    ((490.5, 905.5), (498, 904.9), 6, 14.4, 18),
    ((487, 882), (494.5, 881.4), 6, 14.4, 18),
    ((486, 872), (478.7, 872.6), 6, 14.4, 18),
    ((489, 895), (482, 895.6), 6, 14.4, 18),
    ((484, 856), (491.3, 855.4), 6, 14.4, 18),
]
FLAT_BLOCKS = [
    ((347.5, 922), 11.5, 24, 10.6, 4), ((472.5, 848), 6, 32, 9.6, 0), ((495.5, 871), 4.5, 15, 11, 0),
    ((425.3, 902.4), 8, 12, 9.6, 0), ((507.5, 893), 11, 18, 10.8, 0),
]
CHIMNEYS = [
    (380.8, 941), (379.2, 919), (377.8, 899), (376.2, 878), (353, 869.4), (376, 867.5), (389, 866.4),
    (402, 946.4), (418, 945.6), (436, 944.6), (460, 942.9), (487, 938.2), (494.4, 933), (489.4, 899),
    (487, 877), (484.9, 860), (483, 846), (497, 838.3), (511.2, 850),
]


def rossall():
    model = Model('rossall')
    ground = 5.5
    footprint = {}
    parts = [*RANGES, *CROSS_GABLES]
    frames = []
    for start, end, width, eave, ridge in parts:
        a, b = np.array([start[0], -start[1]]), np.array([end[0], -end[1]])
        along = (b - a) / np.linalg.norm(b - a)
        side = np.array([-along[1], along[0]])
        frames.append((a, b, along, side * width / 2, eave, ridge))
        footprint[len(footprint)] = Polygon([a + side * width / 2, b + side * width / 2,
                                             b - side * width / 2, a - side * width / 2])

    def windows(length, low, high, eave):
        storeys = max(1, round((eave - ground) / 3.1))
        storey = (eave - ground) / storeys
        count = max(1, int((length - .8) / 2.7))
        for i in range(count):
            t = length * (i + .5) / count
            for level in range(storeys):
                y = ground + storey * level + .9
                yield t - .65, t + .65, y, y + storey - 1.45
        yield length / 2 - .5, length / 2 + .5, eave + .3, eave + 1.7

    at = lambda p, y: [float(p[0]), y, float(p[1])]
    for index, (a, b, along, half, eave, ridge) in enumerate(frames):
        others = unary_union([f for i, f in footprint.items() if i != index])
        layout = lambda length, low, high, eave=eave: windows(length, low, high, eave)
        for sign in (1, -1):
            h = half * sign
            unit = h / np.linalg.norm(h)
            long_wall = [at(a + h, ground), at(b + h, ground), at(b + h, eave), at(a + h, eave)]
            model.wall(long_wall, [unit[0], 0, unit[1]], layout, blocked=others)
            # Roof planes run slightly past the walls to form eaves and verges.
            over = 1 + .35 / np.linalg.norm(h)
            low = ridge - (ridge - eave) * over
            p, q = a - along * .2, b + along * .2
            for lift in (0, .22):
                model.quad(at(p + h * over, low + lift), at(q + h * over, low + lift),
                           at(q, ridge + lift), at(p, ridge + lift))
            model.quad(at(p + h * over, low), at(q + h * over, low),
                       at(q + h * over, low + .22), at(p + h * over, low + .22))
            for end in (p, q):
                model.quad(at(end + h * over, low), at(end, ridge), at(end, ridge + .22), at(end + h * over, low + .22))
        for end, direction in [(a, -along), (b, along)]:
            gable = [at(end + half, ground), at(end - half, ground), at(end - half, eave),
                     at(end, ridge), at(end + half, eave)]
            model.wall(gable, [direction[0], 0, direction[1]], layout, blocked=others)

    solid = unary_union(list(footprint.values()))
    lean = math.radians(5)
    axis = np.array([math.cos(lean), math.sin(lean)])
    normal = np.array([-axis[1], axis[0]])

    def block(x, north, width, depth):
        c = np.array([x, -north])
        return Polygon([c + axis * sx * width / 2 + normal * sy * depth / 2
                        for sx, sy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]])

    for (x, north), width, depth, height, shift in FLAT_BLOCKS:
        shape = block(x + shift, north, width, depth)
        rim = shape.buffer(-.4, join_style='mitre')
        model.flat(rim, height - .4)
        model.prism(shape.difference(rim), height - .4, height)
        ring = list(shape.exterior.coords)
        middle = np.array(shape.centroid.coords[0])
        for p, q in zip(ring, ring[1:]):
            edge = np.array(q) - p
            out = np.array([edge[1], -edge[0]]) / np.linalg.norm(edge)
            if np.dot(out, (np.array(p) + q) / 2 - middle) < 0:
                out = -out
            model.wall([at(p, ground), at(q, ground), at(q, height - .4), at(p, height - .4)], [out[0], 0, out[1]],
                       lambda length, low, high, h=height: windows(length, low, high, h), blocked=solid)
    for x, north in CHIMNEYS:
        nearest = min(range(len(RANGES)), key=lambda i: LineString([frames[i][0], frames[i][1]]).distance(
            LineString([(x, -north), (x, -north + .01)])))
        top = RANGES[nearest][4]
        model.prism(block(x, north, 1.7, 1), top - 1.5, top + 2.1)
        model.prism(block(x, north, 2, 1.3), top + 1.6, top + 1.85)
    # Gatehouse: four turrets at LiDAR maxima around a raised entrance bay.
    gate = block(493.4, 918.5, 12.5, 7)
    model.prism(gate, ground, 19.6)
    model.prism(gate.difference(gate.buffer(-.4, join_style='mitre')), 19.6, 20.3)
    for x, north, apex in [(486.5, 915.5, 21.95), (487.5, 922.5, 21.96), (499.5, 914.5, 21.92), (500.5, 921.5, 23.16)]:
        model.column(x, -north, ground, apex - .6, 1.4, 8, 2.6)
        model.column(x, -north, 15, 15.4, 1.65, 8)
    model.save({'geometry': 'Gabled volumes fitted to Environment Agency 1m LiDAR (NERC EIDC) and OpenStreetMap footprints.',
                'facade': 'Openings, gables and chimneys interpreted from photographs; positions are not surveyed.',
                'license': 'OSM ODbL 1.0; elevation data Open Government Licence 3.0',
                'accuracy': 'Simplified massing of the main square. Not a complete 1:1 architectural model.'})


if __name__ == '__main__':
    OUTPUT.mkdir(parents=True, exist_ok=True)
    jkg()
    ksoe()
    rossall()
