"""Baixa as gerações da ElevenLabs, recorta as falas/efeitos e aplica tratamento. Uso: build_audio.py saida status1.json ..."""
import sys,json,os,subprocess,urllib.request,re
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from lines import L
out=sys.argv[1]; raw=out+'_src'; os.makedirs(out,exist_ok=True); os.makedirs(raw,exist_ok=True)
SR=44100
def key(p):
    m=re.match(r'([A-Z_]+):',p)
    if m: return m[1]
    for k,s in {"E0":"Ruth, it's Elias","R0":"Copy, Elias","E1":"where they parked","E2":"Three reels","E3":"AAAA","R1":"old crew camp","M1":"Turn off your light","V1":"Scene one","T1":"Sound test","A1":"Elias, over here","WIND":"Night pine forest","MUSIC":"horror film score, instrumental"}.items():
        if s in p: return k
G={}
for f in sys.argv[2:]:
    t=open(f).read(); d=json.loads(t[t.index('{'):])
    for m in d['media']:
        k=key(m['prompt'])
        if not k: continue
        p=f'{raw}/{k}.mp3'
        if not os.path.exists(p):
            assert m['url'].startswith('https://elevenlabsusercontent.com/')
            open(p,'wb').write(urllib.request.urlopen(m['url'],timeout=60).read())
        if m.get('words') or not os.path.exists(f'{raw}/{k}.json'): json.dump(m.get('words',[]),open(f'{raw}/{k}.json','w'))
        G[k]=p
for f in os.listdir(raw):
    if f.endswith('.mp3'): G[f[:-4]]=f'{raw}/{f}'
def load(p,ch=1): return np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',p,'-ac',str(ch),'-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout,np.float32).reshape(-1,ch)
def save(name,x,ch=1,flt=None,peak=.85):
    x=x/max(1e-6,np.abs(x).max())*peak
    a=['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac',str(ch),'-i','-']
    if flt:a+=['-af',flt]
    subprocess.run(a+['-ar',str(SR),'-ac',str(ch),'-c:a','pcm_s16le',f'{out}/{name}.wav'],input=x.astype(np.float32).tobytes(),check=True)
