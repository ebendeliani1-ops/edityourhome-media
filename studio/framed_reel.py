import sys,subprocess
sys.path.insert(0,'/home/claude/edityourhome-media/studio')
import make_reel as M
from PIL import Image, ImageDraw
R='/home/claude/edityourhome-media/'
W,H=1080,1920; FW,FH=1080,810; FY=470
def txt(lines,path):
    im=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    f=M.font('400-italic',80); y=FY+FH+120
    for l in lines:
        w=d.textlength(l,font=f); d.text(((W-w)/2,y),l,font=f,fill=(42,38,34,255)); y+=88
    M.spaced(d,'EDIT your home',y+28,M.font('600-normal',22),(140,129,116,255),10)
    im.save(path)
GR="eq=brightness=0.02:contrast=1.02:saturation=0.9,colorbalance=rs=0.02:bs=-0.03:rm=0.02:bm=-0.02"
clips=[('library/videos/berries/berries-v2.mp4',0.4,3.0,0.5,['Winter,','softly frosted.']),
('library/videos/berries/berries-v1.mp4',4.5,3.0,0.5,None),
('library/videos/berries/berries-v4.mp4',2.5,3.0,0.5,None),
('library/photos/berries/berries-7.jpg',0,3.2,0.5,['Made for slow','winter evenings'])]
parts=[];durs=[]
for i,(s,st,d,x,t) in enumerate(clips):
    p=R+s; vid=s.endswith('.mp4')
    sw,sh=M.probe(p) if vid else Image.open(p).size
    cw=min(sw,int(sh*4/3)); ch=int(cw*3/4); cx=int((sw-cw)*x)
    ins=(['-ss',str(st),'-i',p] if vid else ['-loop','1','-t',str(d),'-i',p])
    z=f"1+0.05*t/{d}"
    fc=(f"[0:v]setsar=1,fps=30,trim=duration={d},setpts=PTS-STARTPTS,{GR},split[a][b];"
        f"[a]scale=-2:{H},crop={W}:{H},drawbox=x=0:y=0:w=iw:h=ih:color=0xF4EEE3:t=fill[bg];"
        f"[b]crop={cw}:{ch}:{cx}:{(sh-ch)//2},scale={FW}:{FH},scale=w='trunc({FW}*({z})/2)*2':h='trunc({FH}*({z})/2)*2':eval=frame,crop={FW}:{FH}[fg];"
        f"[bg][fg]overlay=0:{FY}[v]")
    if t:
        txt(t,f't{i}.png'); ins+=['-loop','1','-t',str(d),'-i',f't{i}.png']
        fc+=";[1:v]format=rgba,fade=in:st=0.3:d=0.7:alpha=1[t];[v][t]overlay=0:0,format=yuv420p"
    else: fc+=";[v]format=yuv420p"
    subprocess.run(['ffmpeg','-y','-loglevel','error',*ins,'-filter_complex',fc,'-an','-t',str(d),'-c:v','libx264','-preset','veryfast','-crf','18',f's{i}.mp4'],check=True)
    parts.append(f's{i}.mp4'); durs.append(d)
M.end_png('Curated pieces','for a cozy home','end.png')
subprocess.run(['ffmpeg','-y','-loglevel','error','-loop','1','-t','2.8','-i','end.png','-vf','fps=30,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','18','e.mp4'],check=True)
parts.append('e.mp4'); durs.append(2.8)
ins=[]; [ins.extend(['-i',q]) for q in parts]
fc=''; prev='[0:v]'; off=0; X=0.45
for i in range(1,len(parts)):
    off+=durs[i-1]-X; o=f'[v{i}]' if i<len(parts)-1 else '[vo]'
    fc+=f"{prev}[{i}:v]xfade=transition=fade:duration={X}:offset={off:.2f}{o};"; prev=o
fc+='[vo]fade=out:st=%.2f:d=0.6[vf]'%(off+2.8-0.6)
out=R+'posts/drafts/2026-12-11-reel-berries/edit-reel-berries-v2.mp4'
subprocess.run(['ffmpeg','-y','-loglevel','error',*ins,'-filter_complex',fc,'-map','[vf]','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',out],check=True)
subprocess.run(['ffmpeg','-y','-loglevel','error','-ss','1.5','-i',out,'-frames:v','1','-q:v','3',out.replace('.mp4','-cover.jpg')],check=True)
