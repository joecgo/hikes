"""Builds the hikes pages with nothing but Python's own library.
usage: python3 build.py OUT             the site: OUT/index.html, OUT/<trail>/index.html and their files
       python3 build.py OUT --preview   one page that holds every view, for a private preview"""
import base64, hashlib, html, json, os, re, shutil, sys

here = os.path.dirname(os.path.abspath(__file__)); out = sys.argv[1]; preview = '--preview' in sys.argv
def read(p): return open(os.path.join(here, p), encoding='utf-8').read()
e = lambda s: html.escape(str(s))
def rich(s): return re.sub(r'\[([^\]]+)\]\((https://[^)\s]+)\)', r'<a href="\2" target="_blank" rel="noopener">\1</a>', e(s))   # [words](address) becomes a link
def named(p):
    """the file's name with a mark that changes when the file does, so a saved page can never pick up a newer video or script"""
    stem, dot = os.path.splitext(os.path.basename(p))
    return f"{stem}-{hashlib.sha256(open(os.path.join(here, p), 'rb').read()).hexdigest()[:8]}{dot}"
site = json.loads(read('site.json')); HOME = 'https://joecgo.com/'
FONTS = [('Bai Jamjuree', '500', 'bai-jamjuree-500'), ('Bai Jamjuree', '600', 'bai-jamjuree-600'), ('Nunito Sans', '200 1000', 'nunito-sans'), ('JetBrains Mono', '100 800', 'jetbrains-mono')]

def fonts(url): return ''.join(f'@font-face{{font-family:"{f}";font-weight:{w};font-display:swap;src:url({url(n)}) format("woff2")}}\n' for f, w, n in FONTS)
def ext(url, text, cls=''): return f'<a{cls} href="{e(url)}" target="_blank" rel="noopener">{e(text)} ↗</a>'

def page(title, description, body, up, image=None, address=''):
    style = f'<style>\n{fonts(lambda n: "data:font/woff2;base64," + base64.b64encode(open(f"{here}/assets/fonts/{n}.woff2", "rb").read()).decode())}{read("assets/hikes.css")}</style>' if preview else f'<link rel="stylesheet" href="{up}assets/{named("assets/hikes.css")}">'
    script = f'<script>\n{read("assets/hikes.js")}{ROUTER}</script>' if preview else f'<script src="{up}assets/{named("assets/hikes.js")}" defer></script>'
    social = '' if preview else f'<meta property="og:title" content="{e(title)}">\n<meta property="og:description" content="{e(description)}">\n<meta property="og:type" content="website">\n<meta property="og:url" content="{HOME}hikes/{address}">\n' + (f'<meta property="og:image" content="{HOME}hikes/{image}">\n' if image else '')
    search = '<meta name="claude:search" content="Website for hikers: a list of trail videos and a page for one trail. Playing the video moves a dot along an elevation profile and a contour map. Dark, square-cornered style. Also: trail guide, hiking map, drone-style trail video.">\n' if preview else ''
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

def card(name, t):
    link = f'#{name}' if preview else f'{name}/'
    return f'''<li class="card"><img src="{name}/{named(f"trails/{name}/card.jpg")}" width="1280" height="600" alt="{e(t['name'])} drawn in yellow on the hillside, seen from the air."><div>
  <h2><a href="{link}">{e(t['name'])}</a></h2><p class="small">{e(t['place'])}</p><p>{e(t['summary'])}</p><p class="stats">{''.join(f'<span>{e(s)}</span>' for s in t['card'])}</p></div></li>'''

def index(trails):
    return f'''<main class="wrap" id="view-hikes">
<div class="title"><h1>{e(site['title'])}</h1></div>
<ul class="cards">{''.join(card(n, t) for n, t in trails)}</ul>
{''.join(f'<div class="credits"><p>{rich(t["summary_credit"])}</p></div>' for _, t in trails if t.get('summary_credit'))}
</main>'''

