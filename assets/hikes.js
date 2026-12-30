// Keeps the climb chart, the map and the numbers in step with the video.
for (const flight of document.querySelectorAll('.flight')) {
  if (!flight.querySelector('video')) continue; // a preview can come before its video
  const { profile, route, starts, runs, eases: [rise, fall] } = JSON.parse(flight.querySelector('script').textContent);
  const video = flight.querySelector('video'), plot = flight.querySelector('.plot');
  const dot = plot.querySelector('.dot'), window_ = plot.querySelector('clipPath rect');
  const here = flight.querySelector('.here'), done = flight.querySelector('.map .done');
  const miles = flight.querySelector('.miles'), feet = flight.querySelector('.feet');
  const total = profile[profile.length - 1][0], [low, high] = plot.dataset.range.split(' ').map(Number);
  const stops = [...document.querySelectorAll(`[data-flight="${flight.id}"]`)];

  // The line in the video draws at a steady speed, easing in over `rise` seconds and out over `fall`.
  const area = (t) => {
    const x = Math.min(Math.max(t - starts + 0.1, 0), runs + 0.1), cruise = runs - fall + 0.1;
    if (x < rise) return x * x / (2 * rise);
    if (x < cruise) return x - rise / 2;
    const left = runs + 0.1 - x;
    return cruise - rise / 2 + fall / 2 - left * left / (2 * fall);
  };
  const whole = area(1e6);
  const partAt = (t) => area(t) / whole;
  const timeAt = (part) => {
    let a = starts, b = starts + runs;
    for (let i = 0; i < 30; i++) { const m = (a + b) / 2; if (partAt(m) < part) a = m; else b = m; }
    return b;
  };

  const show = (t) => {
    const live = t > 0.05, part = live ? partAt(t) : 0;
    const i = part * (profile.length - 1), a = Math.floor(i), b = Math.min(a + 1, profile.length - 1), f = i - a;
    const mix = (p, q) => p + (q - p) * f;
    const h = mix(profile[a][1], profile[b][1]), x = mix(route[a][0], route[b][0]), y = mix(route[a][1], route[b][1]);
    flight.classList.toggle('live', live);
    miles.textContent = (part * total).toFixed(2);
    feet.textContent = Math.round(h).toLocaleString('en-US');
    dot.style.left = part * 100 + '%';
    dot.style.top = (high - h) / (high - low) * 100 + '%';
    window_.setAttribute('width', part * 1000);
    here.setAttribute('cx', x); here.setAttribute('cy', y);
    done.setAttribute('points', live ? route.slice(0, a + 1).concat([[x, y]]).join(' ') : '');
  };
  const now = () => show(video.currentTime);
  if (video.requestVideoFrameCallback) {
    // Follow the frame on screen: on a slow phone the picture can lag behind the video's clock.
    let last = 0;
    const frame = (at, { mediaTime }) => { last = at; show(mediaTime); video.requestVideoFrameCallback(frame); };
    video.requestVideoFrameCallback(frame);
    video.addEventListener('timeupdate', () => { if (performance.now() - last > 1000) now(); }); // no frames are drawn while the video is out of view
  } else {
    const tick = () => { now(); if (!video.paused && !video.ended) requestAnimationFrame(tick); };
    video.addEventListener('play', tick);
    for (const e of ['seeked', 'timeupdate']) video.addEventListener(e, now);
  }
  for (const e of ['seeking', 'loadedmetadata']) video.addEventListener(e, now);

  // A saved page can ask for a video that has since been replaced: fetch the current page, once per video.
  video.addEventListener('error', () => {
    try {
      const key = 'refreshed ' + video.getAttribute('src');
      if (!sessionStorage.getItem(key)) { sessionStorage.setItem(key, '1'); location.reload(); }
    } catch { /* no storage: leave the page as it is */ }
  });

  const reach = () => { // a stop past the end of the video can't be jumped to
    if (isFinite(video.duration)) for (const s of stops) s.disabled = timeAt(+s.dataset.part) > video.duration;
  };
  video.addEventListener('loadedmetadata', reach);
  const jump = (part) => {
    const t = timeAt(part);
    video.currentTime = isFinite(video.duration) ? Math.min(t, video.duration - 0.05) : t;
  };
  const drag = (e) => { const r = plot.getBoundingClientRect(); jump(Math.min(Math.max((e.clientX - r.left) / r.width, 0), 1)); };
  plot.addEventListener('pointerdown', (e) => { plot.setPointerCapture(e.pointerId); drag(e); });
  plot.addEventListener('pointermove', (e) => { if (plot.hasPointerCapture(e.pointerId)) drag(e); });
  for (const s of stops) s.addEventListener('click', () => { jump(+s.dataset.part); video.scrollIntoView({ block: 'center', behavior: 'smooth' }); });
  reach(); now();
}

// A second video fetches its length once it comes near the screen: until then, browsers ignore a press on its picture.
const near = new IntersectionObserver((seen) => {
  for (const { target, isIntersecting } of seen) if (isIntersecting) { target.preload = 'metadata'; near.unobserve(target); }
}, { rootMargin: '600px' });
for (const video of document.querySelectorAll('video.second')) near.observe(video);

// Two pictures to compare: the first lies over the second, up to a line that a finger, a mouse or the arrow keys can move.
for (const box of document.querySelectorAll('.compare')) {
  const line = document.createElement('button'), { first, last } = box.dataset;
  line.type = 'button'; line.className = 'line';
  line.setAttribute('role', 'slider'); line.setAttribute('aria-label', `Compare ${first} with ${last}`);
  line.setAttribute('aria-valuemin', 0); line.setAttribute('aria-valuemax', 100);
  let at = 50;
  const put = (to) => {
    at = Math.min(Math.max(to, 0), 100);
    box.style.setProperty('--at', at + '%');
    box.classList.toggle('first-gone', at < 30); box.classList.toggle('last-gone', at > 70);
    line.setAttribute('aria-valuenow', Math.round(at));
    line.setAttribute('aria-valuetext', `${Math.round(at)}% ${first}, ${Math.round(100 - at)}% ${last}`);
  };
  const follow = (e) => { const r = box.getBoundingClientRect(); put((e.clientX - r.left) / r.width * 100); };
  box.addEventListener('pointerdown', (e) => box.setPointerCapture(e.pointerId));
  box.addEventListener('pointermove', (e) => { if (box.hasPointerCapture(e.pointerId)) follow(e); });
  box.addEventListener('click', (e) => { if (e.detail) follow(e); }); // a tap or a press; a key press on the line has no place
  line.addEventListener('keydown', (e) => {
    const to = { ArrowLeft: at - 5, ArrowDown: at - 5, ArrowRight: at + 5, ArrowUp: at + 5, Home: 0, End: 100 }[e.key];
    if (to !== undefined) { e.preventDefault(); put(to); }
  });
  box.append(line); box.classList.add('drag'); put(50);
}
