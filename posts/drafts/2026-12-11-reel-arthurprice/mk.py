import sys,subprocess,glob
sys.path.insert(0,'/home/claude/edityourhome-media/studio'); import make_reel as M
from PIL import Image, ImageDraw, ImageOps
U='/mnt/user-data/uploads/'
W,H=1080,1920; FW,FH=1000,1334; FX=40; FY=180
ids=['dd269abc','8e6bf95a','32914772','87fa64ad','d2174251','8cbf09ac']
texts={0:['Sweet moments,','in silver & gold.'],5:['Made for the','festive table.']}
def txt(lines,p):
    im=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(im); f=M.font('400-italic',70); y=FY+FH+70
    for l in lines:
        w=d.textlength(l,font=f); d.text(((W-w)/2,y),l,font=f,fill=(42,38,34,255)); y+=80
    im.save(p)
D=2.4; parts=[];durs=[]
for i,k in enumerate(ids):
    f=glob.glob(U+k+'*')[0]; im=ImageOps.exif_transpose(Image.open(f)).convert('RGB')
    w,h=im.size; s=max(FW/w,FH/h); im=im.resize((round(w*s),round(h*s)),Image.LANCZOS); w,h=im.size
    im=im.crop(((w-FW)//2,(h-FH)//2,(w-FW)//2+FW,(h-FH)//2+FH))
    bg=Image.new('RGB',(W,H),(244,238,227)); im.save(f'f{i}.png')
    bg.save('bg.png')
    z=f"1+0.05*t/{D}" if i%2==0 else f"1.05-0.05*t/{D}"
    ins=['-loop','1','-t',str(D),'-i','bg.png','-loop','1','-t',str(D),'-i',f'f{i}.png']
    fc=(f"[1:v]fps=30,scale=w='trunc({FW}*({z})/2)*2':h='trunc({FH}*({z})/2)*2':eval=frame,crop={FW}:{FH},"
        "eq=brightness=0.02:saturation=0.92,colorbalance=rs=0.02:bs=-0.02[f];[0:v]fps=30[b];[b][f]overlay=%d:%d[v]"%(FX,FY))
    if i in texts:
        txt(texts[i],f't{i}.png'); ins+=['-loop','1','-t',str(D),'-i',f't{i}.png']
        fc+=";[2:v]format=rgba,fade=in:st=0.3:d=0.6:alpha=1[t];[v][t]overlay=0:0,format=yuv420p"
    else: fc+=";[v]format=yuv420p"
    subprocess.run(['ffmpeg','-y','-loglevel','error',*ins,'-filter_complex',fc,'-t',str(D),'-c:v','libx264','-preset','veryfast','-crf','18',f's{i}.mp4'],check=True)
    parts.append(f's{i}.mp4'); durs.append(D)
M.end_png('Curated pieces','for a cozy home','end.png')
subprocess.run(['ffmpeg','-y','-loglevel','error','-loop','1','-t','2.6','-i','end.png','-vf','fps=30,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','18','e.mp4'],check=True)
parts.append('e.mp4'); durs.append(2.6)
ins=[];[ins.extend(['-i',q]) for q in parts]
fc='';prev='[0:v]';off=0;X=0.5
for i in range(1,len(parts)):
    off+=durs[i-1]-X; o=f'[v{i}]' if i<len(parts)-1 else '[vo]'
    fc+=f"{prev}[{i}:v]xfade=transition=fade:duration={X}:offset={off:.2f}{o};"; prev=o
fc+='[vo]fade=in:st=0:d=0.4,fade=out:st=%.2f:d=0.6[vf]'%(off+2.6-0.6)
out='/home/claude/edityourhome-media/posts/drafts/2026-12-11-reel-arthurprice/edit-reel-arthurprice.mp4'
import os; os.makedirs(os.path.dirname(out),exist_ok=True)
subprocess.run(['ffmpeg','-y','-loglevel','error',*ins,'-filter_complex',fc,'-map','[vf]','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',out],check=True)
