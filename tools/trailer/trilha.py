# Trilha do trailer: vozes e sons do jogo mais camadas sintetizadas. Uso: trilha.py saida.wav
import numpy as np,subprocess,sys,os
sys.path.insert(0,os.path.dirname(__file__)); from tempo import *
SR=48000; N=int((FIM+2)*SR); L=np.zeros((N,2)); V=np.zeros((N,2)); RV=np.zeros((N,2)); rng=np.random.default_rng(7); A='assets/audio/'
C={}
def load(f):
    if f not in C:
        p=f if '/' in f else A+f+'.wav'
        C[f]=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-f','f32le','-ac','2','-ar',str(SR),'-'],capture_output=True,check=True).stdout,np.float32).reshape(-1,2).astype(float)
    return C[f]
def seg(f,a=0,b=None,fi=.006,fo=.03):
    x=load(f); x=x[int(a*SR):int(b*SR) if b else None].copy(); return env(x,fi,fo)
def env(x,fi,fo):
    n=len(x); i=min(n,int(fi*SR)); o=min(n,int(fo*SR))
    if i: x[:i]=(x[:i].T*np.linspace(0,1,i)).T
    if o: x[-o:]=(x[-o:].T*np.linspace(1,0,o)).T
    return x
def put(x,t,g=1,pan=0,bus=None,rev=0):
    bus=L if bus is None else bus
    if x.ndim==1: x=np.stack([x,x],1)
    x=x*g*np.array([np.cos((pan+1)*np.pi/4),np.sin((pan+1)*np.pi/4)])*1.414
    s=int(t*SR); o=max(0,-s); s=max(s,0); n=min(len(x)-o,N-s)
    if n>0:
        bus[s:s+n]+=x[o:o+n]
        if rev: RV[s:s+n]+=x[o:o+n]*rev
def speed(x,r):
    n=int(len(x)/r); i=np.arange(n)*r; k=np.arange(len(x)); return np.stack([np.interp(i,k,x[:,c]) for c in (0,1)],1)
def filt(x,lo=None,hi=None,o=4):
    m=1
    while m<len(x)+SR//4: m*=2
    F=np.fft.rfft(x,m,axis=0); f=np.fft.rfftfreq(m,1/SR)+1e-6; H=np.ones_like(f)
    if lo: H=H/np.sqrt(1+(lo/f)**(2*o))
    if hi: H=H/np.sqrt(1+(f/hi)**(2*o))
    return np.fft.irfft(F*(H if x.ndim==1 else H[:,None]),m,axis=0)[:len(x)]
def loop(f,d,off=0):
    x=load(f)[int(off*SR):]; n=int(d*SR); k=int(.5*SR); y=x.copy()
    while len(y)<n:
        w=np.linspace(0,1,k)[:,None]; z=np.concatenate([y[:-k],y[-k:]*(1-w)+x[:k]*w,x[k:]]); y=z
    return y[:n].copy()
def auto(x,t0,pts):
    t=t0+np.arange(len(x))/SR; return x*np.interp(t,[p[0] for p in pts],[p[1] for p in pts])[:,None]
tt=lambda d:np.arange(int(d*SR))/SR
def boom(d=4,f0=62,f1=27,noise=.5):
    t=tt(d); f=f1+(f0-f1)*np.exp(-t*5); s=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*1.25); s+=.45*np.sin(4*np.pi*np.cumsum(f)/SR)*np.exp(-t*3)
    n=filt(rng.standard_normal(len(t)),40,900)*np.exp(-t*9)*noise*3; return np.tanh((s+n)*1.5)
def riser(d,a=.6):
    t=tt(d); u=t/d; y=0
    for k in range(9):
        f=(92+k*13.7)*2**(u*1.6+.02*np.sin(t*(3+k*.7)+k)); y=y+((np.cumsum(f)/SR+k*.13)%1*2-1)*(.6+.4*np.sin(t*(5+k)+k))
    y=filt(y/9,120,2600); n=filt(rng.standard_normal(len(t)),900,7000)*.18*u**2; return (y+n)*u**2.2*a
