#!/usr/bin/env python3
"""EDIT your home — fast TikTok-style Reel maker (hard cuts, punch-in zooms,
big pop-up text, Georgian + English text).

Usage:  python3 studio/fast_reel.py studio/specs/<spec>.json   (from repo root)

spec.json:
{
  "out": "posts/drafts/<date>-reel-<name>/edit-reel-<name>.mp4",
  "segments": [
    {"card": true, "dur": 1.6, "text": ["line 1", "line 2"]},          # ivory text card
    {"src": "library/photos/x.jpg", "box": [x0, y0, x1, y1], "dur": 1.1,
     "zoom": [1.0, 1.12], "text": ["line"], "cy": 420, "ink": true}   # photo crop (9:16 box)
cy = text centre height (px of 1920); ink = dark text without shadow for light backgrounds.
  ],
  "end": {"line1": "Curated pieces", "line2": "for festive tables", "dur": 2.2}
}
box is the source-pixel crop (should be ~9:16); zoom = [start, end] scale,
with a quick ease-out punch over the first 0.25 s.
"""
import json, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_reel as mr  # reuse end card + colours

ROOT, W, H, FPS = mr.ROOT, mr.W, mr.H, 30
GEO = os.path.join(mr.FONTS, 'NotoSerifGeorgian-600.ttf')
LAT = os.path.join(mr.FONTS, 'Cormorant-600-normal.ttf')


def is_geo(ch):
    return '\u10a0' <= ch <= '\u10ff' or '\u1c90' <= ch <= '\u1cbf'


def runs(text):
    out = []
    for ch in text:
        k = is_geo(ch) or ch == ' '
        if out and (out[-1][0] == k or ch == ' '):
            out[-1][1] += ch
        else:
            out.append([k, ch])
    return out


def draw_line(d, text, cy, size, fill):
    fg, fl = ImageFont.truetype(GEO, size), ImageFont.truetype(LAT, int(size * 1.25))
    parts = [(t, fg if g else fl) for g, t in runs(text)]
    total = sum(d.textlength(t, font=f) for t, f in parts)
    x = (W - total) / 2
    for t, f in parts:
        d.text((x, cy), t, font=f, fill=fill, anchor='ls')
        x += d.textlength(t, font=f)


def text_layer(lines, color, shadow, size=84, cy=1120):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    lh = int(size * 1.35)
    y0 = cy - lh * (len(lines) - 1) / 2
    if shadow:
        sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ds = ImageDraw.Draw(sh)
        for i, ln in enumerate(lines):
            draw_line(ds, ln, y0 + i * lh + 4, size, (30, 22, 14, 200))
        img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(img)
    for i, ln in enumerate(lines):
        draw_line(d, ln, y0 + i * lh, size, color)
    return img


def ease(t):
    return 1 - (1 - t) ** 3


def frames_for(seg, tmp):
    n = int(round(seg['dur'] * FPS))
    if seg.get('card'):
        base = Image.new('RGB', (W, H), mr.IVORY)
        layer = text_layer(seg['text'], mr.INK, False, size=seg.get('size', 80), cy=900)
        src = None
    else:
        src = Image.open(os.path.join(ROOT, seg['src'])).convert('RGB')
        ink = seg.get('ink', False)
        layer = (text_layer(seg['text'], mr.INK if ink else mr.TEXT, not ink, size=seg.get('size', 88),
                            cy=seg.get('cy', 1120)) if seg.get('text') else None)
    z0, z1 = seg.get('zoom', [1.0, 1.1])
    for i in range(n):
        t = i / FPS
        if src is not None:
            x0, y0, x1, y1 = seg['box']
            p = ease(min(t / 0.25, 1))
            z = z0 + (z1 - z0) * (0.6 * p + 0.4 * t / seg['dur'])
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            bw, bh = (x1 - x0) / z, (y1 - y0) / z
            fr = src.resize((W, H), Image.LANCZOS, box=(cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2))
        else:
            fr = base.copy()
        if layer is not None:
            k = ease(min(max((t - 0.05) / 0.18, 0), 1))
            s = 0.86 + 0.14 * k
            lw, lh = int(W * s), int(H * s)
            L = layer.resize((lw, lh), Image.BILINEAR) if s < 1 else layer
            if k < 1:
                a = L.getchannel('A').point(lambda v: int(v * k))
                L.putalpha(a)
            fr = fr.convert('RGBA')
            fr.alpha_composite(L, ((W - lw) // 2, (H - lh) // 2))
            fr = fr.convert('RGB')
        yield fr


def build(spec_path):
    spec = json.load(open(spec_path))
    tmp = tempfile.mkdtemp()
    final = os.path.join(ROOT, spec['out'])
    os.makedirs(os.path.dirname(final), exist_ok=True)
    e = spec.get('end', {})
    ep = os.path.join(tmp, 'end.png')
    mr.end_png(e.get('line1', 'Curated pieces'), e.get('line2', 'for a cozy home'), ep)
    endimg = Image.open(ep).convert('RGB')
    edur = e.get('dur', 2.2)
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                          '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-vf', mr.GRADE + f",fade=out:st={sum(s['dur'] for s in spec['segments']) + edur - 0.5:.2f}:d=0.5",
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p',
                          '-movflags', '+faststart', final], stdin=subprocess.PIPE)
    for seg in spec['segments']:
        for fr in frames_for(seg, tmp):
            p.stdin.write(fr.tobytes())
    # end card: soft 0.3 s fade from last frame
    last = fr
    for i in range(int(edur * FPS)):
        a = min(i / (0.3 * FPS), 1)
        p.stdin.write(Image.blend(last, endimg, a).tobytes())
    p.stdin.close(); p.wait()
    cov = spec.get('cover_t', 2.0)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(cov), '-i', final, '-frames:v', '1',
                    '-q:v', '3', final.replace('.mp4', '-cover.jpg')], check=True)
    print(final)


if __name__ == '__main__':
    build(sys.argv[1])