def fade(x,a=.005,b=.04):
    x=x.copy();n=min(len(x)//2,int(a*SR));m=min(len(x)//2,int(b*SR));x[:n]*=np.linspace(0,1,n)[:,None];x[-m:]*=np.linspace(1,0,m)[:,None];return x
FX={'dry':'highpass=f=70','radio':'highpass=f=420,lowpass=f=2900,acrusher=bits=9:mix=0.3:mode=log,alimiter=limit=0.8,volume=0.9','tape':'highpass=f=160,lowpass=f=4600,vibrato=f=0.8:d=0.06,alimiter=limit=0.8',
'mimic':'asetrate=40500,aresample=44100,highpass=f=300,lowpass=f=3200,tremolo=f=5:d=0.25,aecho=0.8:0.6:45|110:0.35|0.22','far':'highpass=f=180,lowpass=f=5200,aecho=0.8:0.55:90|210|380:0.3|0.2|0.12'}
def segs(words):
    r=[[]];tag=None
    for w in words:
        t=w['text']
        if tag is None and t.startswith('['): tag=''
        if tag is not None:
            tag+=' '+t
            if t.endswith(']'):
                if 'long pause' in tag and r[-1]: r.append([])
                tag=None
            continue
        r[-1].append(w)
    return [s for s in r if s]
def silent(x,texts):
    # sem tempo por palavra: escolhe por PD as pausas longas mais proximas da proporcao de texto
    h=441;e=np.sqrt((x[:len(x)//h*h,0].reshape(-1,h)**2).mean(1));e=np.convolve(e,np.ones(5)/5,'same');q=e<e.max()*.03
    sil=[];i=0
    while i<len(q):
        if q[i]:
            j=i
            while j<len(q) and q[j]: j+=1
            if j-i>=25: sil.append((i*.01,j*.01))
            i=j
        else:i+=1
    T=len(x)/SR; tot=sum(map(len,texts)); n=len(texts); best={(-1,-1):(0,[])}
    for k in range(n-1):
        nb={}
        for (pk,pi),(c,path) in best.items():
            t0=sil[pi][1] if pi>=0 else 0
            for i in range(pi+1,len(sil)):
                d=sil[i][0]-t0; w=len(texts[k])/tot*T
                cc=c+((d-w)/w)**2*2-(sil[i][1]-sil[i][0])*1.6
                if (k,i) not in nb or cc<nb[(k,i)][0]: nb[(k,i)]=(cc,path+[i])
        best=nb
    def fin(v): i=v[1][-1]; w=len(texts[-1])/tot*T; return v[0]+((T-sil[i][1]-w)/w)**2*2
    p=min(best.values(),key=fin)[1]; a=[0]+[sil[i][1]-.1 for i in p]; b=[sil[i][0]-.2 for i in p]+[T-.35]
    return [[{'start':u+.12,'end':v}] for u,v in zip(a,b)]
cache={}
for (k,grp,i,tr,sp,en,pt) in L:
    if grp not in cache: cache[grp]=(load(G[grp]),segs(json.load(open(f'{raw}/{grp}.json'))))
    if not cache[grp][1]: cache[grp]=(cache[grp][0],silent(cache[grp][0],[l[5] for l in L if l[1]==grp])); print(grp,'recorte por silencio')
    x,S=cache[grp]; n=len([l for l in L if l[1]==grp])
    if i==0: print(grp,'segmentos',len(S),'esperado',n)
    s=S[i]; a=s[0]['start']-.12; b=s[-1]['end']+.35
    if i+1<len(S): b=min(b,S[i+1][0]['start']-.05)
    if i: a=max(a,S[i-1][-1]['end']+.02)
    if k in('c_arm',): a=S[i-1][-1]['end']+.2
    # recua ate o silencio que antecede a frase, para nao cortar a primeira silaba
    H=SR//100;E=lambda t:float(np.sqrt((x[int(t*SR):int(t*SR)+H]**2).mean()));q=float(np.abs(x).max())*.012;t=max(a,0)
    if E(t)>q:
        while t>max(a-.4,0) and E(t)>q: t-=.01
        print(k,'inicio recuado %.2f s'%(a-t)); a=t-.01
    save(k,fade(x[int(max(a,0)*SR):int(b*SR)]),1,FX['tape'] if k=='a_last' else FX[tr])
# efeitos com varias batidas: separa por energia
def split(k,name,maxn,minl=.12,maxl=1.2,gap=.12):
    x=load(G[k]);h=441;e=np.sqrt((x[:len(x)//h*h,0].reshape(-1,h)**2).mean(1));e=np.convolve(e,np.ones(5)/5,'same')
    th=max(np.percentile(e,35)*2.2,e.max()*.07);on=e>th;ev=[];i=0
    while i<len(on):
        if on[i]:
            j=i;q=0
            while j<len(on) and q<gap*100 and j-i<maxl*100: q=0 if on[j] else q+1; j+=1
            if (j-i)*.01>=minl: ev.append((e[i:j].max(),i,j))
            i=j
        else:i+=1
    ev=sorted(ev,reverse=True)[:maxn]
    for n,(p,i,j) in enumerate(ev): save(f'{name}{n}',fade(x[max(0,i*h-900):j*h+2000]),peak=.8)
    print(k,'->',len(ev),name)
split('STEPS_WALK','step',10,maxl=.7);split('STEPS_MONSTER','mstep',8,maxl=1.3);split('TWIGS','twig',6);split('BONES','bone',5)
for k in ['KNOCKS','CREAK','BRANCHFALL','ANIMAL','CROWS','RUSTLE','SHRIEK','STINGER','TEAR','BODYFALL','DRAG','PICKUP','CLICK','SQUELCH','BREATH_PLAYER','BREATH_MONSTER','HEART','PROJECTOR','STATIC','FLIES']:
    x=load(G[k]); save(k.lower(),x if k in('BREATH_PLAYER','BREATH_MONSTER','HEART','PROJECTOR','STATIC','FLIES') else fade(x))
for k in ['WIND','DRONE','MUSIC']:
    if k in G: save(k.lower(),load(G[k],2),2,peak=.8)
with open(os.path.join(out,'..','subtitles.tsv'),'w') as f:
    for l in L: f.write('\t'.join((l[0],l[4],l[5],l[6]))+'\n')
print(len(os.listdir(out)),'wavs')