def cluster(d,base,a=.2):
    t=tt(d); o=[]
    for c in (0,1):
        y=0
        for r in (1,1.0595,1.414,1.498,2.12,2.83):
            for s in (-1,1): f=base*r*(1+s*.0022+.0015*np.sin(t*.31*r+c)); y=y+np.sin(2*np.pi*np.cumsum(f)/SR+rng.random()*6)*(.55+.45*np.sin(t*(.23+.11*r)+c*2+r))
        o.append(y/12)
    return env(np.stack(o,1)*a,min(3,d*.4),min(2,d*.3))
def nivel(x,db): # fala no volume pedido, medido só onde há voz, com compressão leve
    k=int(.02*SR); e=np.sqrt(np.add.reduceat((x**2).mean(1),np.arange(0,len(x),k))/k); q=e[e>e.max()*.12]; ref=np.sqrt((q**2).mean()); en=np.maximum(np.convolve(e,np.ones(5)/5,'same'),ref*.1); g=np.clip((en/ref)**-.35,.6,1.8)
    return x*np.interp(np.arange(len(x)),np.arange(len(e))*k,g)[:,None]*10**(db/20)/ref
def rev(x): return x[::-1].copy()
# ---- cama: vento, drone e o projetor
put(auto(loop('wind',FIM),0,[(0,0),(3,.35),(5,.5),(44,.42),(68,.4),(80.3,.6),(80.36,0),(82.4,0),(82.8,.45),(87.3,.4),(88.3,.3),(95,.0),(105.4,0),(106.4,.45),(111.1,.45),(111.16,0),(FIM,0)]),0,.55)
put(auto(loop('drone',FIM),0,[(0,0),(4,.25),(16.6,.55),(17,.3),(27.8,.6),(33.8,.2),(33.9,0),(35,.35),(44.6,.9),(44.65,.15),(54,.7),(54.05,.2),(61,.6),(68.8,.75),(80.3,1.1),(80.36,0),(82.6,0),(85.8,.55),(85.9,.0),(87.3,0),(88,.8),(94.9,.9),(94.96,0),(FIM,0)]),0,.55)
put(auto(loop('projector',9),0,[(0,0),(.4,.5),(4.6,.4),(6.5,.10),(9,0)]),0,.5)
put(auto(loop('projector',10,2),17,[(17,.0),(17.1,.35),(19.8,.3),(21,0)]),17,.4)
m=load('music'); put(auto(env(m[int(8*SR):int(72*SR)].copy(),4,2),5,[(5,0),(9,.5),(33.8,.45),(33.9,0),(35,.45),(44.6,.6),(44.65,.0),(54.6,.0),(56,.55),(68.7,.7),(69,.3)]),5,.42)
for t,d,b,a in ((5,12,110,.16),(20.2,8,103.8,.20),(34.6,10,98,.22),(54.4,14.2,92.5,.26),(82.6,3.2,116,.22),(105.8,5.3,123,.26)): put(cluster(d,b,a),t)
# ---- impactos nos cortes
for t,g in ((5.0,.35),(12.2,.45),(17.05,.5),(23.9,.45),(41.1,.75),(61.9,.6)): put(boom(noise=.25),t,g*.7,rev=.3)
put(env(rev(boom(2.2)),.4,.01),3.0,.30); put(env(rev(boom(2.0)),.4,.01),39.1,.45); put(env(rev(boom(1.8)),.4,.01),52.3,.4)
# ---- cenas
put(seg('crows',0,4),7.2,.18,.6,rev=.4); put(seg('creak',0,4),13.4,.35,-.5,rev=.5); put(seg('branchfall',0,4),14.9,.30,.7,rev=.5)
put(seg('creak'),21.0,.4,.3,rev=.4)
put(auto(seg('breath_monster',0,4.6),23.4,[(23.4,0),(24.2,.9),(27.4,1.0),(27.8,0)]),23.4,.85,-.85)                      # a respiração ao lado do microfone
for k,t in enumerate(np.arange(28.35,31.4,.99/1)): put(seg(f'step{k%10}'),t,.75,-.12+.24*(k%2)); 
put(seg('twig1'),30.3,.4,.4); put(seg('breath_player',0,5.6),28.2,.30)
for t,g in ((31.75,.95),(32.35,1.05)): put(seg(f'mstep{int(t*7)%8}'),t,g,.75,rev=.5)                                     # dois passos a mais
put(seg('twig4'),32.42,.6,.8,rev=.4); put(env(rev(boom(1.3)),.3,.004),32.55,.7)
put(seg('creak',.2,4),39.0,.55,.3,rev=.5); put(seg('stinger'),41.08,.50,rev=.2); put(seg('twig2'),42.6,.5,-.4,rev=.4)
K=load('knocks')[int(.735*SR):int(1.45*SR)].copy(); K=env(K,.002,.3)
for i in range(3): put(K,44.9+i*.52-.0,.55,-.5,rev=.9)
for i in range(3): put(speed(K,.82),52.35+i*.42,2.1,.25,rev=.5); put(boom(1.2,80,38,.2),52.35+i*.42,.35)
put(seg('creak',0,5),48.6,.5,.2,rev=.4); put(seg('drag',0,4),50.0,.22,.1,rev=.3)
for t,g in ((56.2,.4),(57.9,.55),(59.3,.7)): put(seg(f'mstep{int(t)%8}'),t,g,-.3,rev=.6)
put(seg('breath_monster',2,8),55.4,.32,-.4,rev=.3); put(seg('twig0'),55.5,.4,-.4,rev=.4)
H=load('heart')
def beat(t,g): 
    b=np.sin(2*np.pi*np.cumsum(48+30*np.exp(-tt(.3)*26))/SR)*np.exp(-tt(.3)*13); put(np.tanh(b*2),t,g); put(np.tanh(b*2),t+.19,g*.7)
