import sys,subprocess
sys.path.insert(0,'/home/claude/edityourhome-media/studio')
import make_reel as M
from PIL import Image, ImageDraw
W,H=1080,1920; INK=(42,38,34,255); TAUPE=(140,129,116,255)
def card(lines,path,y0=200,logo=False):
    im=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    if logo:
        f1=M.font('600-normal',110); d.text((80,y0),'EDIT',font=f1,fill=INK)
        f2=M.font('500-normal',52); d.text((86,y0+128),'your home',font=f2,fill=INK)
        pass
    else:
        f=M.font('400-italic',84)
        for i,l in enumerate(lines):
            d.text((80,y0+i*92),l,font=f,fill=INK)
    im.save(path)
card(['Softly,','in pearl.'],'t1.png'); card(None,'t2.png',y0=200,logo=True)
src='/home/claude/edityourhome-media/library/videos/pearls/pearls-v2.mp4'
D=12.5
fc=("[0:v]setsar=1,fps=30,eq=brightness=0.035:contrast=1.03:saturation=0.85,colorbalance=rs=0.03:bs=-0.04:rm=0.02:bm=-0.03,"
    "scale=w='trunc(1080*(1+0.05*t/12.5)/2)*2':h='trunc(1920*(1+0.05*t/12.5)/2)*2':eval=frame,crop=1080:1920:(iw-1080)/2:(ih-1920)*0.7,"
    "split[a][b];[b]curves=all='0/0 0.7/0 1/1',gblur=sigma=18[g];[a][g]blend=all_mode=screen:all_opacity=0.3[v];"
    "[1:v]format=rgba,fade=in:st=0.8:d=1.0:alpha=1,fade=out:st=6.5:d=0.8:alpha=1[t1];"
    "[2:v]format=rgba,fade=in:st=8.8:d=1.0:alpha=1[t2];"
    "[v][t1]overlay=0:0[x];[x][t2]overlay=0:0,fade=in:st=0:d=0.5,fade=out:st=11.9:d=0.6,format=yuv420p")
out='/home/claude/edityourhome-media/posts/drafts/2026-12-11-reel-pearls/edit-reel-pearls-v3.mp4'
subprocess.run(['ffmpeg','-y','-loglevel','error','-ss','3.5','-t',str(D),'-i',src,'-loop','1','-t',str(D),'-i','t1.png','-loop','1','-t',str(D),'-i','t2.png',
 '-filter_complex',fc,'-an','-t',str(D),'-c:v','libx264','-preset','veryfast','-crf','18','-movflags','+faststart',out],check=True)
subprocess.run(['ffmpeg','-y','-loglevel','error','-ss','10','-i',out,'-frames:v','1','-q:v','3',out.replace('.mp4','-cover.jpg')],check=True)
