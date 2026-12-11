import sys, os, subprocess, json
sys.path.insert(0,'/home/claude/edityourhome-media/studio')
import make_reel as M
from PIL import Image, ImageDraw, ImageFilter
R='/home/claude/edityourhome-media/'
L=json.load(open(R+'library/library.json'))
meta={p['src']:p for p in L['photos']+L['videos']}
clips=[('library/videos/pearls/pearls-v1.mp4',2.0,2.3,['Softly,','in pearl.']),
('library/videos/pearls/pearls-v2.mp4',6.0,1.5,None),
('library/photos/pearls/pearls-9.jpg',0,1.3,None),
('library/videos/pearls/pearls-v1.mp4',11.0,1.5,None),
('library/photos/pearls/pearls-8.jpg',0,1.3,None),
('library/photos/bag/bag-20.jpg',0,1.9,['A quiet kind','of luxury']),
('library/photos/pearls/pearls-2.jpg',0,1.4,None),
('library/videos/pearls/pearls-v2.mp4',12.5,1.7,None)]
trans=['zoomin','slideleft','fadewhite','smoothleft','circleopen','dissolve','slideup']
X=0.32
GRADE="eq=brightness=0.03:contrast=1.08:saturation=0.9:gamma=1.0,colorbalance=rs=0.03:bs=-0.04:rm=0.03:bm=-0.03:rh=0.02:bh=-0.03"
BLOOM="split[a][b];[b]curves=all='0/0 0.6/0 1/1',gblur=sigma=22[g];[a][g]blend=all_mode=screen:all_opacity=0.55"
parts=[];durs=[]
for i,(src,st,d,txt) in enumerate(clips):
    p=R+src; vid=src.endswith('.mp4'); m=meta[src]
    sw,sh=M.probe(p) if vid else Image.open(p).size
    base=M.crop_filter(sw,sh,m.get('x',0.5),m.get('cut_top',0))
    z=f"1+0.12*t/{d}" if not vid else f"1+0.07*t/{d}"
    if i%2==1 and not vid: z=f"1.12-0.12*t/{d}"
    base+=f",scale=w='trunc(1080*({z})/2)*2':h='trunc(1920*({z})/2)*2':eval=frame,crop=1080:1920"
    ins=(['-ss',str(st),'-i',p] if vid else ['-loop','1','-t',str(d),'-i',p])
    fc=f"[0:v]{base},setsar=1,fps=30,trim=duration={d},setpts=PTS-STARTPTS,{GRADE},{BLOOM}[b]"
    if txt:
        tp=f't{i}.png'; M.text_png(txt,tp); ins+=['-loop','1','-t',str(d),'-i',tp]
        fc+=f";[1:v]format=rgba,fade=in:st=0.15:d=0.45:alpha=1[t];[b][t]overlay=0:0,noise=alls=4:allf=t,format=yuv420p"
    else: fc+=";[b]noise=alls=4:allf=t,format=yuv420p"
    subprocess.run(['ffmpeg','-y','-loglevel','error',*ins,'-filter_complex',fc,'-an','-t',str(d),'-c:v','libx264','-preset','veryfast','-crf','18',f's{i}.mp4'],check=True)
    parts.append(f's{i}.mp4');durs.append(d)
# end card with shine sweep
M.end_png('Curated pieces','for a cozy home','end.png')
bar=Image.new('RGBA',(500,1920),(0,0,0,0)); d=ImageDraw.Draw(bar)
for x in range(500):
    a=int(110*max(0,1-abs(x-250)/250)**2); d.line([(x,0),(x,1920)],fill=(255,248,235,a))
bar=bar.rotate(0); bar.save('bar.png')
subprocess.run(['ffmpeg','-y','-loglevel','error','-loop','1','-t','2.8','-i','end.png','-loop','1','-t','2.8','-i','bar.png','-filter_complex',
 "[0:v]fps=30,format=yuv420p,zoompan=z='1.04-0.04*on/84':d=1:s=1080x1920:fps=30[e];[e][1:v]overlay=x='-500+t*900':y=0:shortest=1,format=yuv420p",
 '-t','2.8','-c:v','libx264','-preset','veryfast','-crf','18','send.mp4'],check=True)
parts.append('send.mp4');durs.append(2.8)
ins=[];[ins.extend(['-i',p]) for p in parts]
fc='';prev='[0:v]';off=0
tl=trans+['fade']
for i in range(1,len(parts)):
    off+=durs[i-1]-X; o=f'[v{i}]' if i<len(parts)-1 else '[vo]'
    fc+=f"{prev}[{i}:v]xfade=transition={tl[(i-1)%len(tl)] if i<len(parts)-1 else 'fade'}:duration={X}:offset={off:.2f}{o};"; prev=o
fc+="[vo]fade=in:st=0:d=0.3,fade=out:st=%.2f:d=0.5[vf]"%(off+2.8-0.5)
out=R+'posts/drafts/2026-12-11-reel-pearls/edit-reel-pearls-v2.mp4'
subprocess.run(['ffmpeg','-y','-loglevel','error',*ins,'-filter_complex',fc,'-map','[vf]','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',out],check=True)
subprocess.run(['ffmpeg','-y','-loglevel','error','-ss','1.2','-i',out,'-frames:v','1','-q:v','3',out.replace('.mp4','-cover.jpg')],check=True)
print(out)