t=54.8; 
while t<80.3: beat(t,np.interp(t,[54.8,68,80],[.22,.38,.75])); t+=np.interp(t,[54.8,68,80],[1.25,1.0,.42])
# ---- contagem
ons=[0,1.18,2.43,3.49,4.60,5.68,6.85,8.05,9.13]; end=[.68,1.87,3.02,4.22,5.33,6.40,7.70,8.58,9.70]
for i,(t,a,b) in enumerate(zip(CONTAGEM,ons,end)):
    x=nivel(seg('a_count',max(0,a-.02),b,.01,.08),-19+.85*i); put(x,t+.10,1,0,V,rev=.45); put(speed(x,.5),t+.10,.07+.035*i,0,V,rev=.4)   # por baixo, a voz dele
    put(boom(2.2,70,30,.35),t,.34+.055*i,rev=.2)
put(riser(11.5,1.5),68.85,.50); put(seg('flies',0,3.1),70.6,.4,-.3); put(seg('squelch',0,1.5),70.8,.4,-.3); put(seg('animal',0,1.6),72.25,.35); put(seg('creak',.5,2),73.7,.5,.4)
put(seg('rustle',0,1.4),76.25,.7,-.3)
for k in range(7): put(seg(f'mstep{k}'),77.4+k*.155,.55+.09*k,.2-.05*k)
put(seg('breath_monster',1,2.2),77.4,.45); put(seg('tear',0,1),78.6,.6); put(seg('bone2'),78.72,1.1); put(auto(seg('shriek',0,.86,.02,.004),79.5,[(79.5,.25),(80.0,.35),(80.2,1.2)]),79.5,.95)
# ---- silêncio, depois a lanterna
t=tt(2.4); put(np.sin(2*np.pi*6100*t)*.010*np.exp(-t*1.2),80.36); put(seg('breath_player',1,6),81.2,.42); put(seg('static',0,1.2,.05,.2),82.55,.12)
for q in (85.66,85.72,85.85): put(seg('click'),q,.5)
put(seg('breath_monster',3,4.5,.3,.004),85.95,.95,.7); put(seg('mstep3'),86.55,.9,.3,rev=.2); put(seg('click'),87.28,.7)
put(seg('stinger'),87.32,1.0); put(seg('shriek'),87.34,1.1); put(boom(3,75,30,.8),87.32,.95)
# ---- captura
for t,f,g in ((88.4,'bone0',.9),(89.15,'squelch',.9),(89.9,'bone4',1.0),(90.55,'bone2',1.0),(90.78,'tear',1.2),(91.2,'bone3',1.0),(91.68,'squelch',1.2),(92.6,'bodyfall',1.3),(93.3,'bone1',1.0),(93.4,'tear',.7)): put(seg(f,0,1.6),t,g,rng.uniform(-.4,.4),rev=.15)
for q in (88.35,89.15,89.85,90.75,91.65,92.45,93.25): put(boom(1.5,85,34,.7),q,.6)
put(seg('breath_monster',0,1.7,.05,.004),93.25,1.0); put(riser(6.6,1.2),88.3,.7); put(seg('shriek',.1,1.2,.02,.004),93.85,.7)
# ---- título e última cena
put(boom(6,58,24,.7),99.95,1.15,rev=.5); put(speed(seg('stinger'),.5),99.95,.40,rev=.4); put(cluster(5.4,69.3,.35),99.9); put(auto(loop('projector',6),99.9,[(99.9,.3),(104,.25),(105.3,0)]),99.9,.4)
put(seg('breath_player',0,5.2),105.9,.34); put(auto(seg('breath_monster',0,3),108.3,[(108.3,0),(109.6,.9),(111.1,1.1)]),108.3,.9,.0); put(seg('twig2'),108.35,.6,0,rev=.2)
put(riser(1.6,1.6),109.55,.9); put(seg('shriek',.05,.42,.01,.004),110.75,.9)
x=load('assets/audio_src/TEN.mp3')[int(.46*SR):].copy(); x=env(x,.01,.1); x=x/np.abs(x).max()*.8; put(x,112.3,.95,0,V,rev=.35); put(speed(x,.5),112.3,.45,0,V,rev=.4)
# ---- vozes
ALVO={'a_turn':-20,'m_light':-18.5,'c_no':-16,'c_arm':-17}
for f,t,a,b,g,r,_ in FALAS: put(nivel(seg(f,a,b,.02,.08),ALVO.get(f,-19.5)),t,1,0,V,rev=r)
# ---- reverberação (mata: difusa e escura)
n=int(3.2*SR); t=tt(3.2); m=1
while m<N+n: m*=2
wet=np.zeros((N,2))
for c in (0,1):
    ir=filt(rng.standard_normal(n),180,3400,2)*np.exp(-t*2.1)*(1-np.exp(-t*60)); ir/=np.sqrt((ir**2).sum()); wet[:,c]=np.fft.irfft(np.fft.rfft(RV[:,c],m)*np.fft.rfft(ir,m),m)[:N]
