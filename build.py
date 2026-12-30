"""Builds the hikes pages with nothing but Python's own library.
usage: python3 build.py OUT             the site: OUT/index.html, OUT/<trail>/index.html and their files
       python3 build.py OUT --pages TOP the same, and each folder in `pages` as TOP/<page>/index.html, where TOP holds OUT as `hikes`
       python3 build.py OUT --preview   one page that holds every view, for a private preview"""
import base64, datetime, hashlib, html, json, os, re, shutil, sys

here = os.path.dirname(os.path.abspath(__file__)); out = sys.argv[1]; preview = '--preview' in sys.argv; top = sys.argv[sys.argv.index('--pages') + 1] if '--pages' in sys.argv else None
def read(p): return open(os.path.join(here, p), encoding='utf-8').read()
e = lambda s: html.escape(str(s))
def rich(s): return re.sub(r'\[([^\]]+)\]\((https://[^)\s]+)\)', r'<a href="\2" target="_blank" rel="noopener">\1</a>', e(s))   # [words](address) becomes a link
def named(p):
    """the file's name with a mark that changes when the file does, so a saved page can never pick up a newer video or script"""
    stem, dot = os.path.splitext(os.path.basename(p))
    return f"{stem}-{hashlib.sha256(open(os.path.join(here, p), 'rb').read()).hexdigest()[:8]}{dot}"
STATUS = re.compile(r"\bclos(?:es|ed|ing|ures?)\b|\bclose\b(?! to\b)|reopen|open again|repair|construction|damage|wash(?:ed)? ?out|flood|detour|\b20\d\d\b", re.I)   # words that tell how things stand on a given day
def checked(where, words, when, needed=True):
    """the date a closure or status note was last checked, as a line right under it; "standing rule" marks a note that holds every year"""
    if when is None or when == 'standing rule':
        if needed and when is None and STATUS.search(re.sub(r'\]\([^)]*\)', ']', words)): sys.exit(f'{where}: "{words[:70]}..." tells about a closure or status, so give the date it was last checked, like "December 29, 2026", or "standing rule" if it holds every year')
        return ''
    try: datetime.datetime.strptime(when, '%B %d, %Y')
    except ValueError: sys.exit(f'{where}: write the date it was checked like "December 29, 2026", not "{when}"')
    return f'<span class="checked">Checked {e(when)}</span>'
site = json.loads(read('site.json'))
if preview:
    for s in site['sections']: s['trails'] += s.get('upcoming', [])   # hikes that only the private preview shows
slug = lambda s: s['name'].lower().replace('.', '').replace(' ', '-')
HOME = 'https://joecgo.com/'
FONTS = [('Bai Jamjuree', '500', 'bai-jamjuree-500'), ('Bai Jamjuree', '600', 'bai-jamjuree-600'), ('Nunito Sans', '200 1000', 'nunito-sans'), ('JetBrains Mono', '100 800', 'jetbrains-mono')]

def fonts(url): return ''.join(f'@font-face{{font-family:"{f}";font-weight:{w};font-display:swap;src:url({url(n)}) format("woff2")}}\n' for f, w, n in FONTS)
def ext(url, text, cls=''): return f'<a{cls} href="{e(url)}" target="_blank" rel="noopener">{e(text)} ↗</a>'

