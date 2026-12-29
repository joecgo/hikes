"""Draws the map at the top of a section on the list of hikes: height lines, water and main roads.
usage: python3 prepare_area.py Whistler area.json [closer 1]     (needs numpy, scipy, shapely, pillow, contourpy, and rasterio for Canada; run once per section)
Reads  the section's `map` in site.json, or its first, second... `closer` map, and the area.json that fetch_area.py makes. Writes areas/<section>.json (or areas/<section>-closer.json, areas/<section>-closer-2.json...), which build.py reads.
The drawing is 2000 by 1000 units: phones show the square in the middle, `km` across, and wide screens show all of it.
The hikes themselves aren't in it: build.py places them from their routes, so a new hike needs no new map."""
import io, json, math, sys, urllib.parse, urllib.request
import numpy as np, contourpy
from PIL import Image
from scipy.ndimage import gaussian_filter
from shapely.geometry import shape
from shapely.ops import unary_union
name = sys.argv[1]; which = int(sys.argv[4]) if len(sys.argv) > 4 else 0; m = next(s for s in json.load(open('site.json'))['sections'] if s['name'] == name); m = m['closer'][which - 1] if which else m['map']
lon, lat = m['center']; la = math.radians(lat); unit = m['km']                   # one unit of the drawing, in metres
kx = (111412.84 * math.cos(la) - 93.5 * math.cos(3 * la)) / unit; ky = (111132.92 - 559.82 * math.cos(2 * la)) / unit   # units per degree
W, E, S, N = lon - 1000 / kx, lon + 1000 / kx, lat - 500 / ky, lat + 500 / ky
to = lambda p: np.c_[(np.asarray(p, float)[:, 0] - W) * kx, (N - np.asarray(p, float)[:, 1]) * ky]
w, h = 1000, 500
if m.get('heights') == 'canada':
    import rasterio
    from rasterio.vrt import WarpedVRT
    with rasterio.open('/vsicurl/https://canelevation-dem.s3.ca-central-1.amazonaws.com/mrdem-30/mrdem-30-dtm.tif') as f, WarpedVRT(
            f, crs='EPSG:4326', transform=rasterio.transform.from_bounds(W, S, E, N, w, h), width=w, height=h, resampling=rasterio.enums.Resampling.average) as v: dem = v.read(1).astype(float)
else:
    dem = np.array(Image.open(io.BytesIO(urllib.request.urlopen('https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage?' + urllib.parse.urlencode(
        dict(bbox=f'{W},{S},{E},{N}', bboxSR=4326, imageSR=4326, size=f'{w},{h}', format='tiff', pixelType='F32', interpolation='RSP_BilinearInterpolation', adjustAspectRatio='false', f='image')), timeout=120).read())), float)
dem = np.where(np.isfinite(dem) & (dem > -500), dem, 0)

def thin(a, tol):
    """Douglas-Peucker: drop points that sit within tol of the line"""
    if len(a) < 3: return a
    v = a[-1] - a[0]; L = math.hypot(*v)
    e = np.abs(v[0] * (a[:, 1] - a[0, 1]) - v[1] * (a[:, 0] - a[0, 0])) / L if L else np.hypot(*(a - a[0]).T)
    i = int(e.argmax())
    return np.r_[thin(a[:i + 1], tol)[:-1], thin(a[i:], tol)] if e[i] > tol else a[[0, -1]]
def path(a, close=False): return 'M' + 'L'.join(f'{x:.0f} {y:.0f}' for x, y in a) + ('Z' if close else '')
gen = contourpy.contour_generator(np.arange(w) * 2 + 1, np.arange(h) * 2 + 1, gaussian_filter(dem, 4) * 3.28084); step = m['contour_ft']
lines = dict(thin='', water='', road='')
for level in range(step, int(dem.max() * 3.28084), step):
    for c in gen.lines(level):
        if np.hypot(*np.diff(c, axis=0).T).sum() > 80: lines['thin'] += path(thin(c, 1.5))
raw = json.load(open(sys.argv[2]))
area = lambda a: abs(np.dot(a[:, 0], np.roll(a[:, 1], 1)) - np.dot(a[:, 1], np.roll(a[:, 0], 1))) / 2
polys = [shape(r['geom']).buffer(0) for r in raw['water'] if r['class'] not in ('stream', 'canal', 'ditch', 'bay', 'strait') and r['geom']['type'].endswith('Polygon')]
merged = unary_union(polys)   # one outline where a river, a lake and the sea overlap
for p in getattr(merged, 'geoms', [merged]):
    rings = [to(x.coords) for x in (p.exterior, *p.interiors)]
    if area(rings[0]) > 150: lines['water'] += ''.join(path(thin(a, 1), True) for a in rings if area(a) > 40)
for r in raw['road']:
    if r['class'] in m.get('roads', ('motorway', 'trunk', 'primary')):
        a = to(r['geom']['coordinates'])
        if ((a > -40) & (a < [2040, 1040])).all(1).any(): lines['road'] += path(thin(a, .7))
out = f'areas/{name.lower().replace(".", "").replace(" ", "-")}{"" if not which else "-closer" if which == 1 else f"-closer-{which}"}.json'
json.dump(dict(west=W, north=N, kx=round(kx, 3), ky=round(ky, 3), lines=lines), open(out, 'w'), separators=(',', ':'))
print(out, [round(v, 3) for v in (W, S, E, N)], {k: len(v) for k, v in lines.items()})