def gate(x,cuts):
    for a,b in cuts: i,j=int(a*SR),int(b*SR); x[i:j]*=np.linspace(1,0,min(j-i,int(.35*SR))).tolist()+[0]*(max(0,j-i-int(.35*SR))) if x.ndim==1 else np.concatenate([np.linspace(1,0,min(j-i,int(.35*SR))),np.zeros(max(0,j-i-int(.35*SR)))])[:,None]
    return x
wet=gate(wet,[(80.4,82.2)]); L=gate(L,[(80.37,81.1),(94.97,95.6),(111.17,112.2)])   # silêncio seco depois dos golpes
# a cama abaixa sob as falas
k=int(.05*SR); e=np.abs(V).max(1); e=np.maximum.reduceat(e,np.arange(0,N,k)); s=np.zeros(len(e)); q=0
for i,v in enumerate(e): q=max(v,q*.86); s[i]=q
duck=np.interp(np.arange(N),np.arange(len(s))*k,1-.50*np.clip(s*3,0,1)); duck[int(87.2*SR):int(95*SR)]=.85
base=filt(L,24,None,2)*duck[:,None]*.80+wet*.55
if '--vozes' in sys.argv:
    B=filt(base,250,5000)
    for f,t,a,b,*_ in FALAS+[('conta'+str(i+1),q+.1,0,.6) for i,q in enumerate(CONTAGEM)]+[('ten',112.35,0,.5)]:
        i,j=int(t*SR),int((t+b-a)*SR); r=lambda x:20*np.log10(np.sqrt((x[i:j]**2).mean())+1e-6); print(f'{f:9s} {t:6.1f}s voz {r(V):4.0f}  fundo(250-5k) {r(B):4.0f}  folga {r(V)-r(B):4.0f} dB')
mix=filt(L,24,None,2)*duck[:,None]*.80+V*1.0+wet*.55
mix=np.tanh(mix*1.05)*.94; mix=mix[:int(FIM*SR)]
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-c:a','pcm_s24le',sys.argv[1]],input=mix.astype(np.float32).tobytes(),check=True)