def page(title, description, body, up, image=None, address='hikes/'):
    style = f'<style>\n{fonts(lambda n: "data:font/woff2;base64," + base64.b64encode(open(f"{here}/assets/fonts/{n}.woff2", "rb").read()).decode())}{read("assets/hikes.css")}</style>' if preview else f'<link rel="stylesheet" href="{up}assets/{named("assets/hikes.css")}">'
    script = f'<script>\n{read("assets/hikes.js")}{ROUTER}</script>' if preview else f'<script src="{up}assets/{named("assets/hikes.js")}" defer></script>'
    social = '' if preview else f'<meta property="og:title" content="{e(title)}">\n<meta property="og:description" content="{e(description)}">\n<meta property="og:type" content="website">\n<meta property="og:url" content="{HOME}{address}">\n' + (f'<meta property="og:image" content="{HOME}hikes/{image}">\n' if image else '')
    search = '<meta name="claude:search" content="Website for hikers: a list of trail videos and a page for each trail. Playing the video moves a dot along an elevation profile and a contour map. Dark, square-cornered style. Also: trail guide, hiking map, drone-style trail video.">\n' if preview else ''
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{e(title)}</title>
{search}<meta name="description" content="{e(description)}">
{social}{style}
</head>
<body>
{body}
{script}
</body>
</html>
'''

NEEDS = {   # what a trail's `needs` can name: the words, and a drawing on a 24 by 24 square
    'snowshoes': ('Snowshoes required', '<g stroke-width="1.8" transform="rotate(16 12 12) translate(12 12) scale(.82) translate(-12 -12)"><g transform="translate(-5.7 -2.2)"><path d="M12.6 22.3c0-3.6.2-5.2 1.1-6.7 1.3-2.2 3-4.7 3-8.3 0-3.3-1.7-5.6-4.7-5.6S7.3 4 7.3 7.3c0 3.6 1.7 6.1 3 8.3.9 1.5 1.1 3.1 1.1 6.7zM7.5 5.8h9M8.3 11.3h7.4M12 1.7v4.1M12 11.3v4"/></g><g transform="translate(5.7 2.2)"><path d="M12.6 22.3c0-3.6.2-5.2 1.1-6.7 1.3-2.2 3-4.7 3-8.3 0-3.3-1.7-5.6-4.7-5.6S7.3 4 7.3 7.3c0 3.6 1.7 6.1 3 8.3.9 1.5 1.1 3.1 1.1 6.7zM7.5 5.8h9M8.3 11.3h7.4M12 1.7v4.1M12 11.3v4"/></g></g>'),
    'ticket': ('Ticket required', '<path d="M2 6.5h20v3.3a2.2 2.2 0 0 0 0 4.4v3.3H2v-3.3a2.2 2.2 0 0 0 0-4.4zM15.5 6.5v1.8M15.5 11.1v1.8M15.5 15.7v1.8"/>'),
    'gondola': ('Gondola ticket required', '<path d="M2 5 22 2M12 3.5v5M6.5 8.5h11A2.5 2.5 0 0 1 20 11v7.5a3 3 0 0 1-3 3H7a3 3 0 0 1-3-3V11a2.5 2.5 0 0 1 2.5-2.5zM4 15.5h16M9.3 8.5v7M14.7 8.5v7"/>'),
    'pass': ('Parking pass required', '<path d="M8.4 1.6h7.2L19.5 6v14a2.2 2.2 0 0 1-2.2 2.2H6.7A2.2 2.2 0 0 1 4.5 20V6z"/><circle cx="12" cy="5.6" r="1.5"/><path stroke-width="2.2" d="M9.5 19v-8.2h3a2.5 2.5 0 0 1 0 5h-3"/>')}
def icon(need, words=False):
    """the drawing with its words beside it, or with the words only for a pointer that rests on it and for screen readers"""
    text, drawing = NEEDS[need]; drawn = 'viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round"'
    return f'<span class="need"><svg {drawn} aria-hidden="true">{drawing}</svg>{e(text)}</span>' if words else f'<svg class="need" {drawn} role="img" aria-label="{e(text)}"><title>{e(text)}</title>{drawing}</svg>'
def with_icons(t):
    """the trail's name, with an icon for each thing in `needs` that stays on the line of the last word"""
    if not t.get('needs'): return e(t['name'])
    *first, last = t['name'].split(' ')
    return e(' '.join(first) + ' ') + f'<span class="last">{e(last)} {"".join(icon(n) for n in t["needs"])}</span>'

def card(name, t):
    credit = f'<p class="credit">{rich(t["summary_credit"])}</p>' if t.get('summary_credit') else ''
    link = f'#{name}' if preview else f'{name}/'
    picture = f'<img src="{name}/{named(f"trails/{name}/card.jpg")}" width="1280" height="600" alt="{e(t["name"])} drawn in yellow on the ground, seen from the air.">' if os.path.exists(f'{here}/trails/{name}/card.jpg') else '<p class="empty">The picture goes here.</p>'
    return f'''<li><div class="card">{picture}<div>
  <h3><a href="{link}">{with_icons(t)}</a></h3><p class="small">{e(t['place'])}</p><p>{e(t['summary'])}</p><p class="stats">{''.join(f'<span>{e(s)}</span>' for s in t['card'])}</p></div></div>{credit}</li>'''

def where(s, trails):
    """the map at the top of a section. Where two or more of its hikes (or the map's `least`) sit in the part that one of the `closer` maps covers, that part gets a map of its own."""
    m = s.get('map')
    if not m: return ''
    lines = {n: json.loads(read(f'trails/{n}/route.geojson'))['geometry']['coordinates'] for n in s['trails']}
    near = []; boxed = set()   # the closer maps in use: settings, file, hikes, and the part of the ground that the map shows
    for i, c in enumerate(s.get('closer', [])):
        file = f'{slug(s)}-closer' + (f'-{i + 1}' if i else ''); a = json.loads(read(f'areas/{file}.json')); inside = lambda lon, lat: 520 < (lon - a['west']) * a['kx'] < 1480 and 20 < (a['north'] - lat) * a['ky'] < 980
        held = {n: l for n, l in lines.items() if inside(*l[0][:2])}
        if len(held) >= c.get('least', 2): near.append((c, file, held, (a['west'] + 500 / a['kx'], a['north'], a['west'] + 1500 / a['kx'], a['north'] - 1000 / a['ky']))); boxed |= set(held)
    several = len(near) > 1   # then each box and closer map carries its name
    ground = 'Natural Resources Canada' if m.get('heights') == 'canada' else 'USGS 3DEP'
    boxes = [(([c['name']] if several else []) + [f'{len(held)} hike' + 's' * (len(held) > 1)], file, box, c.get('side'), c.get('shift', 0)) for c, file, held, box in near]
    maps = area_map(s, m, slug(s), {n: l for n, l in lines.items() if n not in boxed}, trails, f'Map of the {s["name"]} hikes.', boxes)
    if near: maps = f'<div class="pair{" more" if several else ""}"><div><p class="label">The whole area</p>{maps}</div>' + ''.join(f'<div id="{file}"><p class="label">{e(c["name"]) + ", closer in" if several else "Inside the box, closer in"}</p>{area_map(s, c, file, held, trails, f"Closer map of the hikes near {c['name']}." if several else "Closer map of the hikes inside the box.")}</div>' for c, file, held, _ in near) + '</div>'
    return f'''<figure class="where">{maps}<figcaption class="credit">Tap a hike to open its page. Map: © <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">OpenStreetMap contributors</a>, via Overture Maps. Height lines: {ground}.</figcaption></figure>'''

