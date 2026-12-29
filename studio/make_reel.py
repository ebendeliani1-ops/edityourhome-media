#!/usr/bin/env python3
"""EDIT your home — Reel maker.

Usage:  python3 studio/make_reel.py spec.json
Run from the repo root. Needs ffmpeg and Pillow.

spec.json:
{
  "out": "posts/drafts/2026-12-12-reel/edit-reel.mp4",
  "clip_dur": 2.8,                  # default seconds per clip
  "clips": [
    {"src": "library/videos/berries/berries-v1.mp4", "start": 1.0,
     "dur": 2.8, "x": 0.5, "text": ["Winter,", "in silver."]},
    {"src": "library/photos/pearls/pearls-2.jpg", "x": 0.4, "zoom": "in"}
  ],
  "end": {"line1": "Curated pieces", "line2": "for a cozy home"}
}
Clip keys: src (video or jpg), start (video seconds), dur, x (0..1 horizontal
centre of the vertical crop), xf (optional top-level: crossfade seconds, default 0.45). cut_top (0..1, cut this share from the top
before cropping; use the value from library.json), zoom ("in"/"out"/null), speed (videos only, e.g. 0.5 = half-speed slow motion with frame interpolation),
text (1–2 short lines shown over the clip, or null).
"""
import json, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, 'studio', 'fonts')
W, H = 1080, 1920
IVORY = (244, 238, 227)
INK = (42, 38, 34)
TAUPE = (140, 129, 116)
TEXT = (251, 246, 236)
GRADE = ("eq=brightness=0.02:contrast=0.97:saturation=0.88:gamma=1.02,"
         "colorbalance=rs=0.02:bs=-0.03:rm=0.02:bm=-0.02")
XF = 0.45  # crossfade seconds


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, f'Cormorant-{name}.ttf'), size)


def is_ka(t):
    return any('\u10a0' <= ch <= '\u10ff' or '\u1c90' <= ch <= '\u1cbf' for ch in t)


def ka_font(size, weight=500):
    return ImageFont.truetype(os.path.join(FONTS, f'NotoSerifGeorgian-{weight}.ttf'), size)


def spaced(draw, text, y, f, fill, spacing):
    widths = [draw.textlength(c, font=f) for c in text]
    total = sum(widths) + spacing * (len(text) - 1)
    x = (W - total) / 2
    for c, w in zip(text, widths):
        draw.text((x, y), c, font=f, fill=fill)
        x += w + spacing


def text_png(lines, path):
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    # soft warm gradient at the bottom so ivory text reads on light shots
    grad = Image.new('L', (1, 820))
    for y in range(820):
        grad.putpixel((0, y), int(195 * (y / 819) ** 1.2))
    shade = Image.new('RGBA', (W, 820), (52, 38, 26, 0))
    shade.putalpha(grad.resize((W, 820)))
    img.alpha_composite(shade, (0, H - 820))
    d = ImageDraw.Draw(img)
    y = H - 300 - 95 * len(lines)
    for ln in lines:
        # Georgian fonts have no Latin/digits: Georgian lines use Noto Serif Georgian
        f = ka_font(70) if is_ka(ln) else font("400-italic", 96)
        w = d.textlength(ln, font=f)
        # faint shadow
        d.text(((W - w) / 2 + 2, y + 3), ln, font=f, fill=(40, 30, 20, 110))
        d.text(((W - w) / 2, y), ln, font=f, fill=TEXT)
        y += 95
    spaced(d, 'EDIT your home', y + 30, font('600-normal', 24), TEXT, 10)
    img.save(path)


def end_png(line1, line2, path, cta='MESSAGE US TO ORDER'):
    img = Image.new('RGB', (W, H), IVORY)
    d = ImageDraw.Draw(img)
    f1 = font('600-normal', 150)
    w = d.textlength('EDIT', font=f1)
    d.text(((W - w) / 2, 640), 'EDIT', font=f1, fill=INK)
    f2 = font('500-normal', 70)
    w = d.textlength('your home', font=f2)
    d.text(((W - w) / 2, 810), 'your home', font=f2, fill=INK)
    d.line([(W / 2 - 45, 960), (W / 2 + 45, 960)], fill=TAUPE, width=2)
    for i, ln in enumerate([line1, line2]):
        if ln:
            f3 = ka_font(50) if is_ka(ln) else font('400-italic', 62)
            w = d.textlength(ln, font=f3)
            d.text(((W - w) / 2, 1020 + i * 74), ln, font=f3, fill=INK)
    if is_ka(cta):
        f4 = ka_font(34, 600)
        w = d.textlength(cta, font=f4)
        d.text(((W - w) / 2, 1250), cta, font=f4, fill=TAUPE)
    else:
        spaced(d, cta, 1250, font('600-normal', 24), TAUPE, 9)
    img.save(path)


