# Montagem do trailer. Uso: montar.py pasta_das_tomadas trilha.wav saida.mp4 [--quadros t1,t2,...]
import sys,os,subprocess,numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,os.path.dirname(__file__)); from tempo import *
D,A,O=sys.argv[1:4]; W,H,FPS,BAR=1920,1080,24,138; R='/usr/share/fonts/liberation/LiberationSerif-'
fs=ImageFont.truetype(R+'Italic.ttf',34); fc=ImageFont.truetype(R+'Italic.ttf',46); ft=ImageFont.truetype(R+'Regular.ttf',150); fr=ImageFont.truetype(R+'Italic.ttf',40)
def mask(txt,f,y,sp=0):
    im=Image.new('L',(W,H)); d=ImageDraw.Draw(im); w=sum(d.textlength(c,font=f)+sp for c in txt)-sp; x=(W-w)/2
    if sp:
        for c in txt: d.text((x,y),c,font=f,fill=255); x+=d.textlength(c,font=f)+sp
    else: d.text((x,y),txt,font=f,fill=255)
    return np.asarray(im,np.float32)[...,None]/255
COR=np.array([222,214,196],np.float32); rng=np.random.default_rng(3)
LEG=[(a,b,mask(t,fs,H-BAR+34)) for *_,l in FALAS for a,b,t in l]; CAR=[(a,b,mask(t,fc,H/2-30)) for a,b,t in CARTOES]
TIT=mask('PALE TIMBER',ft,H/2-110,26); SUB=mask('O filme nunca foi revelado.',fr,H/2+92)
def ramp(t,a,b,i,o): return float(np.clip(min((t-a)/i if i else 1,(b-t)/o if o else 1),0,1)) if a<=t<b else 0.
only=[float(x) for x in sys.argv[5].split(',')] if len(sys.argv)>5 else None
def cena(t):
    f=round(t*FPS)
    for c in CENAS:
        s=round(c[1]*FPS); n=round((c[3]-c[2])*FPS)
        if s<=f<s+n: return c,f-s,n
    return None
dec=None; cur=None
def frame(t):
    global dec,cur
    c=cena(t)
    if not c: img=np.zeros((H,W,3),np.float32)
    else:
        c,k,n=c
        if only is not None or cur!=c[1]:
            if dec: dec.stdout.close(); dec.wait()
            off=c[2]+(k/FPS if only is not None else 0); dec=subprocess.Popen(['ffmpeg','-v','error','-ss',f'{off:.4f}','-i',f'{D}/{c[0]}.mkv','-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL); cur=c[1]
        b=dec.stdout.read(W*H*3)
        if len(b)<W*H*3: print('faltou quadro em',c[0],k); b=bytes(W*H*3)
        img=np.frombuffer(b,np.uint8).reshape(H,W,3).astype(np.float32)
        if c[4]: img=img*min(1,(k+1)/(c[4]*FPS))**1.4
        if c[5]: img=img*min(1,(n-k)/(c[5]*FPS))**1.4
    img[:BAR]=0; img[-BAR:]=0
    for a,b,m in CAR:
        v=ramp(t,a,b,.7,.6)
        if v: img+=m*COR*v*(.93+.07*rng.random())
    v=ramp(t,*TITULO,.05,1.1)
    if v:
        g=1+.9*np.exp(-(t-TITULO[0])*5); img+=TIT*COR*v*g*(.95+.05*rng.random()); img+=SUB*COR*.62*ramp(t,TITULO[0]+1.5,TITULO[1],.9,1.1)
    for a,b,m in LEG:
        v=ramp(t,a,b,.12,.15)
        if v: img=img*(1-m*v*.84)+m*COR*v*.84
    return np.clip(img+.5,0,255).astype(np.uint8)
if only is not None:
    w=640; h=360; cols=4; S=Image.new('RGB',(w*cols,h*((len(only)+cols-1)//cols)))
    for i,t in enumerate(only):
        im=Image.fromarray(frame(t)).resize((w,h)); ImageDraw.Draw(im).text((6,4),f'{t:.2f}',fill=(255,255,0)); S.paste(im,(w*(i%cols),h*(i//cols)))
    S.save(O); sys.exit()
import re
I=float(re.findall(r'I:\s+(-[\d.]+) LUFS',subprocess.run(['ffmpeg','-hide_banner','-i',A,'-af','ebur128','-f','null','-'],capture_output=True,text=True).stderr)[-1]); G=-15.5-I; print(f'volume {I} LUFS, ganho {G:+.1f} dB')
enc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',A,'-af',f'volume={G:.2f}dB,alimiter=limit=.88:level=false:attack=2:release=80','-ar','48000','-c:v','libx264','-preset','medium','-crf','17','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709','-c:a','aac','-b:a','256k','-shortest','-movflags','+faststart',O],stdin=subprocess.PIPE)
for f in range(round(FIM*FPS)): enc.stdin.write(frame(f/FPS).tobytes())
enc.stdin.close(); sys.exit(enc.wait())
