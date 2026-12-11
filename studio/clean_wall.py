import cv2, numpy as np, subprocess
src='/home/claude/edityourhome-media/library/videos/pearls/pearls-v2.mp4'
W,H=1080,1920; SS=3.5; D=12.6
cmd=['ffmpeg','-loglevel','error','-ss',str(SS),'-t',str(D),'-i',src,'-f','rawvideo','-pix_fmt','bgr24','-']
raw=subprocess.run(cmd,capture_output=True,check=True).stdout
n=len(raw)//(W*H*3); F=np.frombuffer(raw,np.uint8).reshape(n,H,W,3)
print('frames',n)
med=np.median(F[::max(1,n//40)],axis=0).astype(np.uint8)
hsv=cv2.cvtColor(med,cv2.COLOR_BGR2HSV); g=cv2.cvtColor(med,cv2.COLOR_BGR2GRAY)
# wall region: bright low-sat, connected to top
wall=((g>150)&(hsv[...,1]<60)).astype(np.uint8)*255
wall=cv2.morphologyEx(wall,cv2.MORPH_CLOSE,np.ones((41,41),np.uint8))
n2,lbl,st,_=cv2.connectedComponentsWithStats(wall)
top=[i for i in range(1,n2) if st[i,1]<5]; wm=np.isin(lbl,top).astype(np.uint8)*255
# cut at the table/bowl: take for each column the first row where wall stops, remove anything below
wm=cv2.erode(wm,np.ones((15,15),np.uint8))
cv2.imwrite('wallmask.png',wm)
mf=(wm>0).astype(np.float32)
plate=np.zeros_like(med,np.float32)
for c in range(3):
    num=cv2.GaussianBlur(med[...,c].astype(np.float32)*mf,(0,0),60); den=cv2.GaussianBlur(mf,(0,0),60)
    plate[...,c]=num/np.maximum(den,1e-3)
cv2.imwrite('plate.jpg',plate.astype(np.uint8))
feather=cv2.GaussianBlur(mf,(0,0),12)
out=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','clean.mp4'],stdin=subprocess.PIPE)
for i in range(n):
    f=F[i].astype(np.float32)
    wsel=mf[::8,::8]>0
    gain=np.median(f[::8,::8][wsel],axis=0)/np.maximum(np.median(plate[::8,::8][wsel],axis=0),1)
    pl=plate*gain
    gs=cv2.cvtColor(F[i],cv2.COLOR_BGR2GRAY)
    small=cv2.resize(gs,(W//4,H//4),interpolation=cv2.INTER_AREA).astype(np.float32)
    mu=cv2.blur(small,(5,5)); sd=np.sqrt(np.maximum(cv2.blur(small*small,(5,5))-mu*mu,0))
    sd=cv2.resize(sd,(W,H),interpolation=cv2.INTER_LINEAR)
    # pearls: textured (high local std) or brighter than wall
    bright=(gs.astype(np.float32)-cv2.cvtColor(np.clip(pl,0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32))
    pearl=((bright>16)&(sd>5)).astype(np.uint8)*255
    pearl=cv2.morphologyEx(pearl,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    pearl=cv2.dilate(pearl,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11)))
    keep=cv2.GaussianBlur(pearl.astype(np.float32)/255,(0,0),2)
    a=(feather*(1-keep))[...,None]
    o=f*(1-a)+pl*a
    out.stdin.write(np.clip(o,0,255).astype(np.uint8).tobytes())
out.stdin.close(); out.wait()
