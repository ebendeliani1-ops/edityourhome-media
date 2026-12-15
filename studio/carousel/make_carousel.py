#!/usr/bin/env python3
"""EDIT your home — 4-slide product carousel (4:5, 1080x1350).
Usage: python3 studio/carousel/make_carousel.py spec.json
spec: {"out_dir":..., "name":..., "plain": {"src", "top"}, "size_lines": ["..",".."],
       "size_y": 150, "styled": {"src","top"}, "brand": "Addison Ross"}
top = share (0..1) of spare height cut from the top when cropping to 4:5.
"""
import json, os, sys
from PIL import Image, ImageOps, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
F = os.path.join(ROOT, 'studio', 'fonts')
W, H = 1080, 1350
IVORY, INK, TAUPE = (244, 238, 227), (42, 38, 34), (160, 150, 138)
font = lambda n, s: ImageFont.truetype(os.path.join(F, f'Cormorant-{n}.ttf'), s)

def fit(src, top):
    im = ImageOps.exif_transpose(Image.open(os.path.join(ROOT, src))).convert('RGB')
    r = W / H
    if im.width / im.height > r:
        cw = int(im.height * r); x = (im.width - cw) // 2; im = im.crop((x, 0, x + cw, im.height))
    else:
        ch = int(im.width / r); y = int((im.height - ch) * top); im = im.crop((0, y, im.width, y + ch))
    return im.resize((W, H), Image.LANCZOS)

def center(d, y, t, f, fill, sp=0):
    if sp:
        ws = [d.textlength(c, font=f) for c in t]; x = (W - sum(ws) - sp * (len(t) - 1)) / 2
        for c, w in zip(t, ws): d.text((x, y), c, font=f, fill=fill); x += w + sp
    else:
        d.text(((W - d.textlength(t, font=f)) / 2, y), t, font=f, fill=fill)

s = json.load(open(sys.argv[1])); od = os.path.join(ROOT, s['out_dir']); os.makedirs(od, exist_ok=True)
n = s['name']
def label(img, lines, y):
    d = ImageDraw.Draw(img)
    if lines: center(d, y, lines[0], font('400-italic', 66), INK)
    if len(lines) > 1: center(d, y + 82, lines[1], font('500-normal', 40), INK, 4)
    return img
p = fit(s['plain']['src'], s['plain'].get('top', 0.5))
label(p.copy(), s.get('plain_lines', []), s.get('plain_y', 75)).save(f'{od}/{n}-1.jpg', quality=94)
q = fit(s['size']['src'], s['size'].get('top', 0.5)) if 'size' in s else p.copy()
label(q, s.get('size_lines', []), s.get('size_y', 150)).save(f'{od}/{n}-2.jpg', quality=94)
fit(s['styled']['src'], s['styled'].get('top', 0.5)).save(f'{od}/{n}-3.jpg', quality=94)
b = Image.new('RGB', (W, H), IVORY); d = ImageDraw.Draw(b)
center(d, 420, 'by', font('400-italic', 64), INK)
center(d, 510, s['brand'], font('600-normal', 120), INK)
d.line((W/2 - 40, 700, W/2 + 40, 700), fill=TAUPE, width=2)
center(d, 760, 'Same-day delivery', font('500-normal', 50), INK)
center(d, 830, 'WhatsApp: 544 144 422', font('500-normal', 50), INK)
center(d, 1180, 'EDIT your home', font('600-normal', 30), TAUPE, 8)
b.save(f'{od}/{n}-4.jpg', quality=94)
print(od)
