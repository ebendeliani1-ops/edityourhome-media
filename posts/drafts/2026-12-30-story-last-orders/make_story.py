from PIL import Image, ImageDraw, ImageFont, ImageOps
W,H=1080,1920; IV=(246,241,232); INK=(58,50,42); SOFT=(140,122,100)
c=Image.new('RGB',(W,H),IV); d=ImageDraw.Draw(c)
F='studio/fonts/'
g6=ImageFont.truetype(F+'NotoSerifGeorgian-600.ttf',84)
g5=ImageFont.truetype(F+'NotoSerifGeorgian-500.ttf',52)
g5s=ImageFont.truetype(F+'NotoSerifGeorgian-500.ttf',46)
cor=ImageFont.truetype(F+'Cormorant-400-italic.ttf',42)
im=ImageOps.exif_transpose(Image.open('library/photos/bag/bag-19.jpg')).convert('RGB')
pw,ph=900,800
x0,y0=170,40; cw=1640; chh=int(cw*ph/pw)
im=im.crop((x0,y0,x0+cw,y0+chh)).resize((pw,ph),Image.LANCZOS)
px,py=(W-pw)//2,470
c.paste(im,(px,py))
def ctr(t,y,f,fill):
    w=d.textlength(t,font=f); d.text(((W-w)/2,y),t,font=f,fill=fill)
ctr('ახალ წლამდე',170,g6,INK)
ctr('ორი დღე დარჩა',285,g6,INK)
ctr('საჩუქარი სახლისთვის',py+ph+70,g5,INK)
ctr('უფასო მიწოდება იმავე დღეს',py+ph+145,g5,INK)
ctr('მოგვწერეთ',py+ph+240,g5s,SOFT)
ctr('EDIT your home',py+ph+345,cor,SOFT)
c.save('posts/drafts/2026-12-30-story-last-orders/edit-story-last-orders.jpg',quality=92)