def area_map(s, m, file, lines, trails, about, boxes=()):
    """a pin and a name for each hike, placed from its route, that open its page. `boxes` are the parts that the closer maps show."""
    a = json.loads(read(f'areas/{file}.json')); at = lambda lon, lat: ((lon - a['west']) * a['kx'], (a['north'] - lat) * a['ky'])
    big, small = (62, 50) if boxes else (46, 36)   # beside a closer map this one is drawn smaller, so its names are larger
    wide = lambda words, size: max(map(len, words)) * size * .55
    def put_text(words, x): return ''.join(f'<tspan x="{x:.0f}" dy="{"1.1em" if i else 0}">{e(w)}</tspan>' for i, w in enumerate(words)) if len(words) > 1 else e(words[0])
    taken = []   # boxes that a name may not cover
    def clash(b): return sum(max(0, min(b[2], c[2]) - max(b[0], c[0])) * max(0, min(b[3], c[3]) - max(b[1], c[1])) for c in taken) + 1e4 * max(0, (350 if boxes else 510) - b[0], b[2] - (1650 if boxes else 1490), 10 - b[1], b[3] - 990)
    def spot(x, y, words, size, gap, side=None, nudge=None):
        """right, left, below or above the point: the side that the map's `sides` names, moved by its `nudge`, or the first with room."""
        w, h, more = wide(words, size), size * (1.15 + 1.1 * (len(words) - 1)), size * 1.1 * (len(words) - 1)
        sides = [(x + gap, y + size * .35 - more / 2, 'start', x + gap), (x - gap, y + size * .35 - more / 2, 'end', x - gap - w), (x, y + gap + size * .8, 'middle', x - w / 2), (x, y - gap - size * .1 - more, 'middle', x - w / 2)]
        if side: tx, ty, anchor, left = sides[('right', 'left', 'below', 'above').index(side)]; dx, dy = nudge or (0, 0); tx += dx; left += dx; ty += dy
        else: tx, ty, anchor, left = min(sides, key=lambda q: clash((q[3], q[1] - size * .85, q[3] + w, q[1] - size * .85 + h)))
        b = (left, ty - size * .85, left + w, ty - size * .85 + h); taken.append(b)
        if left < (333 if boxes else 500) or left + w > (1667 if boxes else 1500): sys.exit(f'{" ".join(words)} is cut off on a phone, which shows only the middle of the {s["name"]} map: change its side in site.json')
        return f'x="{tx:.0f}" y="{ty:.0f}" text-anchor="{anchor}">{put_text(words, tx)}</text>', b
    def pin(n):
        """where the hike starts, or as far along it as `pins` says, where two hikes start side by side"""
        return at(*lines[n][round(m.get('pins', {}).get(n, 0) * (len(lines[n]) - 1))][:2])
    pins = {n: pin(n) for n in lines}; title = lambda n: trails[n].get('map_name') or [trails[n]['name']]
    for n, (x, y) in pins.items():
        if not (520 < x < 1480 and 20 < y < 980): sys.exit(f'{n} is off the {s["name"]} map: change its center or km in site.json and run prepare_area.py again')
    inbox = lambda lon, lat: any(b[0] < lon < b[2] and b[3] < lat < b[1] for _, _, b, *_ in boxes)
    marks = [(words, *at(lon, lat), kind) for words, lon, lat, kind in m['landmarks'] if not inbox(lon, lat)]
    way = {n: ' '.join('{:.0f},{:.0f}'.format(*at(*p[:2])) for p in lines[n][::4] + lines[n][-1:]) for n in lines}
    if '-closer' in file: taken += [(x - 14, y - 14, x + 14, y + 14) for n in lines for x, y in (at(*p[:2]) for p in lines[n][::12])]   # here a route is long enough for a name to hide it
    taken += [(x - 20, y - 20, x + 20, y + 20) for x, y in pins.values()] + [(x - 10, y - 10, x + 10, y + 10) for _, x, y, kind in marks if kind == 'town'] + [((350, 20, 600, 90) if boxes else (510, 20, 760, 90)) if m.get('bar') == 'left' else (1240, 20, 1490, 90)]
    frame = ''
    frames = [(words, to, *at(*box[:2]), *at(*box[2:]), side, shift) for words, to, box, side, shift in boxes]; taken += [f[2:6] for f in frames]
    for words, to, l, t, r, b, side, shift in frames:
        place, text = spot((l + r) / 2, (t + b) / 2 + shift, words, big, (r - l) / 2 + 16, side)
        frame += f'<a href="#{to}"><rect class="frame" x="{l:.0f}" y="{t:.0f}" width="{r - l:.0f}" height="{b - t:.0f}"/><rect x="{min(l, text[0]):.0f}" y="{text[1] - 45:.0f}" width="{max(r, text[2]) - min(l, text[0]):.0f}" height="{text[3] - text[1] + 90:.0f}"/><text class="hike" {place}</a>'
    hikes = ''; put = {}
    for n, (x, y) in pins.items():
        place, (l, t, r, b) = spot(x, y, title(n), big, 28, m.get('sides', {}).get(n), m.get('nudge', {}).get(n)); put[n] = place, (min(l, x - 24), min(t, y - 24), max(r, x + 24), max(b, y + 24))
    for n, (x, y) in pins.items():
        place, (l, t, r, b) = put[n]; up, down = t - (45 if boxes else 30), b + (45 if boxes else 30)   # room for a finger, up to halfway to a neighbor
        for o, (_, q) in put.items():
            if o != n and q[0] < r and q[2] > l:
                if pins[o][1] < y: up = max(up, (q[3] + t) / 2)
                else: down = min(down, (b + q[1]) / 2)
        hikes += f'<a href="{"#" + n if preview else n + "/"}" aria-label="{e(trails[n]["name"])}"><rect x="{l:.0f}" y="{up:.0f}" width="{r - l:.0f}" height="{down - up:.0f}"/><polyline class="way" points="{way[n]}"/><circle cx="{x:.0f}" cy="{y:.0f}" r="{14 if boxes else 10}"/><text class="hike" {place}</a>'
    names = ''.join((f'<circle class="town" cx="{x:.0f}" cy="{y:.0f}" r="7"/>' if kind == 'town' else '') + f'<text class="{kind}" {spot(x, y, words.split(chr(10)), small, (26 if boxes else 16) if kind != "water" else 0, m.get('sides', {}).get(words), m.get('nudge', {}).get(words))[0]}' for words, x, y, kind in marks)
    miles = 10 if m['km'] > 60 else 5 if m['km'] > 20 else 1; bar = miles * 1609.344 / m['km']; right = (370 if boxes else 530) + bar if m.get('bar') == 'left' else 1470
    return f'''<svg{' class="far"' if boxes else ''} viewBox="0 0 2000 1000" preserveAspectRatio="xMidYMid slice" role="group" aria-label="{e(about)}">
  <path class="thin" d="{a['lines']['thin']}"/><path class="water" d="{a['lines']['water']}"/><path class="road" d="{a['lines']['road']}"/>
  {names}{frame}{hikes}<path class="bar" d="M{right - bar:.0f} 72v12h{bar:.0f}v-12"/><text x="{right - bar / 2:.0f}" y="60" text-anchor="middle">{miles} mile{'s' if miles > 1 else ''}</text>
</svg>'''