def trail(name, t, base):
    g = json.loads(read(f'trails/{name}/drawn.json')); v = t['video']; M = g['miles']; prof = g['profile']; VW, VH = g['view']
    low, high = g['low_ft'] // 250 * 250, -(-(g['high_ft'] + 40) // 250) * 250
    X = lambda mi: mi / M * 1000; Y = lambda ft: (high - ft) / (high - low) * 200
    ridge = 'M' + 'L'.join(f'{X(a):.1f} {Y(b):.1f}' for a, b in prof)
    nums = dict(miles=f'{M:.2f}', climb=f'{round(g["climb_ft"], -1):,}', start=f'{g["start_ft"]:,}', end=f'{g["end_ft"]:,}')
    say = lambda s: e(s.format(**nums))
    stops = [(M if a == 'end' else a, b) for a, b in t['stops']]
    feet = lambda mi: min(prof, key=lambda p: abs(p[0] - mi))[1]
    ys = [y for y in range(0, high, 500 if high - low > 800 else 250) if y > low]
    step = .5 if M < 6 else 1 if M < 12 else 5
    xs = [i * step for i in range(int(M / step) + 1) if M - i * step > step * .2]
    ends = g['route'][0], g['route'][-1]; bar = g['units_per_mile'] / 4
    data = json.dumps(dict(profile=prof, route=g['route'], starts=v['line_starts'], runs=v['line_runs'], eases=v['line_eases']), separators=(',', ':'))
    files = f'trails/{name}/'
    back = '#hikes' if preview else '../'
    return f'''<main class="wrap" id="view-{name}">
<div class="title"><p class="back"><a href="{back}">← All hikes</a></p><h1>{e(t['name'])}</h1><p>{e(t['place'])}</p></div>

<figure class="flight" id="flight-{name}">
  <script type="application/json">{data}</script>
  <video src="{base}{named(files + v['file'])}" poster="{base}{named(files + v['poster'])}" width="1280" height="720" controls playsinline preload="metadata" aria-label="Video of the {e(t['name'])}, from the start to the {e(t['destination'].lower())}. A yellow line follows the trail."></video>
  <p class="readout"><span><b class="miles">0.00</b> mi</span><span><b class="feet">{g['start_ft']:,}</b> ft</span></p>
  <div class="climb"><p class="label">The climb</p>
    <div class="plot" data-range="{low} {high}"><svg viewBox="0 0 1000 200" preserveAspectRatio="none" role="img" aria-label="Height along the trail, from {g['start_ft']:,} feet at the start to {g['end_ft']:,} feet at the {e(t['destination'].lower())}.">
      <clipPath id="clip-{name}"><rect width="0" height="200"/></clipPath>
      {''.join(f'<path class="grid-line" d="M0 {Y(y):.1f}H1000"/>' for y in ys)}
      <path class="under" d="{ridge}V200H0Z"/>{''.join(f'<path class="cross" d="M{X(a):.1f} {Y(feet(a)):.1f}V200"/>' for a, _ in stops[1:-1])}
      <path class="outline" d="{ridge}"/><path class="ridge" d="{ridge}"/><path class="done" clip-path="url(#clip-{name})" d="{ridge}"/></svg>
      {''.join(f'<span class="y" style="top:{Y(y) / 2:.1f}%">{y:,} ft</span>' for y in ys)}<span class="dot" style="left:0;top:{Y(g['start_ft']) / 2:.1f}%"></span></div>
    <div class="ticks">{''.join(f'<span{' class="last"' if x / M > .9 else ''} style="left:{x / M * 100:.1f}%">{x:g}{" mi" if x else ""}</span>' for x in xs)}</div></div>
  <div class="map"><svg viewBox="0 0 {VW} {VH}" preserveAspectRatio="xMidYMid slice" role="img" aria-label="Map of the trail with height lines every {t['map'].get('contour_ft', 100)} feet.">
    <path class="thin" d="{g['contours']['thin']}"/><path class="bold" d="{g['contours']['bold']}"/>
    {''.join(f'<path class="{k}" d="{g["lines"][k]}"/>' for k in ('water', 'path', 'track', 'road') if k in g['lines'])}
    <polyline class="outline" points="{' '.join(f'{a},{b}' for a, b in g['route'])}"/><polyline class="way" points="{' '.join(f'{a},{b}' for a, b in g['route'])}"/><polyline class="done"/>
    {''.join(f'<text class="{l.get("kind", "")}" x="{l["x"]}" y="{l["y"]}">{e(l["text"])}</text>' for l in g['labels'])}
    <circle class="end" cx="{ends[0][0]}" cy="{ends[0][1]}" r="10"/><circle class="end" cx="{ends[1][0]}" cy="{ends[1][1]}" r="10"/><circle class="here" cx="{ends[0][0]}" cy="{ends[0][1]}" r="12"/>
    <text class="pin" x="{ends[0][0] + 22}" y="{ends[0][1] + 34}">Start</text><text class="pin" x="{ends[1][0] + 4}" y="{ends[1][1] + 50}" text-anchor="middle">{e(t['destination'])}</text>
    <path class="bar" d="M{VW - 60 - bar:.0f} 118v12h{bar:.0f}v-12"/><text x="{VW - 60 - bar / 2:.0f}" y="106" text-anchor="middle">¼ mi</text>
  </svg></div>
  <figcaption class="small">Tap or drag along the climb to move the video.{' ' + e(v['note']) if v.get('note') else ''}</figcaption>
</figure>

<dl class="facts">{''.join(f'<div><dt class="label">{e(a)}</dt><dd class="v">{say(b)}</dd><dd class="small">{say(c)}</dd></div>' for a, b, c in t['facts'])}</dl>

<section class="part"><h2>The hike</h2><div>{''.join(f'<p>{rich(p)}</p>' for p in t['about'])}
  <ol class="stops">{''.join(f'<li><button type="button" data-flight="flight-{name}" data-part="{a / M:.4f}"><span>{a:.2f} mi</span><b>{e(b)}</b></button></li>' for a, b in stops)}</ol>
  <p class="small">These distances are measured on the mapped path, like the ones in the video.</p></div></section>
<section class="part"><h2>Getting there</h2><div>{''.join(f'<p>{e(p)}</p>' for p in t['getting_there'])}{ext(t['directions'], 'Directions', ' class="btn"')}</div></section>
<section class="part"><h2>Before you go</h2><ul class="links">{''.join(f'<li>{ext(u, b)}<span class="small">{e(a)}</span></li>' for a, b, u in t['before_you_go'])}</ul></section>
<div class="credits"><p>Facts from {', '.join(f'<a href="{e(u)}" target="_blank" rel="noopener">{e(b)}</a>' for _, b, u in t['sources'])}, checked {e(t['checked'])}. The video's trees are modeled, and it doesn't show today's conditions.</p>
  <p>{' · '.join(rich(c) for c in t['credits'])}</p></div>
</main>'''

