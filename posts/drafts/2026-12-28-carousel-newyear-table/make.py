#!/usr/bin/env python3
# EDIT your home — tip carousel "New Year table in 3 steps", 1080x1350, ivory text band + photo
import os
from PIL import Image, ImageOps, ImageDraw, ImageFont
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
F = os.path.join(ROOT, 'studio', 'fonts'); OUT = os.path.dirname(os.path.abspath(__file__))
W, H, BAND = 1080, 1350, 300
PH = 810
IVORY, INK, TAUPE = (244, 238, 227), (42, 38, 34), (160, 150, 138)
geo = lambda w, s: ImageFont.truetype(f'{F}/NotoSerifGeorgian-{w}.ttf', s)
cor = lambda n, s: ImageFont.truetype(f'{F}/Cormorant-{n}.ttf', s)

def photo(src, x=0.5, y=0.5, h=H - BAND, zoom=1.0):
    im = ImageOps.exif_transpose(Image.open(f'{ROOT}/library/photos/{src}')).convert('RGB')
    r = W / h
    cw, ch = (im.height * r, im.height) if im.width / im.height > r else (im.width, im.width / r)
    cw, ch = cw / zoom, ch / zoom
    l = (im.width - cw) * x; t = (im.height - ch) * y
    im = im.crop((int(l), int(t), int(l + cw), int(t + ch))).resize((W, h), Image.LANCZOS)
    # warm, slightly soft tone
    from PIL import ImageEnhance
    im = ImageEnhance.Color(im).enhance(0.92); im = ImageEnhance.Brightness(im).enhance(1.03)
    warm = Image.new('RGB', im.size, (255, 240, 220)); return Image.blend(im, warm, 0.06)

def runs(t, f):
    alt = cor('500-normal', int(f.size * 1.15))
    out = []
    for ch in t:
        g = 0x10A0 <= ord(ch) <= 0x10FF or 0x1C90 <= ord(ch) <= 0x1CBF or ch == ' '
        ff = f if g or not hasattr(f, 'path') or 'Georgian' not in f.path else alt
        if out and out[-1][1] is ff: out[-1][0] += ch
        else: out.append([ch, ff])
    return out

def ctext(d, y, t, f, fill):
    rs = runs(t, f); w = sum(d.textlength(a, font=b) for a, b in rs); x = (W - w) / 2
    for a, b in rs:
        d.text((x, y), a, font=b, fill=fill); x += d.textlength(a, font=b)

def slide(src, num, line1, line2, name, **k):
    c = Image.new('RGB', (W, H), IVORY); c.paste(photo(src, h=PH, **k), (0, BAND)); d = ImageDraw.Draw(c)
    ctext(d, 1215, 'E D I T   y o u r   h o m e', cor('600-normal', 28), TAUPE)
    if num:
        ctext(d, 28, num, cor('400-italic', 72), TAUPE)
    f1 = geo('600', 50); f2 = geo('500', 32)
    ctext(d, 120 if num else 80, line1, f1, INK)
    if line2: ctext(d, 200 if num else 165, line2, f2, TAUPE)
    c.save(f'{OUT}/{name}.jpg', quality=93)

slide('pearls/pearls-2.jpg', None, 'საახალწლო სუფრა', 'სამ ნაბიჯად · შეინახე', 'edit-newyear-table-1', x=0.5)
slide('flowers/flowers-1.jpg', '1', 'ცენტრში ერთი მთავარი ნივთი', 'დანარჩენი მის გარშემო ეწყობა', 'edit-newyear-table-2', x=0.5)
slide('flowers/flowers-12.jpg', '2', 'თბილი, დაბალი შუქი', 'ვერცხლისფერი მას ორმაგად აირეკლავს', 'edit-newyear-table-3', x=0.42)
slide('bag/bag-04.jpg', '3', 'ბოლოს, პატარა საჩუქარი', 'სტუმრისთვის, თეფშის გვერდით', 'edit-newyear-table-4', x=0.55)
# end slide
c = Image.new('RGB', (W, H), IVORY); d = ImageDraw.Draw(c)
ctext(d, 470, 'შეინახე, რომ არ დაგავიწყდეს', geo('600', 50), INK)
d.line((W/2 - 40, 600, W/2 + 40, 600), fill=TAUPE, width=2)
ctext(d, 650, 'რომელი ნაბიჯით დაიწყებდი?', geo('500', 36), INK)
ctext(d, 1180, 'E D I T   y o u r   h o m e', cor('600-normal', 32), TAUPE)
c.save(f'{OUT}/edit-newyear-table-5.jpg', quality=93)
