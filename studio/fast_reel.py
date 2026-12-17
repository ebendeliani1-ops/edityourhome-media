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
fx: list of effects per segment: "flash" (white flash in), "whip" (zoom-blur out),
"shake" (punch shake), "sparkle" (golden glints), "leak" (warm light leak).
Text appears word by word (word_step s). end.sparkle: glints on the end card. halo: ivory glow behind ink text.
sparklers: [[x, y, scale], ...] burning sparkler bursts drawn behind the text; sticks: true adds
sparkler sticks running to the bottom edge; card "bg": "taupe" = warm beige backdrop.
Top-level "snow": true = soft falling snow over every shot (continuous across cuts), under the text.
  ],
  "end": {"line1": "Curated pieces", "line2": "for festive tables", "dur": 2.2}
}
box is the source-pixel crop (should be ~9:16); zoom = [start, end] scale,
with a quick ease-out punch over the first 0.25 s.
"""
import json, math, os, random, subprocess, sys, tempfile
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageFilter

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


def draw_words(d, text, cy, size, fill, upto=None):
    """Draw a line centred; only the first `upto` words (layout fixed to the full line)."""
    fg, fl = ImageFont.truetype(GEO, size), ImageFont.truetype(LAT, int(size * 1.25))
    words = text.split(' ')
    fonts = [fg if any(is_geo(c) for c in w) else fl for w in words]
    sp = d.textlength(' ', font=fl)
    total = sum(d.textlength(w, font=f) for w, f in zip(words, fonts)) + sp * (len(words) - 1)
    x = (W - total) / 2
    for k, (w, f) in enumerate(zip(words, fonts)):
        if upto is None or k < upto:
            d.text((x, cy), w, font=f, fill=fill, anchor='ls')
        x += d.textlength(w, font=f) + sp


def text_layer(lines, color, shadow, size=84, cy=1120, upto=None, shcol=(30, 22, 14, 210)):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    lh = int(size * 1.35)
    y0 = cy - lh * (len(lines) - 1) / 2

    def per_line(fn):
        left = upto
        for i, ln in enumerate(lines):
            n = len(ln.split(' '))
            fn(i, ln, None if left is None else max(0, min(n, left)))
            if left is not None:
                left -= n
    if shadow:
        sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ds = ImageDraw.Draw(sh)
        per_line(lambda i, ln, u: draw_words(ds, ln, y0 + i * lh + 4, size, shcol, u))
        img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(img)
    per_line(lambda i, ln, u: draw_words(d, ln, y0 + i * lh, size, color, u))
    return img


def ease(t):
    return 1 - (1 - t) ** 3


# ---------- effects ----------
RNG = random.Random(17)


def sparkle_field(n=38):
    return [dict(x=RNG.uniform(0, W), y=RNG.uniform(0, H), r=RNG.uniform(3, 9),
                 vy=RNG.uniform(-70, -25), vx=RNG.uniform(-12, 12), ph=RNG.uniform(0, 6.28),
                 f=RNG.uniform(2.5, 5.5)) for _ in range(n)]


def sparkles(fr, field, t, strength=1.0):
    lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for s in field:
        a = (0.5 + 0.5 * math.sin(s['ph'] + t * s['f'])) ** 2 * strength
        if a < 0.05:
            continue
        x = (s['x'] + s['vx'] * t) % W
        y = (s['y'] + s['vy'] * t) % H
        r = s['r']
        col = (255, 226, 160, int(200 * a))
        d.ellipse((x - r, y - r, x + r, y + r), fill=col)
        L = r * 3.2  # four-point star glint
        d.line((x - L, y, x + L, y), fill=(255, 240, 205, int(170 * a)), width=2)
        d.line((x, y - L, x, y + L), fill=(255, 240, 205, int(170 * a)), width=2)
    glow = lay.filter(ImageFilter.GaussianBlur(6))
    out = fr.convert('RGBA')
    out.alpha_composite(glow)
    out.alpha_composite(lay)
    return out.convert('RGB')


def taupe_bg():
    """Warm beige-taupe backdrop with soft darker bokeh, like a sparkler photo."""
    g = Image.linear_gradient('L').resize((W, H))
    top, bot = (206, 192, 174), (160, 144, 126)
    bg = Image.composite(Image.new('RGB', (W, H), bot), Image.new('RGB', (W, H), top), g)
    sh = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(sh)
    for (x, y, r) in [(80, 500, 260), (200, 900, 200), (60, 1300, 240), (980, 1650, 220)]:
        d.ellipse((x - r, y - r, x + r, y + r), fill=90)
    sh = sh.filter(ImageFilter.GaussianBlur(90))
    return Image.composite(Image.new('RGB', (W, H), (96, 82, 68)), bg, sh)


def sparkler_layer(rng, scale):
    """One frame of a burning sparkler on black (for screen blending): tapered gold streaks
    that brighten toward the tip, star bursts, white-hot core and bloom."""
    R = int(330 * scale)
    S = 2 * R
    lay = Image.new('RGB', (S, S), (0, 0, 0))
    d = ImageDraw.Draw(lay)
    c = R
    for _ in range(int(90 + 110 * scale)):
        a = rng.uniform(0, 2 * math.pi)
        r1 = R * (0.08 + 0.92 * rng.random() ** 1.5)
        r0 = r1 * rng.uniform(0.05, 0.5)
        ca, sa = math.cos(a), math.sin(a)
        w = rng.choice([1, 2, 2, 3])
        for k, col in enumerate([(70, 38, 10), (150, 92, 34), (235, 170, 90), (255, 236, 190)]):
            q0 = r0 + (r1 - r0) * k / 4
            q1 = r0 + (r1 - r0) * (k + 1) / 4
            d.line([(c + ca * q0, c + sa * q0), (c + ca * q1, c + sa * q1)], fill=col, width=w)
        if rng.random() < 0.4:  # star burst at the tip
            p1 = (c + ca * r1, c + sa * r1)
            L = R * rng.uniform(0.03, 0.1)
            for _ in range(rng.randint(4, 8)):
                b = rng.uniform(0, 2 * math.pi)
                d.line([p1, (p1[0] + math.cos(b) * L, p1[1] + math.sin(b) * L)], fill=(255, 226, 170), width=1)
            d.ellipse((p1[0] - 2, p1[1] - 2, p1[0] + 2, p1[1] + 2), fill=(255, 250, 235))
    cr = R * 0.06
    d.ellipse((c - cr, c - cr, c + cr, c + cr), fill=(255, 255, 248))
    bloom = lay.filter(ImageFilter.GaussianBlur(max(4, R * 0.035)))
    wide = lay.filter(ImageFilter.GaussianBlur(max(10, R * 0.12)))
    out = ImageChops.add(lay, bloom)
    out = ImageChops.add(out, wide.point(lambda v: min(255, v * 3)))
    return out


_HALO = {}


def halo(R):
    if R not in _HALO:
        h = Image.new('RGBA', (2 * R, 2 * R), (0, 0, 0, 0))
        ImageDraw.Draw(h).ellipse((R * 0.55, R * 0.55, R * 1.45, R * 1.45), fill=(255, 200, 120, 120))
        _HALO[R] = h.filter(ImageFilter.GaussianBlur(R * 0.18))
    return _HALO[R]


def draw_sparklers(fr, specs, rng, t, sticks=False):
    fade = min(1, t / 0.15)
    for (x, y, sc) in specs:
        R = int(330 * sc)
        if sticks:
            d = ImageDraw.Draw(fr)
            for dx in (-0.55, 0.0, 0.5):
                d.line([(x, y), (x + dx * (H - y) * 0.6, H + 10)], fill=(112, 106, 100), width=max(4, int(9 * sc)))
        hl = halo(R)
        k = fade * rng.uniform(0.75, 1.0)
        a = hl.getchannel('A').point(lambda v: int(v * k))
        fr.paste(hl.convert('RGB'), (int(x - R), int(y - R)), a)
        L = sparkler_layer(rng, sc)
        if fade < 1:
            L = L.point(lambda v: int(v * fade))
        x0, y0 = int(x - R), int(y - R)
        bx0, by0 = max(0, x0), max(0, y0)
        bx1, by1 = min(W, x0 + 2 * R), min(H, y0 + 2 * R)
        if bx1 <= bx0 or by1 <= by0:
            continue
        reg = fr.crop((bx0, by0, bx1, by1))
        ls = L.crop((bx0 - x0, by0 - y0, bx1 - x0, by1 - y0))
        fr.paste(ImageChops.screen(reg, ls), (bx0, by0))
    return fr



def snow_field(n=150, seed=7):
    r = random.Random(seed)
    out = []
    for _ in range(n):
        d = r.random() ** 1.8          # depth: most flakes far/small, few near/big
        rad = 2 + d * 10
        out.append(dict(x=r.uniform(0, W), y=r.uniform(-H, H), r=rad, vy=45 + rad * 16,
                        amp=r.uniform(8, 34), f=r.uniform(0.4, 1.1), ph=r.uniform(0, 6.28),
                        a=r.uniform(0.7, 1.0), near=rad > 8))
    return out


def snow(fr, field, t, strength=1.0):
    """Soft falling snow; a faint warm shadow ring keeps flakes visible on light walls."""
    far = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    near = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    shad = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    df, dn, ds = ImageDraw.Draw(far), ImageDraw.Draw(near), ImageDraw.Draw(shad)
    for f in field:
        y = (f['y'] + f['vy'] * t) % (H + 60) - 30
        x = (f['x'] + math.sin(f['ph'] + t * f['f'] * 2 * math.pi * 0.5) * f['amp']) % W
        r = f['r']
        a = int(235 * f['a'] * strength)
        (dn if f['near'] else df).ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, a))
        ds.ellipse((x - r * 1.25, y - r * 1.25, x + r * 1.25, y + r * 1.25), fill=(90, 80, 70, int(34 * strength)))
    out = fr.convert('RGBA')
    out.alpha_composite(shad.filter(ImageFilter.GaussianBlur(5)))
    out.alpha_composite(far.filter(ImageFilter.GaussianBlur(0.8)))
    out.alpha_composite(near.filter(ImageFilter.GaussianBlur(3.5)))
    return out.convert('RGB')


def zoom_blur(fr, amount):
    """Radial zoom blur: average of progressively enlarged copies."""
    acc = fr
    steps = 5
    for k in range(1, steps + 1):
        s = 1 + amount * k / steps
        bw, bh = W / s, H / s
        z = fr.resize((W, H), Image.BILINEAR, box=((W - bw) / 2, (H - bh) / 2, (W + bw) / 2, (H + bh) / 2))
        acc = Image.blend(acc, z, 1 / (k + 1))
    return acc


def light_leak(fr, a):
    lay = Image.new('RGB', (W, H), (255, 214, 150))
    m = Image.radial_gradient('L').resize((W * 2, H * 2)).crop((W // 2, 0, W // 2 + W, H))
    m = m.point(lambda v: int((255 - v) * a))
    return Image.composite(lay, fr, m)


def frames_for(seg, tmp, t0=0.0, snowf=None):
    n = int(round(seg['dur'] * FPS))
    ink = seg.get('ink', False) or (seg.get('card', False) and seg.get('bg') != 'taupe')
    if seg.get('card'):
        base = taupe_bg() if seg.get('bg') == 'taupe' else Image.new('RGB', (W, H), mr.IVORY)
        src = None
        cy = seg.get('cy', 900)
    else:
        src = Image.open(os.path.join(ROOT, seg['src'])).convert('RGB')
        cy = seg.get('cy', 1120)
    lines = seg.get('text') or []
    nwords = sum(len(l.split(' ')) for l in lines)
    wstep = seg.get('word_step', 0.09)
    layers = {}
    def layer_for(k):
        if k not in layers:
            halo = seg.get('halo', False)
            layers[k] = text_layer(lines, mr.INK if ink else mr.TEXT, (not ink) or halo, size=seg.get('size', 88), cy=cy,
                                   upto=k, shcol=(248, 243, 234, 255) if halo else (30, 22, 14, 210))
        return layers[k]
    fx = seg.get('fx', [])
    field = sparkle_field() if 'sparkle' in fx else None
    z0, z1 = seg.get('zoom', [1.0, 1.1])
    shake = 'shake' in fx
    srng = random.Random(hash(str(seg.get('src', 'card'))) & 0xffff)
    for i in range(n):
        t = i / FPS
        if src is not None:
            x0, y0, x1, y1 = seg['box']
            p = ease(min(t / 0.25, 1))
            z = z0 + (z1 - z0) * (0.6 * p + 0.4 * t / seg['dur'])
            cx, ccy = (x0 + x1) / 2, (y0 + y1) / 2
            bw, bh = (x1 - x0) / z, (y1 - y0) / z
            if shake and t < 0.35:
                k = (1 - t / 0.35) * bw * 0.012
                cx += math.sin(t * 90) * k
                ccy += math.cos(t * 70) * k
            cx = min(max(cx, bw / 2), src.width - bw / 2)
            ccy = min(max(ccy, bh / 2), src.height - bh / 2)
            fr = src.resize((W, H), Image.LANCZOS, box=(cx - bw / 2, ccy - bh / 2, cx + bw / 2, ccy + bh / 2))
        else:
            fr = base.copy()
        if seg.get('sparklers'):
            fr = draw_sparklers(fr, seg['sparklers'], srng, t, seg.get('sticks', False))
        if snowf is not None:
            fr = snow(fr, snowf, t0 + t)
        if field is not None:
            fr = sparkles(fr, field, t, min(1, t / 0.3))
        if lines:
            tt = t - 0.08
            k = 0 if tt < 0 else min(nwords, 1 + int(tt / wstep))
            if k > 0:
                L = layer_for(k)
                # whole-block pop on first appearance
                pk = ease(min(tt / 0.18, 1))
                s = 0.9 + 0.1 * pk
                if s < 1:
                    L = L.resize((int(W * s), int(H * s)), Image.BILINEAR)
                fr = fr.convert('RGBA')
                fr.alpha_composite(L, ((W - L.width) // 2, (H - L.height) // 2))
                fr = fr.convert('RGB')
        # transition in: white flash + warm light leak
        if 'flash' in fx and i < 5:
            fr = Image.blend(fr, Image.new('RGB', (W, H), (255, 250, 240)), 0.7 * (1 - i / 5))
        if 'leak' in fx:
            a = 0.35 * max(0, 1 - abs(t - seg['dur'] * 0.35) / (seg['dur'] * 0.35))
            if a > 0.02:
                fr = light_leak(fr, a)
        # transition out: zoom blur on the last 4 frames
        if 'whip' in fx and i >= n - 4:
            fr = zoom_blur(fr, 0.06 * (i - (n - 5)))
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
    total = sum(s['dur'] for s in spec['segments']) + edur
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                          '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-vf', mr.GRADE + f",fade=out:st={total - 0.5:.2f}:d=0.5",
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p',
                          '-movflags', '+faststart', final], stdin=subprocess.PIPE)
    snowf = snow_field() if spec.get('snow') else None
    t0 = 0.0
    for seg in spec['segments']:
        for fr in frames_for(seg, tmp, t0, snowf):
            p.stdin.write(fr.tobytes())
        t0 += round(seg['dur'] * FPS) / FPS
    last = fr
    field = sparkle_field(26) if e.get('sparkle') else None
    for i in range(int(edur * FPS)):
        a = min(i / (0.3 * FPS), 1)
        f = Image.blend(last, endimg, a)
        if field is not None:
            f = sparkles(f, field, i / FPS, 0.6 * a)
        if snowf is not None:
            f = snow(f, snowf, t0 + i / FPS, 1 - 0.5 * a)
        p.stdin.write(f.tobytes())
    p.stdin.close(); p.wait()
    cov = spec.get('cover_t', 2.0)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(cov), '-i', final, '-frames:v', '1',
                    '-q:v', '3', final.replace('.mp4', '-cover.jpg')], check=True)
    print(final)


if __name__ == '__main__':
    build(sys.argv[1])
