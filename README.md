# Hikes

Trail flyovers for hikers: a list of trails, and a page per trail where the flyover, the climb and the map move together.
Plain HTML, CSS and one small script. No tracking, and nothing loads from other sites.

    python3 build.py OUT             # the site: OUT/index.html, OUT/chanterelle/index.html and their files
    python3 build.py OUT --preview   # one page with every view, for a private preview

build.py needs only Python, so the website's own build can run it.

## Add a trail
1. Make `trails/<name>/` with the route as `route.geojson`, the web video as `flyover.mp4`, a 1280x720 `poster.jpg` and a 1280x600 `card.jpg`.
2. Copy Chanterelle's `trail.json` and change the facts, links and sources. `line_starts` and `line_runs` are the second the blue line starts and how long it draws, from the video's settings (`t0` and `T`).
3. Run `python3 prepare.py <name> overture.json` once. It draws the climb and the map from USGS heights and an Overture Maps extract of the paths, roads and water nearby.
4. Add the name to `trails` in `site.json`.

## Video
The pages want an H.264 mp4 with its index at the front. This makes one from the 1080p render:

    ffmpeg -i full.mp4 -an -vf scale=1280:-2 -c:v libx264 -preset slow -crf 28 -pix_fmt yuv420p -movflags +faststart flyover.mp4

GitHub refuses files over 100 MB. Chanterelle's `flyover.mp4` is the first 28 seconds for now. The full video replaces it under the same name; then delete `note` in its `trail.json`.

## Facts
Each trail's `sources` list names the page behind each fact, and `checked` says when it was read.
Chanterelle's distance is the county's 2.4 miles each way. The mapped path measures 2.15, and the page says so.
