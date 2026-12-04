"""Public-domain Natural Earth v5.1.2: 110m land and 50m admin-0 label points."""
from pathlib import Path
import json, math
def xy(lon,lat):
    return round((lon+180)*960/360), round((85-lat)*3)
def simplify(points,tol=1.25):
    if len(points)<3:return points
    x,y=points[0]; dx=points[-1][0]-x;dy=points[-1][1]-y
    denom=dx*dx+dy*dy
    def dist(p):
        q=min(1,max(0,((p[0]-x)*dx+(p[1]-y)*dy)/denom)) if denom else 0
        return (p[0]-x-q*dx)**2+(p[1]-y-q*dy)**2
    i=max(range(1,len(points)-1),key=lambda i:dist(points[i]))
    return simplify(points[:i+1],tol)[:-1]+simplify(points[i:],tol) if dist(points[i])>tol**2 else [points[0],points[-1]]
paths=[]
for source in json.loads(Path('land.geojson').read_text())['features']:
    geo=source['geometry']
    polygons=[geo['coordinates']] if geo['type']=='Polygon' else geo['coordinates']
    for poly in polygons:
        for ring in poly:
            if max(v[1] for v in ring)<-64:continue
            pts=[xy(*v) for v in ring]
            if not pts or abs(sum(x*v-u*y for (x,y),(u,v) in zip(pts,pts[1:])))/2<3: continue
            pts=simplify(pts)
            if len(set(pts))<3:continue
            paths.append("M"+" ".join(f"{x},{y}" for x,y in pts[:-1])+"Z")
points={};fallback={}
for feat in json.loads(Path('countries.geojson').read_text())['features']:
    p=feat['properties']; code=p['ISO_A2'];alt=p['ISO_A2_EH']
    if not -62<=p['LABEL_Y']<=85:continue
    pair=xy(p['LABEL_X'],p['LABEL_Y'])
    if len(code)==2 and code.isalpha():points[code]=pair
    elif len(alt)==2 and alt.isalpha():fallback.setdefault(alt,pair)
points={**fallback,**points}
assert len(points)>225 and all(c in points for c in ['GB','US','FR','NO','ZA','AU','JP','BR','IN'])
Path('world-map.js').write_text('// Made with Natural Earth (public domain), v5.1.2. Approximate country label points, not visitor coordinates.\n'
+'export const WORLD_LAND = '+json.dumps(''.join(paths),separators=(',',':'))+';\n'
+'export const COUNTRY_POINTS = '+json.dumps(dict(sorted(points.items())),separators=(',',':'))+';\n')
print(len(paths),len(points),Path('world-map.js').stat().st_size)