def key(s, trails):
    used = [n for n in NEEDS if any(n in trails[x].get('needs', []) for x in s['trails'])]
    return f'<p class="needs key">{"".join(icon(n, True) for n in used)}</p>' if used else ''

def index(trails):
    return f'''<main class="wrap" id="view-hikes">
<div class="title"><h1>{e(site['title'])}</h1><nav class="jump" aria-label="Areas">{''.join(f'<a href="#{slug(s)}">{e(s["name"])}</a>' for s in site['sections'])}</nav></div>
{''.join(f'<section class="area" id="{slug(s)}">{f"<span id='{s['was']}'></span>" if "was" in s else ""}<h2>{e(s["name"])}</h2>{where(s, trails)}{key(s, trails)}<ul class="cards">{"".join(card(n, trails[n]) for n in s["trails"])}</ul></section>' for s in site['sections'])}
</main>'''

def trail(name, t, base, section):
    g = json.loads(read(f'trails/{name}/drawn.json')); v = t['video']; M = v.get('miles', g['miles']); prof = [[a * M / g['miles'], b] for a, b in g['profile']] if 'miles' in v else g['profile']; VW, VH = g['view']
    rung = 250 if g['high_ft'] - g['low_ft'] > 400 else 100; low, high = g['low_ft'] // rung * rung, -(-(g['high_ft'] + 40) // rung) * rung
    X = lambda mi: mi / M * 1000; Y = lambda ft: (high - ft) / (high - low) * 200
    ridge = 'M' + 'L'.join(f'{X(a):.1f} {Y(b):.1f}' for a, b in prof)
    nums = dict(miles=f'{M:.2f}', km=f'{M * 1.609344:.1f}', climb=f'{round(g["climb_ft"], -1):,}', drop=f'{round(g.get("drop_ft", 0), -1):,}', both=f'{round(g["climb_ft"] + g.get("drop_ft", 0), -1):,}', start=f'{g["start_ft"]:,}', end=f'{g["end_ft"]:,}')
    say = lambda s: e(s.format(**nums))
    stops = [(M if a == 'end' else a, b) for a, b in t['stops']]
    feet = lambda mi: min(prof, key=lambda p: abs(p[0] - mi))[1]
    marks = lambda gap: [y for y in range(0, high, gap) if y > low and not -(high - low) * .08 < g['start_ft'] - y < (high - low) * .15]   # no label under the dot's first place
    ys = marks(500 if high - low > 800 else 250 if high - low > 500 else 100) or marks(50)
    step = .25 if M < 1.2 else .5 if M < 3.5 else 1 if M < 12 else 5
    xs = [i * step for i in range(int(M / step) + 1) if M - i * step > step * .2]
    ends = g['route'][0], g['route'][-1]; bar = g['units_per_mile'] / 4; right = 60 + bar if t['map'].get('bar') == 'left' else VW - 60
    data = json.dumps(dict(profile=prof, route=g['route'], starts=v.get('line_starts'), runs=v.get('line_runs'), eases=v.get('line_eases')), separators=(',', ':'))
    finish = t.get('finish', 'the ' + t['destination'].lower())   # the end of the trail inside a sentence
    files = f'trails/{name}/'; pins = t['map'].get('pins', {}); filmed = os.path.exists(f'{here}/{files}{v["file"]}')
    if not (filmed or preview): sys.exit(f'{files}{v["file"]} is missing')
    video = f'''<video src="{base}{named(files + v['file'])}" poster="{base}{named(files + v['poster'])}" width="1280" height="720" controls playsinline preload="metadata" aria-label="Video of {'the ' if t['name'].split()[-1] in ('Trail', 'Loop', 'Climb') else ''}{e(t['name'])}, from the start to {e(finish)}. A yellow line follows the trail."></video>''' if filmed else '<p class="empty">The video goes here.</p>'
    def pin(which, at, x, y, words, anchor='start'):
        x, y, anchor = pins.get(which, [x, y, anchor])
        return f'<text class="pin" x="{at[0] + x}" y="{at[1] + y}" text-anchor="{anchor}">{e(words)}</text>'
    back = ('' if preview else '../') + '#' + section   # to the hike's own section in the list, not the top
    for k in ('about', 'getting_there', 'summary'):   # these may tell of the past, so only "is closed" and the like count here
        for x in ([t[k]] if k == 'summary' else t[k]):
            if isinstance(x, str) and re.search(r'\b(?:is|are|been|still|now) closed\b', x): sys.exit(f'{name}, {k}: "{x[:70]}..." tells about a closure, so ' + ('write it as [words, the date it was last checked]' if k == 'about' else 'move it to a note in "winter" with the date it was last checked'))
    about = [x if isinstance(x, list) else [x, None] for x in t['about']]
    notes = [[*x, None][:3] for x in t.get('winter', [])]
    if t.get('winter_title') == 'Right now' and any(c is None for *_, c in notes): sys.exit(f'{name}: every note under "Right now" needs the date it was last checked, or "standing rule"')
    winter = f'''<section class="part"><h2>{e(t.get('winter_title', 'In winter'))}</h2><div>{''.join(f'<p><b>{e(a)}:</b> {rich(b)}{checked(name, f"{a}: {b}", c)}</p>' for a, b, c in notes)}</div></section>
''' if t.get('winter') else ''
    more = t.get('second_video')   # shown under The hike; it has a player of its own and moves nothing else on the page
    if more:
        link = f'''<a class="btn" href="{'#' if preview else '../../'}{more['link'][1]}{'' if preview else '/'}">{e(more['link'][0])}</a>''' if 'link' in more else ''   # to one of the `pages`
        at = lambda f: base + named(files + f); picture = photo(more['photo'], at, name) if 'photo' in more else ''
        more = f'''<section class="part"><h2>{e(more['title'])}</h2><div>{player(more, at, name)}
  <p>{rich(more['words'])}</p><p class="small">{rich(more['made_from'])}</p>{picture}{link}</div></section>
'''
    return f'''<main class="wrap" id="view-{name}">
<div class="title"><p class="back"><a href="{back}">← All hikes</a></p><h1>{e(t['name'])}</h1>{'<p class="needs">' + ''.join(icon(n, True) for n in t['needs']) + '</p>' if t.get('needs') else ''}<p>{e(t['place'])}</p></div>

<figure class="flight" id="flight-{name}">
  <script type="application/json">{data}</script>
  {video}
  <p class="readout"><span><b class="miles">0.00</b> mi</span><span><b class="feet">{g['start_ft']:,}</b> ft</span></p>
  <div class="climb"><p class="label">The climb</p>
    <div class="plot" data-range="{low} {high}"><svg viewBox="0 0 1000 200" preserveAspectRatio="none" role="img" aria-label="Height along the trail, from {g['start_ft']:,} feet at the start to {g['end_ft']:,} feet at {e(finish)}.">
      <clipPath id="clip-{name}"><rect width="0" height="200"/></clipPath>
      {''.join(f'<path class="grid-line" d="M0 {Y(y):.1f}H1000"/>' for y in ys)}
      <path class="under" d="{ridge}V200H0Z"/>{''.join(f'<path class="cross" d="M{X(a):.1f} {Y(feet(a)):.1f}V200"/>' for a, _ in stops[1:-1])}
      <path class="outline" d="{ridge}"/><path class="ridge" d="{ridge}"/><path class="done" clip-path="url(#clip-{name})" d="{ridge}"/></svg>
      {''.join(f'<span class="y{" far" if y in t["map"].get("ft_right", []) else ""}" style="top:{Y(y) / 2:.1f}%">{y:,} ft</span>' for y in ys)}<span class="dot" style="left:0;top:{Y(g['start_ft']) / 2:.1f}%"></span></div>
    <div class="ticks">{''.join(f'<span{' class="last"' if x / M > .93 else ''} style="left:{x / M * 100:.1f}%">{x:g}{" mi" if x else ""}</span>' for x in xs)}</div></div>
  <div class="map"><svg viewBox="0 0 {VW} {VH}" preserveAspectRatio="xMidYMid slice" role="img" aria-label="Map of the trail with height lines every {t['map'].get('contour_ft', 100)} feet.">
    <path class="thin" d="{g['contours']['thin']}"/><path class="bold" d="{g['contours']['bold']}"/>
    {''.join(f'<path class="{k}" d="{g["lines"][k]}"/>' for k in ('water', 'path', 'track', 'rail', 'road') if k in g['lines'])}
    <polyline class="outline" points="{' '.join(f'{a},{b}' for a, b in g['route'])}"/><polyline class="way" points="{' '.join(f'{a},{b}' for a, b in g['route'])}"/><polyline class="done"/>
    {''.join(f'<text class="{l.get("kind", "")}" x="{l["x"]}" y="{l["y"]}">{e(l["text"])}</text>' for l in g['labels'])}
    <circle class="end" cx="{ends[0][0]}" cy="{ends[0][1]}" r="10"/><circle class="end" cx="{ends[1][0]}" cy="{ends[1][1]}" r="10"/><circle class="here" cx="{ends[0][0]}" cy="{ends[0][1]}" r="12"/>
    {pin('start', ends[0], 22, 34, 'Start and end' if t.get('loop') else 'Start')}{'' if t.get('loop') else pin('end', ends[1], 4, 50, t['destination'], 'middle')}
    <path class="bar" d="M{right - bar:.0f} 118v12h{bar:.0f}v-12"/><text x="{right - bar / 2:.0f}" y="106" text-anchor="middle">¼ mi</text>
  </svg></div>
  <figcaption class="small">Tap or drag along the climb to move the video.{' ' + e(v['note']) if v.get('note') else ''}</figcaption>
</figure>

<dl class="facts">{''.join(f'<div><dt class="label">{e(a)}</dt><dd class="v">{say(b)}</dd><dd class="small">{say(c)}{checked(name, f"{a}: {b}. {c}", d)}</dd></div>' for a, b, c, d in ([*x, None][:4] for x in t['facts']))}</dl>

<section class="part"><h2>The hike</h2><div>{''.join(f'<p>{rich(p)}{checked(name, p, d, False)}</p>' for p, d in about)}
  <ol class="stops">{''.join(f'<li><button type="button" data-flight="flight-{name}" data-part="{a / M:.4f}"><span>{a:.2f} mi</span><b>{e(b)}</b></button></li>' for a, b in stops)}</ol>
  <p class="small">These distances are measured on the mapped path, like the ones in the {'trail ' if more else ''}video.</p></div></section>
{more or ''}{winter}<section class="part"><h2>Getting there</h2><div>{''.join(f'<p>{e(p)}</p>' for p in t['getting_there'])}{ext(t['directions'], 'Directions', ' class="btn"')}</div></section>
<section class="part"><h2>Before you go</h2><ul class="links">{''.join(f'<li>{ext(u, b)}<span class="small">{e(a)}</span></li>' for a, b, u in t['before_you_go'])}</ul></section>
<div class="credits"><p>Facts from {', '.join(f'<a href="{e(u)}" target="_blank" rel="noopener">{e(b)}</a>' for _, b, u in t['sources'])}, checked {e(t['checked'])}. {"The trail video's trees are modeled, and neither video shows" if more else "The video's trees are modeled, and it doesn't show"} today's conditions.</p>
  <p>{' · '.join(rich(c) for c in t['credits'])}</p></div>
</main>'''