ROUTER = '''
// Preview only: one page holds every view, and the part after # picks one.
const views = [...document.querySelectorAll('main')];
const route = () => {
  const pick = views.find((v) => v.id === 'view-' + location.hash.slice(1)) || views[0];
  for (const v of views) { v.hidden = v !== pick; if (v !== pick) v.querySelector('video')?.pause(); }
  scrollTo(0, 0);
};
addEventListener('hashchange', route); route();
'''

trails = [(n, json.loads(read(f'trails/{n}/trail.json'))) for n in site['trails']]
def write(p, s):
    p = os.path.join(out, p); os.makedirs(os.path.dirname(p) or '.', exist_ok=True); open(p, 'w', encoding='utf-8').write(s)
def media(n, t):
    os.makedirs(f'{out}/{n}', exist_ok=True)
    for f in sorted({t['video']['file'], t['video']['poster'], 'card.jpg'}):
        if os.path.exists(f'{here}/trails/{n}/{f}'): shutil.copyfile(f'{here}/trails/{n}/{f}', f'{out}/{n}/{named(f"trails/{n}/{f}")}')
        else: print('missing:', f'trails/{n}/{f}')
for n, t in trails: media(n, t)
if preview: write('index.html', page('Hikes', site['description'], index(trails) + ''.join(trail(n, t, n + '/') for n, t in trails), ''))
else:
    write('index.html', page('Hikes', site['description'], index(trails), '', f'{trails[0][0]}/' + named(f'trails/{trails[0][0]}/card.jpg')))
    for n, t in trails: write(f'{n}/index.html', page(f'{t["name"]} · Hikes', f'{t["name"]}, {t["place"]}. {t["summary"]}', trail(n, t, ''), '../', f'{n}/' + named(f'trails/{n}/{t["video"]["poster"]}'), f'{n}/'))
    os.makedirs(f'{out}/assets/fonts', exist_ok=True)
    write('assets/' + named('assets/hikes.css'), fonts(lambda n: f'fonts/{n}.woff2') + read('assets/hikes.css')); write('assets/' + named('assets/hikes.js'), read('assets/hikes.js'))
    write('assets/hikes.js', read('assets/refresh.js'))   # the script's old address, which pages saved before the marked names still ask for
    for *_, n in FONTS: shutil.copyfile(f'{here}/assets/fonts/{n}.woff2', f'{out}/assets/fonts/{n}.woff2')
print('built', out, [n for n, _ in trails])
