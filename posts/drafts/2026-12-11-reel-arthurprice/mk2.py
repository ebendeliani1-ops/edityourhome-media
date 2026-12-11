import sys,subprocess,glob,os
sys.path.insert(0,'/home/claude/edityourhome-media/studio'); import make_reel as M
from PIL import Image, ImageDraw, ImageOps
U='/mnt/user-data/uploads/'; W,H=1080,1920
ids=[('dd269abc',1),('8e6bf95a',-1),('32914772',1),('87fa64ad',-1),('d2174251',1),('8cbf09ac',-1)]
texts={0:['Sweet moments,','in silver & gold.'],5:['Made for the','festive table.']}
def txt(lines,p):
    im=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    g=Image.new('L',(1,700)); [g.putpixel((0,y),int(170*(y/699)**1.3)) for y in range(700)]
    sh=Image.new('RGBA',(W,700),(40,28,18,0)); sh.putalpha(g.resize((W,700))); im.alpha_composite(sh,(0,H-700))
    f=M.font('400-italic',84); y=H-330
    for l in lines:
        w=d.textlength(l,font=f); d.text(((W-w)/2,y),l,font=f,fill=(252,246,234,255)); y+=92
    im.save(p)
D=2.7; parts=[];durs=[]
GR=("eq=brightness=0.02:contrast=1.06:saturation=0.95:gamma=0.98,colorbalance=rs=0.06:gs=0.02:bs=-0.06:rm=0.05:bm=-0.05:rh=0.03:bh=-0.04,"
    "split[a][b];[b]curves=all='0/0 0.62/0 1/1',gblur=sigma=26[g];[a][g]blend=all_mode=screen:all_opacity=0.45,noise=alls=5:allf=t,vignette=PI/7")
for i,(k,dirn) in enumerate(ids):
    f=glob.glob(U+k+'*')[0]; im=ImageOps.exif_transpose(Image.open(f)).convert('RGB')
    w,h=im.size; s=H*1.08/h; im=im.resize((round(w*s),round(h*s)),Image.LANCZOS); im.save(f'g{i}.png'); w,h=im.size
    rng=w-W; x0,x1=(0.15*rng,0.85*rng) if dirn>0 else (0.85*rng,0.15*rng)
    xe=f"{x0:.1f}+({x1-x0:.1f})*t/{D}"; ye=f"{(h-H)/2:.1f}"
    ins=['-loop','1','-t',str(D),'-i',f'g{i}.png']
    fc=f"[0:v]fps=30,crop={W}:{H}:'{xe}':{ye},setsar=1,{GR}[v]"
    if i in texts:
        txt(texts[i],f't{i}.png'); ins+=['-loop','1','-t',str(D),'-i',f't{i}.png']
        fc+=";[1:v]format=rgba,fade=in:st=0.4:d=0.8:alpha=1[t];[v][t]overlay=0:0,format=yuv420p"
    else: fc+=";[v]format=yuv420p"
    subprocess.run(['ffmpeg','-y','-loglevel','error',*ins,'-filter_complex',fc,'-t',str(D),'-c:v','libx264','-preset','veryfast','-crf','18',f'p{i}.mp4'],check=True)
    parts.append(f'p{i}.mp4'); durs.append(D)
M.end_png('Curated pieces','for a cozy home','end.png')
subprocess.run(['ffmpeg','-y','-loglevel','error','-loop','1','-t','2.6','-i','end.png','-vf','fps=30,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','18','e.mp4'],check=True)
parts.append('e.mp4'); durs.append(2.6)
ins=[];[ins.extend(['-i',q]) for q in parts]
fc='';prev='[0:v]';off=0;X=0.6
for i in range(1,len(parts)):
    off+=durs[i-1]-X; o=f'[v{i}]' if i<len(parts)-1 else '[vo]'
    fc+=f"{prev}[{i}:v]xfade=transition=fadewhite:duration={X}:offset={off:.2f}{o};"; prev=o
fc+='[vo]fade=in:st=0:d=0.5,fade=out:st=%.2f:d=0.6[vf]'%(off+2.6-0.6)
out='/home/claude/edityourhome-media/posts/drafts/2026-12-11-reel-arthurprice/edit-reel-arthurprice-v2.mp4'
subprocess.run(['ffmpeg','-y','-loglevel','error',*ins,'-filter_complex',fc,'-map','[vf]','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',out],check=True)