def stand_in(m, where):
    """marks a picture or video in the private preview that the right one has yet to replace. The site build stops at it."""
    if 'stand_in' not in m: return ''
    if not preview: sys.exit(f'{where}: {m["file"] if "file" in m else "a picture"} is a stand-in. Put the right one in and take out "stand_in"')
    return f'<p class="stand-in"><b>Draft:</b> {e(m["stand_in"])}</p>'

def player(v, at, where, preload='none'):
    """a video that moves nothing else on the page"""
    return f'''<video class="second" src="{at(v['file'])}" poster="{at(v['poster'])}" width="1280" height="720" controls playsinline preload="{preload}" aria-label="{e(v['label'])}"></video>{stand_in(v, where)}'''

def photo(m, at, where):
    w, h = m['size']
    return f'<figure class="photo"><img src="{at(m["file"])}" width="{w}" height="{h}" alt="{e(m["alt"])}"><figcaption class="small">{rich(m["caption"])}</figcaption></figure>{stand_in(m, where)}'

def story(name, p, trails):
    """a page of its own with a video on top, a few numbers, and parts with words, a video, a photo or a pair of pictures to compare"""
    where = lambda f: f if f.startswith('trails/') else f'pages/{name}/{f}'   # a video or photo that a trail's page shows too stays in that trail's folder
    def at(f): return (('' if preview else '../hikes/') + f.split('/')[1] + '/' if f.startswith('trails/') else name + '/' if preview else '') + named(where(f))
    def compare(c):
        w, h = c['size']
        pictures = ''.join(f'<div><img src="{at(f)}" width="{w}" height="{h}" alt="{e(alt)}" draggable="false"><b>{e(year)}</b></div>' for year, f, alt in c['pictures'])
        return f'<div class="compare" data-first="{e(c["pictures"][0][0])}" data-last="{e(c["pictures"][1][0])}">{pictures}</div>{stand_in(c, name)}'
    def part(x):
        t = x.get('trail'); link = f'''<a class="btn" href="{'#' if preview else '../hikes/'}{t}{'' if preview else '/'}">{e(trails[t]['name'])} hike</a>''' if t else ''
        return f'''<section class="part"><h2>{e(x['title'])}</h2><div>{player(x['video'], at, name) if 'video' in x else ''}{''.join(f'<p>{rich(w)}</p>' for w in x.get('words', []))}{compare(x['compare']) if 'compare' in x else ''}{photo(x['photo'], at, name) if 'photo' in x else ''}{link}</div></section>'''
    v = p['video']
    return f'''<main class="wrap story" id="view-{name}">
<div class="title"><p class="back"><a href="{HOME if preview else '../'}hikes/#{p['back']}">← All hikes</a></p><h1>{e(p['title'])}</h1><p>{e(p['place'])}</p></div>
<figure>{player(v, at, name, 'metadata')}<figcaption class="small">{e(v['caption'])}</figcaption></figure>
<dl class="facts">{''.join(f'<div><dt class="label">{e(a)}</dt><dd class="v">{e(b)}</dd><dd class="small">{e(c)}</dd></div>' for a, b, c in p['facts'])}</dl>
{chr(10).join(map(part, p['parts']))}
<div class="credits"><p>{' · '.join(rich(c) for c in p['credits'])}</p></div>
</main>'''

