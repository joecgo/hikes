"""Draws what a trail page needs from its route: the elevation profile and the map.
usage: python3 prepare.py chanterelle [overture.json]     (needs numpy, scipy, pillow, contourpy, and rasterio for a trail in Canada; run once per trail)
Reads  trails/<name>/trail.json and route.geojson, and the paths, roads and water near it. Those come from the overture.json
       that trail-flyover's fetch_paths.py makes; name it the first time, and they are kept in trails/<name>/nearby.geojson.
Writes trails/<name>/drawn.json, which build.py reads. Ground heights come from the USGS 3DEP elevation service,
       or, with "heights": "canada" in the trail's map settings, from Natural Resources Canada's elevation files."""
import io, json, math, sys, urllib.parse, urllib.request
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter, gaussian_filter1d, map_coordinates
import contourpy

name = sys.argv[1]; folder = f'trails/{name}/'
trail = json.load(open(folder + 'trail.json'))
route = json.load(open(folder + 'route.geojson'))
line = np.array(route['geometry']['coordinates'], float)[:, :2]
FT, MI = 3.28084, 1609.344

# --- the map's frame, in degrees, and metres per degree there
W, S, E, N = trail['map']['box']
lat = math.radians((S + N) / 2)
kx = 111412.84 * math.cos(lat) - 93.5 * math.cos(3 * lat); ky = 111132.92 - 559.82 * math.cos(2 * lat)
width, height = (E - W) * kx, (N - S) * ky                        # metres
VW = 1000; k = VW / width; VH = round(height * k)                 # the drawing's own units
def to_map(p): p = np.asarray(p, float); return np.c_[(p[:, 0] - W) * kx * k, (N - p[:, 1]) * ky * k]

# --- ground heights, 2 m apart
w, h = int(width / 2), int(height / 2)
def usgs():
    """in pieces of about 1,000 points, each tried a few times, because the service often fails on big pictures"""
    import time
    from concurrent.futures import ThreadPoolExecutor
    xs = np.linspace(0, w, max(1, round(w / 1000)) + 1).astype(int); ys = np.linspace(0, h, max(1, round(h / 1000)) + 1).astype(int); out = np.zeros((h, w))
    def piece(box):
        l, t, r, b = box
        url = 'https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage?' + urllib.parse.urlencode(
            dict(bbox=f'{W + (E - W) * l / w},{N - (N - S) * b / h},{W + (E - W) * r / w},{N - (N - S) * t / h}', bboxSR=4326, imageSR=4326, size=f'{r - l},{b - t}', format='tiff', pixelType='F32', interpolation='RSP_BilinearInterpolation', adjustAspectRatio='false', f='image'))
        for again in range(6):
            try: out[t:b, l:r] = np.array(Image.open(io.BytesIO(urllib.request.urlopen(url, timeout=60).read())), float); return
            except Exception:
                if again == 5: raise
                time.sleep(3)
    with ThreadPoolExecutor(4) as pool: list(pool.map(piece, [(l, t, r, b) for l, r in zip(xs, xs[1:]) for t, b in zip(ys, ys[1:])]))
    return out
def canada():
    """1 m lidar heights where they exist (HRDEM mosaic, tile 2_4: southern British Columbia), and the 30 m model around them"""
    import rasterio
    from rasterio.vrt import WarpedVRT
    def read(p):
        with rasterio.open('/vsicurl/https://canelevation-dem.s3.ca-central-1.amazonaws.com/' + p) as f, WarpedVRT(
                f, crs='EPSG:4326', transform=rasterio.transform.from_bounds(W, S, E, N, w, h), width=w, height=h, resampling=rasterio.enums.Resampling.bilinear) as v:
            return v.read(1, masked=True).astype(float).filled(np.nan)
    lidar, coarse = read('hrdem-mosaic-1m/2_4-mosaic-1m-dtm.tif'), read('mrdem-30/mrdem-30-dtm.tif')
    global gap; gap = np.isnan(lidar); print(f'lidar covers {100 - gap.mean() * 100:.0f}% of the map')
    if gap.all(): return coarse
    # carry the difference between the two outward from the edge, so the join leaves no step
    away, (i, j) = distance_transform_edt(gap, return_indices=True)
    return np.where(gap, coarse + (lidar - coarse)[i, j] * np.exp(-away / 60), lidar)
dem = canada() if trail['map'].get('heights') == 'canada' else usgs()
on = map_coordinates(dem, [(N - line[:, 1]) * ky / height * h - .5, (line[:, 0] - W) * kx / width * w - .5], order=1, mode='nearest')
assert np.isfinite(on).all(), 'no ground heights under part of the route'

# --- profile: a point every 3 m, heights smoothed the same way as in the video
m = np.c_[(line[:, 0] - W) * kx, (N - line[:, 1]) * ky]
d = np.r_[0, np.hypot(*np.diff(m, axis=0).T).cumsum()]
q = np.linspace(0, d[-1], int(d[-1] / 3) + 1)
p = np.c_[np.interp(q, d, m[:, 0]), np.interp(q, d, m[:, 1])]
z = gaussian_filter1d(map_coordinates(dem, [p[:, 1] / height * h - .5, p[:, 0] / width * w - .5], order=1, mode='nearest'), 5, mode='nearest')
if trail['map'].get('smooth_gaps'):   # a stretch without lidar has only 30 m cells, a few metres off: smooth it over about 100 m, as in the video
    off = map_coordinates(gap.astype(float), [p[:, 1] / height * h - .5, p[:, 0] / width * w - .5], order=0, mode='nearest') > .5
    step = d[-1] / (len(q) - 1); part = np.clip(distance_transform_edt(off) * step / 120, 0, 1)
    z = z * (1 - part) + gaussian_filter1d(z, 100 / step, mode='wrap' if trail.get('loop') else 'nearest') * part