def is_video(p):
    return p.lower().endswith(('.mp4', '.mov'))


def probe(p):
    out = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0',
                                   '-show_entries', 'stream=width,height', '-of', 'csv=p=0', p]).decode()
    w, h = out.strip().split('\n')[0].split(',')[:2]
    return int(w), int(h)


def crop_filter(sw, sh, x, cut_top):
    top = int(sh * cut_top) // 2 * 2
    ah = sh - top
    cw = min(sw, int(ah * 9 / 16)) // 2 * 2
    ch = int(cw * 16 / 9) // 2 * 2
    ch = min(ch, ah)
    cx = int((sw - cw) * x) // 2 * 2
    return f"crop={cw}:{ch}:{cx}:{top},scale={W}:{H}"


def build(spec_path):
    global XF
    spec = json.load(open(spec_path))
    XF = spec.get('xf', XF)
    tmp = tempfile.mkdtemp()
    D = spec.get('clip_dur', 2.8)
    parts, durs = [], []
    for i, c in enumerate(spec['clips']):
        src = os.path.join(ROOT, c['src'])
        d = c.get('dur', D)
        sw, sh = probe(src) if is_video(src) else Image.open(src).size
        base = crop_filter(sw, sh, c.get('x', 0.5), c.get('cut_top', 0))
        z = c.get('zoom', 'in' if not is_video(src) else None)
        if z:
            e = f"1+0.06*t/{d}" if z == 'in' else f"1.06-0.06*t/{d}"
            base += (f",scale=w='trunc({W}*({e})/2)*2':h='trunc({H}*({e})/2)*2':eval=frame,"
                     f"crop={W}:{H}")
        inputs = (['-ss', str(c.get('start', 0)), '-i', src] if is_video(src)
                  else ['-loop', '1', '-t', str(d), '-i', src])
        sp = c.get('speed', 1) if is_video(src) else 1
        slow = (f"setpts=(PTS-STARTPTS)/{sp},trim=duration={d + 0.2},minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1,"
                if sp != 1 else "")
        fc = f"[0:v]{base},setsar=1,{slow}{GRADE},fps=30,trim=duration={d},setpts=PTS-STARTPTS[b]"
        if c.get('text'):
            tp = os.path.join(tmp, f't{i}.png')
            text_png(c['text'], tp)
            inputs += ['-loop', '1', '-t', str(d), '-i', tp]
            fc += ";[1:v]format=rgba,fade=in:st=0.3:d=0.7:alpha=1[t];[b][t]overlay=0:0,format=yuv420p"
        else:
            fc += ";[b]format=yuv420p"
        out = os.path.join(tmp, f's{i}.mp4')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *inputs, '-filter_complex', fc,
                        '-an', '-t', str(d), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', out],
                       check=True)
        parts.append(out); durs.append(d)
    e = spec.get('end', {})
    ep = os.path.join(tmp, 'end.png')
    end_png(e.get('line1', 'Curated pieces'), e.get('line2', 'for a cozy home'), ep,
            e.get('cta', 'MESSAGE US TO ORDER'))
    out = os.path.join(tmp, 'end.mp4')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-loop', '1', '-t', '2.8', '-i', ep,
                    '-vf', 'fps=30,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast',
                    '-crf', '18', out], check=True)
    parts.append(out); durs.append(2.8)
    ins = []
    for p in parts:
        ins += ['-i', p]
    fc, prev, off = '', '[0:v]', 0.0
    for i in range(1, len(parts)):
        off += durs[i - 1] - XF
        o = f'[v{i}]' if i < len(parts) - 1 else '[vo]'
        fc += f"{prev}[{i}:v]xfade=transition=fade:duration={XF}:offset={off:.2f}{o};"
        prev = o
    fc += '[vo]fade=out:st=%.2f:d=0.6[vf]' % (off + 2.8 - 0.6)
    final = os.path.join(ROOT, spec['out'])
    os.makedirs(os.path.dirname(final), exist_ok=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', *ins, '-filter_complex', fc, '-map', '[vf]',
                    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-pix_fmt', 'yuv420p',
                    '-movflags', '+faststart', final], check=True)
    # cover frame for Instagram
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', '1.4', '-i', final, '-frames:v', '1',
                    '-q:v', '3', final.replace('.mp4', '-cover.jpg')], check=True)
    print(final)


if __name__ == '__main__':
    build(sys.argv[1])