def story_files(name, p):
    """the page's own files, as it asks for them; those of a trail go up with that trail"""
    media = [p['video'], *(x[k] for x in p['parts'] for k in ('video', 'photo') if k in x)]
    files = {m[k] for m in media for k in ('file', 'poster') if k in m} | {f for x in p['parts'] if 'compare' in x for _, f, _ in x['compare']['pictures']} | {p['share']}
    return [f for f in sorted(files) if not f.startswith('trails/') and os.path.exists(f'{here}/pages/{name}/{f}')]

def extra(p, trails, base):
    """a page of its own with pictures and steps, reached only by its address"""
    def one(r):
        t = trails[r['trail']]; link = f'../hikes/{r["trail"]}/'
        return f'''<div><h2><a href="{link}">{e(t["name"])}</a></h2><p class="stats">{"".join(f"<span>{e(s)}</span>" for s in t["card"])}</p><p>{e(r["text"])}</p></div>'''
    credits = list(dict.fromkeys(c for r in p['routes'] for c in trails[r['trail']]['credits']))
    return f'''<main class="wrap way-there">
<div class="title"><p class="back"><a href="../hikes/">← All hikes</a></p><h1>{e(p['title'])}</h1><p>{e(p['place'])}</p><p>{e(p['intro'])}</p></div>
<img src="{base(p['image'])}" width="1800" height="1600" alt="{e(p['alt'])}">
<ol>{''.join(f'<li>{e(s)}</li>' for s in p['steps'])}</ol>
<section class="joins">{''.join(map(one, p['routes']))}</section>
<p class="small">{rich(p['note'])}</p>
<div class="credits"><p>{' · '.join(rich(c) for c in credits)}</p></div>
</main>'''

