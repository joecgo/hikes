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
   For a trail in southern British Columbia, add `"heights": "canada"` to `map`: the heights then come from Natural Resources Canada (`pip install rasterio`). Another part of Canada needs another tile of the 1 m mosaic, named in prepare.py.
   `bridges` in `map` lists the two ends of each bridge, [longitude, latitude], so the climb crosses at the deck and not at the river bed.
   `labels` and `pins` in `map` place the words on the map. A pin is its offset from the point and its anchor.
4. Add the name to its section in `site.json`. The sections are the headings on the list of hikes. "All hikes" on a trail's page goes back to its own section. The cards follow the order of the list, and `cover` names the hike whose picture a shared link shows.

## Section maps
Each section in `site.json` can have a `map`, drawn above its cards: `center`, `km` (how much a phone shows from side to side) and a few `landmarks`.
A section can also have a list of `closer` maps, each of a part where hikes sit close together, with a `name`. One is drawn once two hikes or more are in it, and the first map marks its part with a box; `side` puts the box's name on one side. Its area is drawn by the same command with `closer 1`, `closer 2`... at the end.
In any of these maps, `pins` moves a hike's pin along its route (0.5 is halfway), for hikes that start side by side, and `sides` puts a name `right`, `left`, `below` or `above` its point. A hike's `map_name` is its name on these maps, one entry per line, and a landmark's name breaks at `\n`. Leave room at the edges: a phone may use a wider font.
`upcoming` lists hikes that only the private preview shows. Move them to `trails` to put them on the site.
The build places every hike of the section on it from its route, with a link to its page, so a new hike needs nothing more. It stops if a hike falls off the map.
To draw a new one, or after changing `center` or `km`: `python3 fetch_area.py W S E N area.json`, then `python3 prepare_area.py "Section name" area.json`. The box must cover twice `km` from west to east.

## Video
The site build stops if a listed trail has no `video.mp4`. The preview shows an empty box in its place.
The pages want an H.264 mp4 with its index at the front. This makes one from the 1080p render:

    ffmpeg -i full.mp4 -an -vf scale=1280:-2 -c:v libx264 -preset medium -crf 25 -pix_fmt yuv420p -movflags +faststart video.mp4

GitHub refuses files over 100 MB. At these settings 36 seconds comes to about 14 MB. An optional `"note"` in the `video` part of `trail.json` shows a line under the video.
`second_video` is optional: another video in a section of its own under The hike, such as the snow melt on Chain Lakes. It has a `title`, a `file`, a `poster`, a `label` for screen readers, and two paragraphs, `words` and `made_from`. An optional `photo` under them has a `file`, a `size`, an `alt` and a `caption`. Only its picture loads with the page. Its length follows when it comes near the screen, and the rest when someone plays it. The climb and map don't follow it. Its credits go in `credits`.
The build adds a mark to each file's name that changes with the file (`video-1a2b3c4d.mp4`), so a page saved on a phone can't play a newer video against its old timing.
Replace a video in as few commits as possible: every version stays in the history.

## Pages of their own
Each folder in `pages` becomes a page beside the hikes, at the site's top level. With `"layout": "story"` in its `page.json` it is a page to find and share: a video on top, a few numbers, then parts with words, a video, a photo or two pictures to compare with a line to drag. `share` is the picture that a shared link shows, 1200x630. A trail's `second_video` can link to it with `"link": [words, folder]`. `"stand_in"` on a video or picture marks one that is still to be replaced: the preview says so, and the site build stops.

## Facts
In `about`, `credits` and `summary_credit`, `[words](https://address)` makes a link.
`"loop": true` gives the trail's map one pin for the start and the end.
`needs` is optional: any of `snowshoes`, `ticket`, `gondola` and `pass` (a parking pass at the lot where the hike starts; paid parking by the hour is not one), for a trail that can't be walked without them. Each puts an icon beside the trail's name, and a key above the cards shows the icons in use. The drawings are in `build.py`.
`winter` is optional: a list of [heading, words] pairs that makes an "In winter" section. `winter_title` can change its name, for instance to "Right now".
Every note about a closure or status needs the date its source was last opened, as one more item at the end: `[heading, words, "December 29, 2026"]` in `winter`, a fourth item in `facts`, or `[words, date]` in place of a paragraph in `about`. The page then shows "Checked December 29, 2026" right under it. Put today's date only after opening the source again and correcting the words. A date that the source gives itself goes in the words, like "BC Parks reported on November 16, 2026". A rule that holds every year (winter tires, a gate that shuts each November) takes `"standing rule"` instead and shows no date. `build.py` stops when a note about a closure or status, or any note under "Right now", has neither.
`summary_credit` is optional: a line under the list of trails that credits the words on the trail's card.
Each trail's `sources` list names the page behind each fact, and `checked` says when it was read.
Chanterelle's distance is the county's 2.4 miles each way. The mapped path measures 2.15, and the page says so.
