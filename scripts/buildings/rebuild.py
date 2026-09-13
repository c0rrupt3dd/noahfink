"""Rebuild school meshes from retained survey sources; all output units are metres.
Run with numpy, shapely >=2.1, scipy, rasterio and pyproj installed.
See sources/buildings/README.md for provenance and fidelity limits.
"""
from pathlib import Path
import json
import math
import xml.etree.ElementTree as ET
import numpy as np
import rasterio
from rasterio.features import shapes
from scipy.ndimage import median_filter
from shapely.geometry import Polygon, shape, Point
from shapely import constrained_delaunay_triangles, contains_xy
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / 'sources/buildings'
OUTPUT = ROOT / 'public/models'

class Model:
    def __init__(self, name):
        self.name = name
        self.faces, self.outlines, self.details = [], [], []
        self.edge_keys = set()

    def line(self, a, b, detail=False):
        if np.linalg.norm(np.array(a) - b) < .025:
            return
        if not detail:
            key = tuple(sorted(tuple(round(float(v), 2) for v in p) for p in [a, b]))
            if key in self.edge_keys:
                return
            self.edge_keys.add(key)
        (self.details if detail else self.outlines).extend([*a, *b])

    def surface(self, rings, outline=True):
        # Project onto the dominant plane for concave polygons and holes.
        p = np.asarray(rings[0])
        normal = np.zeros(3)
        for a, b in zip(p, np.roll(p, -1, axis=0)):
            normal += np.cross(a, b)
        drop = int(np.argmax(np.abs(normal)))
        axes = [a for a in range(3) if a != drop]
        if abs(normal[drop]) < 1e-8:
            return
        poly = Polygon([[v[a] for a in axes] for v in rings[0]],
                       [[[v[a] for a in axes] for v in ring] for ring in rings[1:]])
        if not poly.is_valid:
            poly = poly.buffer(0)
        def lift(xy):
            v = np.zeros(3)
            v[axes] = xy
            v[drop] = p[0, drop] - sum(normal[a] * (v[a] - p[0, a]) for a in axes) / normal[drop]
            return v.tolist()
        for tri in constrained_delaunay_triangles(poly).geoms:
            for xy in list(tri.exterior.coords)[:3]:
                self.faces.extend(lift(xy))
        if outline:
            for ring in rings:
                for a, b in zip(ring, ring[1:] + ring[:1]):
                    self.line(a, b)

    def wall_details(self, ring, style, ground=0):
        # Photo-informed facade treatment. These lines are deliberately separate
        # from the measured shell and are not a surveyed window inventory.
        ys = [p[1] for p in ring]
        lo, hi = min(ys), max(ys)
        base_points = [p for p in ring if abs(p[1] - lo) < .05]
        if len(base_points) < 2:
            return
        a, b = max(((a,b) for a in base_points for b in base_points),
                   key=lambda pair: np.linalg.norm(np.array(pair[0]) - pair[1]))
        length = math.hypot(b[0]-a[0], b[2]-a[2])
        if length < 2 or hi-lo < 2:
            return
        ux, uz = (b[0]-a[0])/length, (b[2]-a[2])/length
        def pt(t,y): return [a[0]+ux*t, y, a[2]+uz*t]
        floor = 3.48 if style == 'jkg' else 3.75 if style == 'ksoe' else 3.4
        if style == 'ksoe':
            # Curtain wall mullions and transoms, not gothic punched windows.
            bays = max(1, round(length/1.65))
            for i in range(1,bays): self.line(pt(length*i/bays,lo+.3),pt(length*i/bays,hi-.2),True)
            for y in np.arange(ground+.55, hi-.2, floor/2):
                if y>lo+.1: self.line(pt(0,y),pt(length,y),True)
            return
        step = 3.25 if style == 'jkg' else 3.2
        count = max(1, int((length-.8)/step))
        width = min(2.65 if style == 'jkg' else 1.25, (length-.8)/count*.8)
        for y in np.arange(ground+.9,hi-1.5,floor):
            if y < lo+.4: continue
            top = min(y+(2.0 if style=='jkg' else 1.9),hi-.55)
            for i in range(count):
                c=length*(i+.5)/count;left=c-width/2;right=c+width/2
                pts=[pt(left,y),pt(right,y),pt(right,top),pt(left,top)]
                for v,w in zip(pts,pts[1:]+pts[:1]):self.line(v,w,True)
                self.line(pt(c,y),pt(c,top),True)
                if style=='jkg': self.line(pt(left,top-.45),pt(right,top-.45),True)
                else:
                    self.line(pt(left,top),pt(c,top+.4),True)
                    self.line(pt(c,top+.4),pt(right,top),True)
        if style=='jkg':
            for y in np.arange(ground+floor,hi-.3,floor):
                if y>lo: self.line(pt(0,y),pt(length,y),True)

    def column(self, x, z, bottom, top, radius=.3, sides=8, cap=0):
        ring=[[x+radius*math.cos(i*2*math.pi/sides),bottom,z+radius*math.sin(i*2*math.pi/sides)] for i in range(sides)]
        for a,b in zip(ring,ring[1:]+ring[:1]):
            self.surface([[a,b,[b[0],top,b[2]],[a[0],top,a[2]]]])
        top_ring=[[a[0],top,a[2]] for a in ring]
        if cap:
            for a,b in zip(top_ring,top_ring[1:]+top_ring[:1]):self.surface([[a,b,[x,top+cap,z]]])
        else:self.surface([top_ring])

    def ksoe_shades(self, ring, ground):
        low=min(p[1] for p in ring);high=max(p[1] for p in ring)
        bottom=[p for p in ring if abs(p[1]-low)<.05]
        if len(bottom)<2:return
        a,b=bottom[:2];av=np.array([a[0],a[2]]);bv=np.array([b[0],b[2]])
        mid=(av+bv)/2;centre=np.array([535795.5,-5450495.0]);radial=mid-centre
        radius=np.linalg.norm(radial)
        if not (37<radius<43):return
        length=np.linalg.norm(bv-av)
        if length<1:return
        normal=radial/radius
        def pt(q,y,offset=0):return [q[0]+normal[0]*offset,y,q[1]+normal[1]*offset]
        for j in range(max(1,round(length/3.5))):
            count=max(1,round(length/3.5));u=av+(bv-av)*(j+.05)/count;v=av+(bv-av)*(j+.95)/count
            self.surface([[pt(u,high),pt(v,high),pt(v,high+.75,2),pt(u,high+.75,2)]])
            for t in [.25,.5,.75]:
                q=u+(v-u)*t;self.line(pt(q,high),pt(q,high+.75,2),True)
        for level in [ground+4,ground+7.8]:
            if level<low:continue
            self.line(pt(av,level,1),pt(bv,level,1))
            self.line(pt(av,level+1,1),pt(bv,level+1,1),True)
            self.line(pt(av,level,1),pt(av,level+1,1),True)

    def save(self, provenance):
        coords=np.array(self.faces).reshape(-1,3)
        center=(coords.min(axis=0)+coords.max(axis=0))/2
        center[1]=coords[:,1].min()
        for attr in ['faces','outlines','details']:
            v=np.array(getattr(self,attr)).reshape(-1,3)-center
            setattr(self,attr,np.round(v,3).reshape(-1).tolist())
        result={'id':self.name,'units':'metres','provenance':provenance,
                'faces':self.faces,'outlines':self.outlines,'details':self.details}
        (OUTPUT/(self.name+'.json')).write_text(json.dumps(result,separators=(',',':'))+'\n')
        print(self.name, 'triangles',len(self.faces)//9,'outline segments',len(self.outlines)//6,
              'detail segments',len(self.details)//6, 'size', np.round(coords.max(axis=0)-coords.min(axis=0),2),flush=True)


def german(name):
    root=ET.parse(SOURCE/(name+'-selected.gml')).getroot()
    model=Model(name)
    points=[list(map(float,p.text.split())) for p in root.findall('.//{*}GroundSurface//{*}posList')]
    ground=min(v for p in points for v in p[2::3])
    for kind in ['GroundSurface','RoofSurface','WallSurface']:
        for surface in root.findall('.//{*}'+kind):
            for polygon in surface.findall('.//{*}Polygon'):
                rings=[]
                for pos in polygon.findall('.//{*}posList'):
                    v=list(map(float,pos.text.split()));ring=[[v[i],v[i+2],-v[i+1]] for i in range(0,len(v),3)]
                    if ring[0]==ring[-1]:ring.pop()
                    rings.append(ring)
                if rings:
                    if name=='ksoe' and kind=='GroundSurface':continue
                    if name=='ksoe' and kind=='WallSurface':
                        mid=np.mean(rings[0],axis=0)
                        # Raised curved wing visible in AKBW courtyard photographs.
                        if mid[2] < -5450510 and mid[0]<535829:
                            rings[0]=[[x,max(y,ground+3.8),z] for x,y,z in rings[0]]
                        model.ksoe_shades(rings[0],ground)
                    model.surface(rings,kind!='GroundSurface')
                    if kind=='WallSurface':model.wall_details(rings[0],name,ground)
    if name=='ksoe':
        # Photo-derived columns follow the footprint's circular classroom wing.
        for angle in np.linspace(35,118,8):
            theta=math.radians(angle);x=535795.5+35*math.cos(theta);z=-(5450495+35*math.sin(theta))
            model.column(x,z,ground,ground+3.8,.35)
        # The large inclined roof over the triangular multipurpose space.
        model.surface([[[535780,ground+12.1,-5450482],[535807,ground+12.1,-5450464],
                        [535825,ground+16,-5450490]]])
        # External helical escape stair, visible on the school's current photo.
        cx,cz=535837,-5450485
        model.column(cx,cz,ground,ground+8,.14)
        last=None
        for i in range(49):
            angle=i/48*math.pi*4;h=ground+i/48*8
            a=[cx+.2*math.cos(angle),h,cz+.2*math.sin(angle)]
            b=[cx+1.8*math.cos(angle),h,cz+1.8*math.sin(angle)]
            model.line(a,b,True)
            rail=[b[0],h+1,b[2]]
            model.line(b,rail,True)
            if last:model.line(last,rail,True)
            last=rail
    model.save({'geometry':'LGL Baden-Württemberg LoD2 2026; CityGML building '+root.attrib['{http://www.opengis.net/gml}id'],
                'facade':'Photo-informed line details; window positions are not surveyed.',
                'license':'Datenlizenz Deutschland Namensnennung 2.0',
                'accuracy':'Survey-derived generalized building shell, not a complete 1:1 architectural model.'})


def rossall():
    data=json.loads((SOURCE/'rossall-osm.json').read_text())
    nodes={e['id']:e for e in data['elements'] if e['type']=='node'}
    tr=Transformer.from_crs(4326,27700,always_xy=True)
    # Main historic ensemble, including the separate chapel and inner library.
    ids={168808357,168808360,168808571,168808574}
    ways=[e for e in data['elements'] if e['type']=='way' and e['id'] in ids]
    model=Model('rossall')
    with rasterio.open(SOURCE/'rossall-dsm.tif') as ds,rasterio.open(SOURCE/'rossall-dtm.tif') as dt:
        # Dataset integer elevations are stored in millimetres; see source notes.
        raw=ds.read(1).astype(float)/1000;terrain=dt.read(1).astype(float)/1000
        rows,cols=np.indices(raw.shape);xx,yy=rasterio.transform.xy(ds.transform,rows,cols)
        xx=np.array(xx).reshape(raw.shape);yy=np.array(yy).reshape(raw.shape)
        rng=np.random.default_rng(1844)
        for way in ways:
            poly=Polygon([tr.transform(nodes[n]['lon'],nodes[n]['lat']) for n in way['nodes']]).buffer(0)
            mask=contains_xy(poly,xx,yy)
            base=float(np.median(terrain[mask]))
            # Fit roof planes to the observed samples. No inherited hand-made blocks.
            origin=np.array([poly.centroid.x,poly.centroid.y])
            xy=np.column_stack((xx[mask],yy[mask]))-origin
            heights=raw[mask]
            design=np.column_stack((xy,np.ones(len(xy))))
            remaining=np.ones(len(xy),bool);labels=np.full(len(xy),-1,dtype=int);planes=[]
            for _ in range(50):
                inds=np.flatnonzero(remaining)
                if len(inds)<12:break
                best=np.zeros(len(inds),bool)
                # Fixed random seed makes the reconstruction reproducible.
                for __ in range(170):
                    sample=rng.choice(inds,3,replace=False)
                    try:plane=np.linalg.solve(design[sample],heights[sample])
                    except np.linalg.LinAlgError:continue
                    if np.linalg.norm(plane[:2])>2.4:continue
                    inliers=np.abs(design[inds]@plane-heights[inds])<.22
                    if inliers.sum()>best.sum():best=inliers
                if best.sum()<12:break
                chosen=inds[best];plane=np.linalg.lstsq(design[chosen],heights[chosen],rcond=None)[0]
                labels[chosen]=len(planes);planes.append(plane);remaining[chosen]=False
            if not planes:raise ValueError('No roof planes recovered')
            residual=np.abs(design@np.array(planes).T-heights[:,None])
            labels[remaining]=residual[remaining].argmin(axis=1)
            raster=np.full(raw.shape,-1,dtype=np.int32);raster[mask]=labels
            filtered=median_filter(raster,size=3);raster[mask & (filtered>=0)]=filtered[mask & (filtered>=0)]
            print('Rossall way',way['id'],'roof planes',len(planes),'median residual',round(float(np.median(residual.min(axis=1))),3),flush=True)
            patches=[]
            for geometry,label in shapes(raster,mask=mask,transform=ds.transform):
                patch=shape(geometry).simplify(.65,preserve_topology=True).intersection(poly)
                if patch.is_empty:continue
                parts=list(patch.geoms) if hasattr(patch,'geoms') else [patch]
                plane=planes[int(label)]
                for part in parts:
                    if part.geom_type!='Polygon' or part.area<.3:continue
                    def lift(q):
                        x,y=q;h=float(np.dot([x-origin[0],y-origin[1],1],plane));return [x,max(base+2,h),-y]
                    rings=[[lift(q) for q in list(r.coords)[:-1]] for r in [part.exterior,*part.interiors]]
                    model.surface(rings,outline=part.area>8)
                    patches.append((part,plane))
            # Walls follow the real footprint, with heights sampled just inside
            # the roof edge rather than extending surrounding ground returns.
            coords=list(poly.exterior.coords)
            for a,b in zip(coords,coords[1:]):
                av,bv=np.array(a),np.array(b);length=np.linalg.norm(bv-av)
                if length<.1:continue
                midpoint=(av+bv)/2;vec=bv-av;normal=np.array([-vec[1],vec[0]])/length
                if not poly.contains(Point(*(midpoint+normal*.8))):normal=-normal
                sample=midpoint+normal*1.3;r,c=ds.index(*sample);h=float(raw[r,c])
                # Robust local median rejects isolated ground pixels at eaves.
                vals=[]
                for t in [.25,.5,.75]:
                    q=av+(bv-av)*t+normal*1.3;rr,cc=ds.index(*q)
                    if 0<=rr<raw.shape[0] and 0<=cc<raw.shape[1]:vals.append(raw[rr,cc])
                h=max(base+2,float(np.median(vals)) if vals else h)
                ring=[[a[0],base,-a[1]],[b[0],base,-b[1]],[b[0],h,-b[1]],[a[0],h,-a[1]]]
                model.surface([ring]);model.wall_details(ring,'rossall',base)
    # Four entrance turrets: XY locations and apex heights checked against
    # LiDAR maxima; octagonal profiles and conical caps interpreted from aerial.
    for x,y,apex in [(331486.5,444915.5,21.95),(331487.5,444922.5,21.96),
                      (331499.5,444914.5,21.92),(331500.5,444921.5,23.16)]:
        model.column(x,-y,6,apex-2.2,1.35,8,2.2)
    # The main entry arch links the outer turret pair.
    centre_y=444918.5
    for x in [331499,331487]:
        left=[x,6,-centre_y-2.2];right=[x,6,-centre_y+2.2]
        shoulder_left=[x,10,-centre_y-2.2];shoulder_right=[x,10,-centre_y+2.2]
        peak=[x,12,-centre_y]
        for a,b in [(left,shoulder_left),(shoulder_left,peak),(peak,shoulder_right),(shoulder_right,right)]:model.line(a,b)
    model.save({'geometry':'OpenStreetMap footprints and Environment Agency 1m LiDAR via NERC EIDC; roof planes fitted from observed elevations.',
                'facade':'Photo-informed line details; hidden elevations and exact window positions are not surveyed.',
                'license':'OSM ODbL 1.0; elevation data Open Government Licence 3.0',
                'accuracy':'1m horizontal samples; generalized roof planes. Not a complete 1:1 architectural model.'})

if __name__=='__main__':
    OUTPUT.mkdir(parents=True,exist_ok=True)
    german('jkg');german('ksoe');rossall()
