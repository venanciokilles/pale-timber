"""Malhas enxutas para o traçado de raios (roda depois de bake_lod.py):
  blender -b --python tools/bake_fast.py -- arvore antigo.pak saida.npz pine_a ...
  blender -b --python tools/bake_fast.py -- planta saida.npz grass_0 ...
  python3 tools/bake_fast.py juntar antigo.pak novo.pak *.npz
Agulhas com metade dos triângulos, galhos distantes sem lascas e versão leve do capim e das mudas.
Triângulos finos e tortos são partidos ao meio: a caixa de cada um encolhe e o raio testa menos coisa à toa."""
import sys,os,struct,numpy as np
D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D);from pak import VT,octn;import bake_lod;from bake_lod import OPQ,sub,decim,opaque,pieces,thin
def ler(f):
    b=np.memmap(f,np.uint8,'r');h=struct.unpack('<8I',b[4:36].tobytes());p=36+20*h[0];R=lambda o,n:b[o:o+n].tobytes();P={}
    for i in range(h[1]): r=R(p,64);P[r[:32].split(b'\0')[0].decode()]=struct.unpack('<II6f',r[32:]);p+=64
    G=[struct.unpack('<5I',R(p+20*i,20)) for i in range(h[2])];p+=20*h[2]+40*h[6];ip=p+h[3]*24
    def geom(k): m,v0,nv,i0,ni=G[k];return m,np.frombuffer(R(p+v0*24,nv*24),VT),np.frombuffer(R(ip+i0*4,ni*4),np.uint32).reshape(-1,3).astype(np.int64)
    return P,G,geom
def octd(n):
    e=n.astype(np.float32)/32767;z=1-np.abs(e).sum(1);o=e.copy();m=z<0;s=np.where(e>=0,1,-1);o[m]=((1-np.abs(e[:,::-1]))*s)[m];r=np.column_stack([o,z]);return r/np.maximum(np.linalg.norm(r,axis=1,keepdims=True),1e-9)
