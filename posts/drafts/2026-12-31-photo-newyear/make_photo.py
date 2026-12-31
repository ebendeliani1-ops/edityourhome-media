from PIL import Image, ImageDraw, ImageFont, ImageOps
W,H=1080,1350; IV=(246,241,232); INK=(58,50,42); SOFT=(150,130,105)
F='studio/fonts/'
c=Image.new('RGB',(W,H),IV); d=ImageDraw.Draw(c)
im=ImageOps.exif_transpose(Image.open('library/photos/flowers/flowers-8.jpg')).convert('RGB')
iw,ih=im.size  # 2016x1512
# slight crop: trim edges, keep platter fully visible
box=(iw-1787,110,iw,110+1340)
im=im.crop(box).resize((W,810),Image.LANCZOS)
c.paste(im,(0,H-810))
g=ImageFont.truetype(F+'NotoSerifGeorgian-600.ttf',78)
g5=ImageFont.truetype(F+'NotoSerifGeorgian-500.ttf',44)
cor=ImageFont.truetype(F+'Cormorant-500-normal.ttf',96)
cori=ImageFont.truetype(F+'Cormorant-400-italic.ttf',40)
def ctr(t,y,f,fill):
    w=d.textlength(t,font=f); d.text(((W-w)/2,y),t,font=f,fill=fill)
ctr('2027',95,cor,SOFT)
ctr('ბედნიერ ახალ წელს',225,g,INK)
ctr('სითბოს და სიმშვიდეს თქვენს სახლს',345,g5,SOFT)
ctr('EDIT your home',430,cori,SOFT)
c.save('posts/drafts/2026-12-31-photo-newyear/edit-newyear-2027.jpg',quality=92)