for ends in trail['map'].get('bridges', []):   # a bridge runs straight from bank to bank, where the ground models follow the river bed
    i, j = sorted(int(np.hypot(*(p - [(x - W) * kx, (N - y) * ky]).T).argmin()) for x, y in ends)
    i, j = max(i - 1, 0), min(j + 1, len(z) - 1); z[i:j + 1] = np.linspace(z[i], z[j], j - i + 1)
s = np.r_[0, np.sqrt(np.diff(q) ** 2 + np.diff(z) ** 2).cumsum()]   # distance over the ground
n = 260; u = np.linspace(0, s[-1], n)
profile = [[round(x / MI, 4), round(y * FT)] for x, y in zip(u, np.interp(u, s, z))]
at = np.c_[np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])] * k   # the same points on the map
up = np.diff(z)

# --- map: contours and the lines around the trail
def thin(a, tol):
    """Douglas-Peucker: drop points that sit within tol of the line"""
    if len(a) < 3: return a
    v = a[-1] - a[0]; L = math.hypot(*v)
    e = np.abs(v[0] * (a[:, 1] - a[0, 1]) - v[1] * (a[:, 0] - a[0, 0])) / L if L else np.hypot(*(a - a[0]).T)
    i = int(e.argmax())
    return np.r_[thin(a[:i + 1], tol)[:-1], thin(a[i:], tol)] if e[i] > tol else a[[0, -1]]
def clip(a, lo=-20, hi=(1020, VH + 20)):
    """cut a closed outline to the drawing"""
    for axis, sign, edge in ((0, 1, lo), (0, -1, -hi[0]), (1, 1, lo), (1, -1, -hi[1])):
        out = []
        for i in range(len(a)):
            p, q = a[i - 1], a[i]; f, g = sign * p[axis] - edge, sign * q[axis] - edge
            if (f >= 0) != (g >= 0): out.append(p + (q - p) * f / (f - g))
            if g >= 0: out.append(q)
        a = np.array(out).reshape(-1, 2)
        if not len(a): break
    return a
def path(a, close=False): return 'M' + 'L'.join(f'{x:.0f} {y:.0f}' for x, y in a) + ('Z' if close else '')
feet = gaussian_filter(dem, 7) * FT
gen = contourpy.contour_generator((np.arange(w) + .5) / w * VW, (np.arange(h) + .5) / h * VH, feet)
step = trail['map'].get('contour_ft', 100); contours = {'thin': '', 'bold': ''}
for level in range(int(feet.min() // step + 1) * step, int(feet.max()) + 1, step):
    for c in gen.lines(level):
        if np.hypot(*np.diff(c, axis=0).T).sum() > 60: contours['bold' if level % (5 * step) == 0 else 'thin'] += path(thin(c, .8))
if len(sys.argv) > 2:
    raw = json.load(open(sys.argv[2])); keep = []
    ways = set(route['properties'].get('ways', []))
    def near(c): return any(W - .004 < x[0] < E + .004 and S - .004 < x[1] < N + .004 for x in c)
    for r in raw['seg']:
        way = ((r.get('sources') or [{}])[0].get('record_id') or '').split('@')[0]; kind = r['class']
        if way in ways or kind in (None, 'unknown') or r.get('subclass') == 'driveway' or not near(r['geom']['coordinates']): continue
        kind = 'rail' if r.get('subtype') == 'rail' or kind == 'standard_gauge' else 'track' if kind in ('track', 'service', 'unclassified') else 'path' if kind in ('path', 'footway', 'cycleway', 'steps', 'bridleway') else 'road'
        keep.append(dict(type='Feature', properties=dict(kind=kind, name=r.get('name')), geometry=r['geom']))
    keep += [dict(type='Feature', properties=dict(kind='water', name=r.get('name')), geometry=r['geom']) for r in raw['water'] if r['geom']['type'] == 'Polygon' and (r.get('name') or r['class'] == 'river')]
    json.dump(dict(type='FeatureCollection', attribution='© OpenStreetMap contributors (ODbL), via Overture Maps', features=keep), open(folder + 'nearby.geojson', 'w'))
lines = {}
for f in json.load(open(folder + 'nearby.geojson'))['features']:
    g = f['geometry']; kind = f['properties']['kind']
    for part in ([g['coordinates']] if g['type'] == 'LineString' else g['coordinates']):
        a = to_map(np.array(part)[:, :2])
        if kind == 'water': a = clip(a)
        if len(a): lines[kind] = lines.get(kind, '') + path(thin(a, .6), kind == 'water')

json.dump(dict(miles=round(s[-1] / MI, 3), start_ft=round(z[0] * FT), end_ft=round(z[-1] * FT), high_ft=round(z.max() * FT), low_ft=round(z.min() * FT),
               climb_ft=round(float(up[up > 0].sum()) * FT), drop_ft=round(float(-up[up < 0].sum()) * FT), profile=profile, view=[VW, VH], units_per_mile=round(MI * k, 1),
               route=[[round(x, 1), round(y, 1)] for x, y in at], contours=contours, lines=lines,
               labels=[dict(l, x=round(float(to_map([l['at']])[0, 0])), y=round(float(to_map([l['at']])[0, 1]))) for l in trail['map']['labels']]),
          open(folder + 'drawn.json', 'w'), separators=(',', ':'))
g = json.load(open(folder + 'drawn.json')); print({k: v for k, v in g.items() if isinstance(v, (int, float))}, VW, VH, {k: len(v) for k, v in {**contours, **lines}.items()})
