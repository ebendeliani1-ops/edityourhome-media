from PIL import Image, ImageDraw, ImageFont, ImageOps
W,H=1080,1920; IV=(246,241,232); INK=(58,50,42); SOFT=(140,122,100)
c=Image.new('RGB',(W,H),IV); d=ImageDraw.Draw(c)
F='studio/fonts/'
g6=ImageFont.truetype(F+'NotoSerifGeorgian-600.ttf',84)
g5=ImageFont.truetype(F+'NotoSerifGeorgian-500.ttf',50)
g5s=ImageFont.truetype(F+'NotoSerifGeorgian-500.ttf',44)
cor=ImageFont.truetype(F+'Cormorant-400-italic.ttf',40)
im=Image.open('library/photos/bag/bag-15.jpg'); im=ImageOps.exif_transpose(im).convert('RGB')
pw,ph=834,1000
im=im.crop((70,2576-2040-40,70+1700,2576-40)).resize((pw,ph),Image.LANCZOS)
px,py=(W-pw)//2,400
c.paste(im,(px,py))
def ctr(t,y,f,fill):
    w=d.textlength(t,font=f); d.text(((W-w)/2,y),t,font=f,fill=fill)
ctr('ახალი წელი',150,g6,INK)
ctr('ახლოსაა',255,g6,INK)
ctr('საჩუქარი სახლისთვის',py+ph+55,g5,INK)
ctr('ჭურჭელი და დეკორი',py+ph+125,g5,INK)
ctr('მოგვწერეთ',py+ph+205,g5s,SOFT)
ctr('EDIT your home',py+ph+300,cor,SOFT)
c.save('posts/drafts/2026-12-26-story-gift/edit-story-gift.jpg',quality=92)