ROUTER = '''
// Preview only: one page holds every view, and the part after # picks one.
const views = [...document.querySelectorAll('main')];
const route = () => {
  const spot = document.getElementById(location.hash.slice(1));   // a place inside a view, such as a section of the list
  const pick = views.find((v) => v.id === 'view-' + location.hash.slice(1)) || spot?.closest('main') || views[0];
  for (const v of views) { v.hidden = v !== pick; if (v !== pick) for (const x of v.querySelectorAll('video')) x.pause(); }
  if (spot) spot.scrollIntoView(); else scrollTo(0, 0);
};
addEventListener('hashchange', route); route();
'''

trails = [(n, json.loads(read(f'trails/{n}/trail.json'))) for s in site['sections'] for n in s['trails']]; section = {n: slug(s) for s in site['sections'] for n in s['trails']}
def write(p, s):
    p = os.path.join(out, p); os.makedirs(os.path.dirname(p) or '.', exist_ok=True); open(p, 'w', encoding='utf-8').write(s)
def media(n, t):
    os.makedirs(f'{out}/{n}', exist_ok=True)
    more = t.get('second_video', {})
    for f in sorted({t['video']['file'], t['video']['poster'], 'card.jpg', *(more[k] for k in ('file', 'poster') if k in more), *([more['photo']['file']] if 'photo' in more else [])}):
        if os.path.exists(f'{here}/trails/{n}/{f}'): shutil.copyfile(f'{here}/trails/{n}/{f}', f'{out}/{n}/{named(f"trails/{n}/{f}")}')
        else: print('missing:', f'trails/{n}/{f}')
