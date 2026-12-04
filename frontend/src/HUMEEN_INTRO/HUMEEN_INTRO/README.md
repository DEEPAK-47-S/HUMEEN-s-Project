# HUMEEN — Logo Reveal Intro

## What's in this folder
- `Humeen_Intro_4K.mp4` — 3840×2160, 60fps, H.264/yuv420p, 4.000s, no audio. Master file.
- `Humeen_Intro_Web_1080p.mp4` — 1920×1080, 60fps, same codec. Lighter file for the website.
- `Humeen_Intro_Poster.png` — last frame of the animation, full logo on the solid blue
  background. Use it as the `poster` image for the `<video>` tag and as a splash image.
- `source/render.py` — the animation itself. It is a plain Python/Pillow script (no browser,
  no After Effects project) that composites four transparent PNG layers with keyframed
  scale, position and wipe-reveal masks, frame by frame, then hands the frames to ffmpeg.
- `source/assets/` — the four layers cut from your original logo (`original_logo.png` is
  your upload, kept for reference) plus `circle.png`, `main_symbol.png`, `wordmark.png`,
  `green_dot.png`. These are pixel-accurate crops of your real logo — nothing was
  redrawn or regenerated.

## How the 4 seconds are built
| Time | What happens |
|---|---|
| 0.00–0.40s | Solid `#0002D5` blue, nothing on screen |
| 0.40–0.95s | The abstract symbol wipes in from bottom to top with a slight upward slide + scale |
| 1.00–1.30s | The small circle pops in with a soft overshoot |
| 1.60–2.45s | "Humeen" wipes left to right |
| 2.45–2.70s | The lime-green dot pops in last |
| 2.70–3.40s | The whole mark gives one very slight scale "settle" (1.02 → 1.00) |
| 3.40–4.00s | Hold on the finished logo — this frame is the poster image |

Background stays exactly `#0002D5` for all 240 frames (checked programmatically, not just
by eye). No particles, gradients, smoke or lens flares anywhere in the file.

## Re-rendering or tweaking
Requires Python 3 with `pillow`, `numpy`, and `ffmpeg` on PATH.

```bash
cd source
# 1080p / 60fps
python3 render.py --W 1920 --H 1080 --fps 60 --duration 4.0 --out frames_1080
ffmpeg -y -framerate 60 -i frames_1080/frame_%05d.png -c:v libx264 -preset slow -crf 18 \
  -pix_fmt yuv420p -r 60 Humeen_Intro_Web_1080p.mp4

# 4K / 60fps
python3 render.py --W 3840 --H 2160 --fps 60 --duration 4.0 --out frames_4k
ffmpeg -y -framerate 60 -i frames_4k/frame_%05d.png -c:v libx264 -preset slow -crf 16 \
  -pix_fmt yuv420p -r 60 Humeen_Intro_4K.mp4
```

All the timing/easing numbers (when each element starts, how much overshoot, feather
width on the wipes, how big the logo is on screen) are plain constants near the top of
`render.py` — change a number, re-run, no need to touch anything else.

## Adding it as your website intro
Two common patterns — pick the one that fits your site.

**A — plays once on first load, then reveals the site:**
```html
<div id="intro" style="position:fixed;inset:0;z-index:9999;background:#0002D5;">
  <video autoplay muted playsinline
         poster="Humeen_Intro_Poster.png"
         onended="document.getElementById('intro').style.display='none'"
         style="width:100%;height:100%;object-fit:cover;">
    <source src="Humeen_Intro_Web_1080p.mp4" type="video/mp4">
  </video>
</div>
```
`muted` + `playsinline` are required for autoplay to work on mobile browsers. The
`onended` handler removes the overlay the instant the 4 seconds finish, revealing your
real homepage underneath — no flash or gap because the overlay's own background is the
same blue as the video's last frame.

**B — a small looping/hero version instead of a full-screen gate:** just drop the same
`<video>` tag inline wherever you want it, without the fixed overlay wrapper, and add
`loop` if you want it to repeat.

Use the 1080p file for the website (smaller, loads fast); keep the 4K master for anything
printed, pitch decks, or a future higher-res need.
