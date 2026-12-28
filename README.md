# Hikes

Trail videos for hikers: a list of trails, and a page per trail where the video, the climb and the map move together.
Plain HTML, CSS and one small script. No tracking, and nothing loads from other sites.

    python3 build.py OUT             # the site: OUT/index.html, OUT/chanterelle/index.html and their files
    python3 build.py OUT --preview   # one page with every view, for a private preview

build.py needs only Python, so the website's own build can run it.

## Add a trail
1. Make `trails/<name>/` with the route as `route.geojson`, the web video as `video.mp4`, a 1280x720 `poster.jpg` and a 1280x600 `card.jpg`.
2. Copy Chanterelle's `trail.json` and change the facts, links and sources. `line_starts` and `line_runs` are the second the line starts and how long it draws, from the video's settings (`t0` and `T`), and `line_eases` is how long it takes to speed up and slow down. Check them against the distance shown in the video.
3. Run `python3 prepare.py <name> overture.json` once. It draws the climb and the map from USGS heights and an Overture Maps extract of the paths, roads and water nearby.
4. Add the name to `trails` in `site.json`.

## Video
The pages want an H.264 mp4 with its index at the front. This makes one from the 1080p render:

    ffmpeg -i full.mp4 -an -vf scale=1280:-2 -c:v libx264 -preset medium -crf 25 -pix_fmt yuv420p -movflags +faststart video.mp4

GitHub refuses files over 100 MB. At these settings 36 seconds comes to about 14 MB. An optional `"note"` in the `video` part of `trail.json` shows a line under the video.
The build adds a mark to each file's name that changes with the file (`video-1a2b3c4d.mp4`), so a page saved on a phone can't play a newer video against its old timing.
Replace a video in as few commits as possible: every version stays in the history.

## Facts
In `about`, `credits` and `summary_credit`, `[words](https://address)` makes a link.
`summary_credit` is optional: a line under the list of trails that credits the words on the trail's card.
Each trail's `sources` list names the page behind each fact, and `checked` says when it was read.
Chanterelle's distance is the county's 2.4 miles each way. The mapped path measures 2.15, and the page says so.
