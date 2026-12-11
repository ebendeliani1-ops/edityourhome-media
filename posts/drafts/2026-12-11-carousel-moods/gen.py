import cv2, numpy as np, asyncio, json
from PIL import Image, ImageEnhance
L='/home/claude/edityourhome-media/library/photos/'
F='/home/claude/fonts/fontsource-cormorant-garamond-5.3.1/files/cormorant-garamond-latin-'
def prep(src,out,w,h,x=0.5,y=0.5):
    im=Image.open(L+src).convert('RGB'); W,H=im.size; s=max(w/W,h/H)
    im=im.resize((round(W*s),round(H*s)),Image.LANCZOS); W,H=im.size
    l=int((W-w)*x); t=int((H-h)*y); im=im.crop((l,t,l+w,t+h))
    im=ImageEnhance.Brightness(im).enhance(1.04); im=ImageEnhance.Contrast(im).enhance(1.05); im=ImageEnhance.Color(im).enhance(0.92)
    a=np.asarray(im).astype(np.float32); a[...,0]*=1.02; a[...,2]*=0.98
    yy,xx=np.mgrid[0:h,0:w]; r=np.sqrt(((xx-w/2)/(w/2))**2+((yy-h/2)/(h/2))**2)
    a*=(1-0.14*np.clip(r-0.6,0,1)**1.4)[...,None]
    Image.fromarray(np.clip(a,0,255).astype(np.uint8)).save(out,quality=94)
slides=[('flowers/flowers-8.jpg',0.55,0.5,None),('flowers/flowers-8.jpg',0.55,0.5,('01','Soft','Light and airy, for every day.')),
('flowers/flowers-9.jpg',0.35,0.5,('02','Calm','A quiet corner on the sideboard.')),
('flowers/flowers-12.jpg',0.35,0.5,('03','Warm','Golden light, natural textures.')),
('pearls/pearls-7.jpg',0.6,0.5,('04','Elegant','Made for evenings with guests.')),
('berries/berries-7.jpg',0.62,0.6,('05','Festive','Ready for the New Year table.'))]
css=f"""@font-face{{font-family:C;font-style:italic;src:url(file://{F}400-italic.woff2)}}
@font-face{{font-family:C;font-weight:600;src:url(file://{F}600-normal.woff2)}}
@font-face{{font-family:C;font-weight:500;src:url(file://{F}500-normal.woff2)}}
*{{margin:0;padding:0}} body{{width:1080px;height:1350px;background:#F4EEE3;font-family:C;color:#2A2622;position:relative;overflow:hidden}}
.lb{{font-weight:600;letter-spacing:.34em;font-size:22px;color:#8C8174}}"""
html={}
prep('flowers/flowers-2.jpg','p0.jpg',1080,1350,0.5)
html[0]=f"""<div style="position:absolute;inset:0;background:url(file:///home/claude/post8/p0.jpg) center/cover"></div>
<div style="position:absolute;left:0;right:0;bottom:0;height:560px;background:linear-gradient(0deg,rgba(40,30,20,.62),rgba(40,30,20,0))"></div>
<div style="position:absolute;left:0;right:0;top:60px;text-align:center;color:#FBF6EC" class=lb>EDIT YOUR HOME</div>
<div style="position:absolute;left:80px;right:80px;bottom:120px;color:#FBF6EC">
<div style="font-style:italic;font-size:118px;line-height:.98">One piece,<br>five moods.</div>
<div style="font-size:34px;margin-top:30px;opacity:.92">One silver piece, styled five ways &nbsp;→</div></div>"""
for i,(src,x,y,t) in enumerate(slides[1:],1):
    prep(src,f'p{i}.jpg',920,920,x,y); n,ti,d=t
    html[i]=f"""<div style="position:absolute;left:80px;top:80px;width:920px;height:920px;background:url(file:///home/claude/post8/p{i}.jpg) center/cover"></div>
<div style="position:absolute;left:80px;top:1048px" class=lb>{n} / 05</div>
<div style="position:absolute;left:80px;top:1086px;font-style:italic;font-size:92px;line-height:1">{ti}</div>
<div style="position:absolute;left:80px;top:1196px;font-size:32px;color:#5a524a">{d}</div>
<div style="position:absolute;right:80px;top:1052px;font-weight:600;letter-spacing:.3em;font-size:18px;color:#8C8174">EDIT your home</div>"""
html[6]=f"""<div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center">
<div style="font-style:italic;font-size:96px;line-height:1.05">Which mood<br>is yours?</div>
<div style="font-size:36px;margin-top:34px;color:#5a524a">Tell us: 1, 2, 3, 4 or 5</div>
<div style="width:80px;height:1px;background:#8C8174;margin:60px 0"></div>
<div class=lb>MESSAGE US TO ORDER</div></div>"""
async def main():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b=await p.chromium.launch(); pg=await b.new_page(viewport={'width':1080,'height':1350})
        for k,v in html.items():
            open(f'/home/claude/post8/h{k}.html','w').write(f"<html><head><meta charset=utf-8><style>{css}</style></head><body>{v}</body></html>")
            await pg.goto(f'file:///home/claude/post8/h{k}.html'); await pg.wait_for_timeout(500)
            await pg.screenshot(path=f's{k}.png')
        await b.close()
asyncio.run(main())
ims=[Image.open(f's{k}.png').convert('RGB') for k in range(7)]
for k,im in enumerate(ims,1): im.save(f'edit-moods-{k}.jpg',quality=93)
S=Image.new('RGB',(7*250+16,330),(230,226,219))
for k,im in enumerate(ims): S.paste(im.resize((240,300)),(8+k*250,15))
S.save('preview-moods.jpg',quality=88)
