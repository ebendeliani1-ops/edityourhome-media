import cv2, numpy as np, subprocess, sys
sys.path.insert(0,'/home/claude/edityourhome-media/studio'); import make_reel as M
from PIL import Image, ImageDraw, ImageOps
src=ImageOps.exif_transpose(Image.open('/mnt/user-data/uploads/a71ed978-image.jpg')).convert('RGB')
img=cv2.cvtColor(np.array(src),cv2.COLOR_RGB2BGR); IH,IW=img.shape[:2]
lut=np.clip(np.arange(256)*1.03+3,0,255).astype(np.uint8); img=cv2.LUT(img,lut)
W,H,FPS=1080,1920,30
keys=[(0.0,1250,2150,820),(3.5,1100,1600,950),(7.0,1000,800,1150),(10.5,966,1288,1449),(13.0,966,1288,1449)]
def ease(x): return x*x*(3-2*x)
def at(t):
    for (t0,*a),(t1,*b) in zip(keys,keys[1:]):
        if t<=t1:
            u=ease((t-t0)/(t1-t0)); return [a[i]+(b[i]-a[i])*u for i in range(3)]
    return keys[-1][1:]
def txt(lines,big=True):
    im=Image.new('RGBA',(W,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    if big:
        f=M.font('400-italic',86)
        for i,l in enumerate(lines):
            for dx,dy,c in [(2,3,(30,22,15,120)),(0,0,(251,246,236,255))]: d.text((80+dx,180+i*94+dy),l,font=f,fill=c)
    else:
        f1=M.font('600-normal',110); f2=M.font('500-normal',52)
        for dx,dy,c in [(2,3,(30,22,15,120)),(0,0,(251,246,236,255))]:
            d.text((80+dx,180+dy),'EDIT',font=f1,fill=c); d.text((86+dx,308+dy),'your home',font=f2,fill=c)
    a=np.array(im).astype(np.float32)/255; return a
T1=txt(['A sweet','finish.']); T2=txt(None,False)
def alpha(t,a,b,fi=0.8,fo=0.8):
    if t<a or t>b: return 0
    return min(1,(t-a)/fi,(b-t)/fo)
N=int(13.0*FPS)
p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r',str(FPS),'-i','-',
 '-vf','fade=in:st=0:d=0.5,fade=out:st=12.4:d=0.6,format=yuv420p','-c:v','libx264','-preset','veryfast','-crf','18','-movflags','+faststart','out.mp4'],stdin=subprocess.PIPE)
for i in range(N):
    t=i/FPS; cx,cy,cw=at(t); ch=cw*16/9
    cx=min(max(cx,cw/2),IW-cw/2); cy=min(max(cy,ch/2),IH-ch/2)
    s=W/cw; Mx=np.float32([[s,0,W/2-cx*s],[0,s,H/2-cy*s]])
    f=cv2.warpAffine(img,Mx,(W,H),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT).astype(np.float32)
    for T,a in ((T1,alpha(t,0.8,4.8)),(T2,alpha(t,10.6,13.5))):
        if a>0:
            al=T[...,3:4]*a; f=f*(1-al)+T[...,[2,1,0]]*255*al
    p.stdin.write(np.clip(f,0,255).astype(np.uint8).tobytes())
p.stdin.close(); p.wait()