def sah(p): e=p.max(1)-p.min(1);return e[:,0]*e[:,1]+e[:,1]*e[:,2]+e[:,2]*e[:,0]
def partir(v,t,k):
    """bisseta a maior aresta dos triângulos de caixa grande até somar k vezes a contagem original"""
    lim=int(len(t)*k);t=t.astype(np.int64)
    while len(t)<lim:
        p=v['p'][t];s=sah(p);e=np.linalg.norm(np.roll(p,-1,1)-p,axis=2);n=min(max(len(t)//6,1),lim-len(t));q=np.argpartition(-s,n-1)[:n];q=q[(e[q].max(1)>.02)]
        if not len(q): break
        i=e[q].argmax(1);r=np.arange(len(q));a=t[q,i];b=t[q,(i+1)%3];c=t[q,(i+2)%3];w=np.zeros(len(q),VT);w['p']=(v['p'][a]+v['p'][b])*.5;w['uv']=(v['uv'][a].astype(np.float32)+v['uv'][b])*.5;w['n']=octn(octd(v['n'][a])+octd(v['n'][b]));w['c']=(v['c'][a].astype(np.uint16)+v['c'][b])//2
        m=len(v)+r;v=np.concatenate([v,w]);K=np.ones(len(t),bool);K[q]=False;t=np.concatenate([t[K],np.column_stack([a,m,c]),np.column_stack([m,b,c])])
    u,i=np.unique(v[t.ravel()],return_inverse=True);return u,i.reshape(-1,3).astype(np.uint32)
def une(gs):
    v=[];t=[];n=0
    for a,b in gs: v.append(a);t.append(b+n);n+=len(a)
    v=np.concatenate(v);t=np.concatenate(t);u,i=np.unique(v,return_inverse=True);return u,i.ravel()[t]
def recorte(m,v,t,a):
    op,em=opaque(a,v,t.astype(np.int64));mx=~op&~em;o=[]
    if op.any(): o.append((m|OPQ,)+sub(v,t[op]))
    if mx.any(): o.append((m,)+sub(v,t[mx]))
    return o
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:];d={}
    def grava(nome,gs):
        for i,(m,v,t) in enumerate(gs): d[f'{nome}|{i}|v']=v;d[f'{nome}|{i}|t']=t.astype(np.uint32);d[f'{nome}|{i}|m']=m
        print(nome,sum(len(g[2]) for g in gs),'tris','caixa %.1f'%sum(sah(g[1]['p'][g[2]]).sum() for g in gs),flush=True)
    if a[0]=='arvore':
        mats,_,_,alpha=bake_lod.world();P,G,geom=ler(a[1])
        for n in a[3:]:
            L={}
            for l in '012':
                g0,c=P[f'{n}~{l}c'][:2];L[l]=[geom(k) for k in range(g0,g0+c)]
            fol=lambda g:mats[g[0]&~OPQ][2]&1;outros=[g for g in L['0'] if not fol(g)];ag=[g for g in L['0'] if fol(g)]
            for l,(rt,kg,ka) in {'0':(.45,1.5,1.0),'1':(.45,1.5,1.15),'2':(.50,1.3,1.4)}.items():
                o=[(m,)+partir(v,t,kg) for m,v,t in outros];F=[g for g in L[l] if fol(g)]
                if F:
                    m=F[0][0]&~OPQ;v,t=une([(g[1],g[2]) for g in F]);v,t=decim(v,t,rt)
                    if l=='0': o+=[(q,)+(partir(x,y,ka) if ka>1 else (x,y)) for q,x,y in recorte(m,v,t,alpha(m))]
                    else: o.append((m|OPQ,)+partir(v,t,ka))
                grava(f'{n}~{l}c',o)
        np.savez(a[2],**d)
    elif a[0]=='planta':
        mats,pr,geom,alpha=bake_lod.world()
        for n in a[2:]:
            g0,c=pr[n];per=[];longe=[]
            for k in range(g0,g0+c):
                m,v,t=geom(k)
                if not mats[m][2]&1: per.append((m|OPQ,v,t));longe.append((m|OPQ,)+decim(v,t,.35));continue
                A=alpha(m);per+=recorte(m,v,t,A);r=.5 if len(t)<4000 else .16;v2,t2=decim(v,t,r);longe+=[(q,)+partir(x,y,1.2) for q,x,y in recorte(m,v2,t2,A)]
            grava(n,per);grava(n+'~f',longe)
        np.savez(a[1],**d)
    else:
        P,G,geom=ler(a[1]);N={}
        for f in a[3:]:
            z=np.load(f)
            for n in dict.fromkeys(k.rsplit('|',2)[0] for k in z.files): N[n]=[(int(z[f'{n}|{i}|m']),z[f'{n}|{i}|v'],z[f'{n}|{i}|t']) for i in range(sum(k.startswith(n+'|') and k.endswith('|m') for k in z.files))]
        O=[];gg=[];nv=ni=0;Vs=[];Is=[]
        for n in list(P)+[k for k in N if k not in P]:
            gs=N[n] if n in N else [geom(k) for k in range(P[n][0],P[n][0]+P[n][1])];g0=len(gg);lo=np.full(3,9e9);hi=-lo
            for m,v,t in gs:
                t=np.asarray(t,np.uint32).ravel();gg.append((m,nv,len(v),ni,len(t)));Vs.append(v.tobytes());Is.append(t.tobytes());nv+=len(v);ni+=len(t);lo=np.minimum(lo,v['p'].min(0));hi=np.maximum(hi,v['p'].max(0))
            O.append((n,g0,len(gg)-g0,lo,hi))
        with open(a[2],'wb') as f:
            f.write(b'PTPK'+struct.pack('<8I',0,len(O),len(gg),nv,ni,0,0,0))
            for n,g,c,lo,hi in O: f.write(n.encode()[:31].ljust(32,b'\0')+struct.pack('<II6f',g,c,*lo,*hi))
            for g in gg: f.write(struct.pack('<5I',*g))
            for x in Vs+Is: f.write(x)
        print(a[2],len(O),'modelos',ni//3000,'mil tris')