for n, t in trails: media(n, t)
def stories(): return [(n, p) for n in sorted(os.listdir(f'{here}/pages')) for p in [json.loads(read(f'pages/{n}/page.json'))] if p.get('layout') == 'story']
if preview:
    for n, p in stories():
        os.makedirs(f'{out}/{n}', exist_ok=True)
        for f in story_files(n, p): shutil.copyfile(f'{here}/pages/{n}/{f}', f'{out}/{n}/{named(f"pages/{n}/{f}")}')
    write('index.html', page('Hikes', site['description'], index(dict(trails)) + ''.join(trail(n, t, n + '/', section[n]) for n, t in trails) + ''.join(story(n, p, dict(trails)) for n, p in stories()), ''))
else:
    for n in sorted(os.listdir(f'{here}/pages')) if top else []:
        p = json.loads(read(f'pages/{n}/page.json')); os.makedirs(f'{top}/{n}')   # stops if the site has something there already
        if p.get('layout') == 'story':   # made to be found and shared
            for f in story_files(n, p): shutil.copyfile(f'{here}/pages/{n}/{f}', f'{top}/{n}/{named(f"pages/{n}/{f}")}')
            open(f'{top}/{n}/index.html', 'w', encoding='utf-8').write(page(p['title'], p['description'], story(n, p, dict(trails)), '../hikes/', f'../{n}/{named(f"pages/{n}/{p["share"]}")}', f'{n}/').replace(f'{HOME}hikes/../', HOME).replace('<meta property="og:type"', '<meta name="twitter:card" content="summary_large_image">\n<meta property="og:type"', 1))
            continue
        shutil.copyfile(f'{here}/pages/{n}/{p["image"]}', f'{top}/{n}/{named(f"pages/{n}/{p["image"]}")}')
        words = page(f'{p["title"]} · Hikes', p['intro'], extra(p, dict(trails), lambda f: named(f'pages/{n}/{f}')), '../hikes/', address=f'{n}/')
        open(f'{top}/{n}/index.html', 'w', encoding='utf-8').write(words.replace('<meta name="description"', '<meta name="robots" content="noindex">\n<meta name="description"', 1))
    write('index.html', page('Hikes', site['description'], index(dict(trails)), '', f'{site["cover"]}/' + named(f'trails/{site["cover"]}/card.jpg')))
    for n, t in trails: write(f'{n}/index.html', page(f'{t["name"]} · Hikes', f'{t["name"]}, {t["place"]}. {t["summary"]}', trail(n, t, '', section[n]), '../', f'{n}/' + named(f'trails/{n}/{t["video"]["poster"]}'), f'hikes/{n}/'))
    os.makedirs(f'{out}/assets/fonts', exist_ok=True)
    write('assets/' + named('assets/hikes.css'), fonts(lambda n: f'fonts/{n}.woff2') + read('assets/hikes.css')); write('assets/' + named('assets/hikes.js'), read('assets/hikes.js'))
    write('assets/hikes.js', read('assets/refresh.js'))   # the script's old address, which pages saved before the marked names still ask for
    for *_, n in FONTS: shutil.copyfile(f'{here}/assets/fonts/{n}.woff2', f'{out}/assets/fonts/{n}.woff2')
print('built', out, [n for n, _ in trails])
