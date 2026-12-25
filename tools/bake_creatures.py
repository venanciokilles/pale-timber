"""Roda dentro do Blender: esculpe por SDF + OpenVDB o monstro, a vítima, cadáveres, animais e objetos -> creatures.pak"""
import sys,os,numpy as np,openvdb as vdb,time
argv=sys.argv[sys.argv.index('--')+1:]; sys.path.insert(0,argv[1]); from pak import *
rng=np.random.default_rng(13); K=Pak(); V=lambda *a:np.array(a,np.float32)
# ---------- ruído ----------
def h3(i): 
    n=(i[:,0]*374761393+i[:,1]*668265263+i[:,2]*2147483647%4294967291).astype(np.int64)&0xffffffff; n=((n^(n>>13))*1274126177)&0xffffffff; return ((n^(n>>16))&0xffff)/65535.
def noise(p):
    i=np.floor(p).astype(np.int64);f=p-i;f=f*f*(3-2*f);r=0
    for c in range(8):
        o=np.array([c&1,c>>1&1,c>>2&1]);r=r+h3(i+o)*np.prod(np.where(o,f,1-f),1)
    return r
def fbm(p,o=4): return sum(noise(p*2**k+k*17.3)*.5**(k+1) for k in range(o))/(1-.5**o)
# ---------- escultor ----------
class S:
    def __init__(s,lo,hi,h): s.g=1.;s.h=h;s.lo=V(*lo);n=np.ceil((V(*hi)-s.lo)/h).astype(int);s.d=np.full(n,9.,np.float32)
    def win(s,a,b,m):
        i0=np.maximum(((a-m-s.lo)/s.h).astype(int),0);i1=np.minimum(((b+m-s.lo)/s.h).astype(int)+2,s.d.shape);sl=tuple(slice(u,max(u,w)) for u,w in zip(i0,i1))
        ax=[s.lo[k]+np.arange(sl[k].start,sl[k].stop,dtype=np.float32)*s.h for k in range(3)];return sl,np.meshgrid(*ax,indexing='ij',sparse=True)
    def mix(s,sl,d,k,op):
        o=s.d[sl]
        if op=='-': d=-d;h=np.clip(.5+.5*(d-o)/max(k,1e-5),0,1);s.d[sl]=o+(d-o)*h+k*h*(1-h)
        else: h=np.clip(.5+.5*(o-d)/max(k,1e-5),0,1);s.d[sl]=o+(d-o)*h-k*h*(1-h)
    def cone(s,a,b,ra,rb=None,k=.02,op='+'):
        rb=(ra if rb is None else rb)*s.g;ra=ra*s.g;a=np.asarray(a,np.float32);b=np.asarray(b,np.float32);m=max(ra,rb)+k*1.5+s.h*4;sl,(x,y,z)=s.win(np.minimum(a,b),np.maximum(a,b),m)
        ab=b-a;t=np.clip(((x-a[0])*ab[0]+(y-a[1])*ab[1]+(z-a[2])*ab[2])/max(ab@ab,1e-9),0,1);d=np.sqrt((x-a[0]-ab[0]*t)**2+(y-a[1]-ab[1]*t)**2+(z-a[2]-ab[2]*t)**2)-(ra+(rb-ra)*t);s.mix(sl,d,k,op)
    def ell(s,c,r,k=.02,op='+',R=None):
        c=np.asarray(c,np.float32);r=np.asarray(r,np.float32)*np.array([s.g,1+(s.g-1)*.25,s.g],np.float32);m=k*1.5+s.h*4;q=np.full(3,r.max()) if R is not None else r;sl,(x,y,z)=s.win(c-q,c+q,m);x=x-c[0];y=y-c[1];z=z-c[2]
        if R is not None: x,y,z=R[0,0]*x+R[1,0]*y+R[2,0]*z,R[0,1]*x+R[1,1]*y+R[2,1]*z,R[0,2]*x+R[1,2]*y+R[2,2]*z
        a=np.sqrt((x/r[0])**2+(y/r[1])**2+(z/r[2])**2);b=np.sqrt((x/r[0]**2)**2+(y/r[1]**2)**2+(z/r[2]**2)**2);s.mix(sl,a*(a-1)/np.maximum(b,1e-4),k,op)
    def path(s,pts,ra,rb=None,k=.01,op='+'):
        rb=ra if rb is None else rb;n=len(pts)-1
        for i in range(n): s.cone(pts[i],pts[i+1],ra+(rb-ra)*i/n,ra+(rb-ra)*(i+1)/n,k,op)
    def mesh(s,adapt=0.):
        g=vdb.FloatGrid(.05);g.copyFromArray(np.clip(s.d,-.05,.05));g.transform=vdb.createLinearTransform(1.)
        p,t,q=g.convertToPolygons(0.,adapt);p=(np.asarray(p,np.float32)*s.h+s.lo).astype(np.float32);q=np.asarray(q,np.int64);T=np.concatenate([q[:,[0,2,1]],q[:,[0,3,2]]]) if len(q) else np.zeros((0,3),int)
        if len(t): T=np.concatenate([T,np.asarray(t,np.int64)[:,[0,2,1]]])
        n=norms(p,T);i=np.clip(((p+n*s.h*1.5-s.lo)/s.h).astype(int),0,np.array(s.d.shape)-1)
        if np.mean(s.d[tuple(i.T)]>0)<.5: T=T[:,::-1]
        return p,T
def biggest(p,T):
    # joga fora pedaços soltos no ar: fica só a maior peça ligada
    l=np.arange(len(p));E=np.concatenate([T[:,[0,1]],T[:,[1,2]]])
    for _ in range(200):
        m=np.minimum(l[E[:,0]],l[E[:,1]]);k=l.copy();np.minimum.at(k,l[E[:,0]],m);np.minimum.at(k,l[E[:,1]],m)
        while True:
            k2=k[k]
            if (k2==k).all(): break
            k=k2
        if (k==l).all(): break
        l=k
    c=np.bincount(l,minlength=len(p));ok=l==c.argmax();re=np.cumsum(ok)-1;return p[ok],re[T[ok[T[:,0]]]]
def soften(sk,p,T,sel,it):
    # espalha os pesos pela malha, para a pele esticar em vez de rasgar em abas
    e=T[sel[T].all(1)];ids=np.flatnonzero(sel);re=np.full(len(p),-1);re[ids]=np.arange(len(ids));e=re[e];a=np.concatenate([e[:,0],e[:,1],e[:,2]]);b=np.concatenate([e[:,1],e[:,2],e[:,0]]);a,b=np.concatenate([a,b]),np.concatenate([b,a]);n=len(ids);dg=np.maximum(np.bincount(a,minlength=n),1)
    bs=np.unique(sk['b'][ids]);W=np.zeros((len(bs),n));
    for j in range(4): np.add.at(W,(np.searchsorted(bs,sk['b'][ids,j]),np.arange(n)),sk['w'][ids,j]/255.)
    W=W[(use:=W.max(1)>0)];bs=bs[use];hold=np.ones(n,bool);full=np.bincount(T.ravel(),minlength=len(p))[ids];hold=np.bincount(e.ravel(),minlength=n)<full
    for _ in range(it):
        for k in range(len(bs)): w=np.bincount(a,W[k][b],n)/dg;W[k]=np.where(hold,W[k],w)
    o=np.argsort(-W,axis=0)[:4] if len(bs)>=4 else np.argsort(-W,axis=0);w=np.take_along_axis(W,o,0);w/=w.sum(0);q=np.round(w*255).astype(int);q[0]+=255-q.sum(0)
    B4=np.zeros((n,4),np.uint8);W4=np.zeros((n,4),np.uint8);B4[:,:len(o)]=bs[o].T;W4[:,:len(o)]=np.clip(q,0,255).T;sk['b'][ids]=B4;sk['w'][ids]=W4;return sk
def norms(p,T):
    f=np.cross(p[T[:,1]]-p[T[:,0]],p[T[:,2]]-p[T[:,0]]);n=np.zeros_like(p)
    for k in range(3):
        for a in range(3): n[:,a]+=np.bincount(T[:,k],f[:,a],len(p))
    return (n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)).astype(np.float32)
def curv(p,T,n):
    # concavidade aproximada: laplaciano projetado na normal
    a=np.zeros_like(p);c=np.zeros(len(p))
    for i,j in((0,1),(1,2),(2,0)):
        for u,w in((i,j),(j,i)):
            c+=np.bincount(T[:,u],minlength=len(p))
            for k in range(3): a[:,k]+=np.bincount(T[:,u],p[T[:,w],k],len(p))
    d=((a/np.maximum(c,1)[:,None]-p)*n).sum(1)
    for _ in range(3): 
        e=np.zeros(len(p));
        for i,j in((0,1),(1,2),(2,0)): e+=np.bincount(T[:,i],d[T[:,j]],len(p))+np.bincount(T[:,j],d[T[:,i]],len(p))
        d=.4*d+.6*e/np.maximum(c,1)
    return d
def lerp(a,b,t): return a+(b-a)*np.clip(t,0,1)[:,None]
def col(c): return np.clip(c*255,0,255).astype(np.uint8)
def pack(p,T,rgb,a=1.): n=norms(p,T);return verts(p,n,None,col(np.c_[rgb,np.broadcast_to(a,(len(p),))])),T
TYPES=dict(monster=1,flesh=2,cloth=3,bone=4,gore=5,fur=6,metal=7,wood=8,canvas=9,glow=10,eye=11,paper=12)
M={k:K.mat(flags=4|(8 if k=='metal' else 0)|(16 if k=='glow' else 0)|v<<8,rough=r) for (k,v),r in zip(TYPES.items(),[.55,.6,.9,.65,.25,.95,.5,.85,.9,1.,.08,.9])}
def skin(p,bones,seg,allow=None,pw=5,tight=.02):
    """pesos pela distância aos segmentos dos ossos"""
    D=[]
    for i,(a,b,r) in enumerate(seg):
        ab=b-a;t=np.clip((p-a)@ab/max(ab@ab,1e-9),0,1);d=np.linalg.norm(p-a-t[:,None]*ab,axis=1)-r;d=np.maximum(d,0)+tight*.5
        D.append(np.where(allow(i,p),d,9) if allow else d)
    D=np.array(D).T;o=np.argpartition(D,4,1)[:,:4];d=np.take_along_axis(D,o,1);w=1/d**pw;w/=w.sum(1,keepdims=True);w8=np.round(w*255).astype(int);j=w8.argmax(1);w8[np.arange(len(p)),j]+=255-w8.sum(1)
    s=np.zeros(len(p),ST);s['b']=o;s['w']=np.clip(w8,0,255);return s
# ======================= MONSTRO =======================
def monster():
    B=[];ix={}
    def b(n,par,p): ix[n]=len(B);B.append((n,ix[par] if par else -1,V(*p)))
    b('pelvis',None,(0,1.42,0));b('spine1','pelvis',(0,1.56,-.01));b('spine2','spine1',(0,1.74,-.02));b('chest','spine2',(0,1.90,-.02));b('neck','chest',(0,2.13,.0));b('head','neck',(0,2.33,.035));b('jaw','head',(0,2.375,.05))
    for s,n in((1,'L'),(-1,'R')):
        b('uarm'+n,'chest',(s*.212,2.075,-.012));b('farm'+n,'uarm'+n,(s*.455,1.49,-.03));b('hand'+n,'farm'+n,(s*.585,.85,.03))
        for f in range(5):
            if f==0: base=V(s*.570,.795,.070);dr=V(-s*.35,-.75,.62);L=(.075,.085,.07)
            else: base=V(s*(.592+.012*abs(f-2.5)),.710,.087-.036*(f-1));dr=V(s*.10,-1,.16-.12*(f-1)+.02);L=[(.13,.115,.09),(.145,.125,.10),(.14,.12,.095),(.115,.10,.08)][f-1]
            dr=dr/np.linalg.norm(dr);q=base
            for k in range(3): b(f'f{f}{k}{n}','hand'+n if k==0 else f'f{f}{k-1}{n}',q);q=q+dr*L[k]
            ix[f'tip{f}{n}']=q
        b('thigh'+n,'pelvis',(s*.108,1.38,0));b('shin'+n,'thigh'+n,(s*.128,.74,.035));b('foot'+n,'shin'+n,(s*.122,.085,-.02))
    P=lambda n:B[ix[n]][2] if not isinstance(ix[n],np.ndarray) else ix[n]
    s=S((-.86,-.02,-.28),(.86,2.72,.34),.0029)
    # tronco: tórax minúsculo, abdômen afundado
    s.ell((0,1.985,-.015),(.188,.195,.125),.03);s.ell((0,1.70,-.012),(.158,.22,.100),.05);s.ell((0,1.42,0),(.168,.10,.105),.04);s.ell((0,1.70,.088),(.085,.13,.034),.05,'-');s.ell((0,2.085,-.085),(.150,.085,.062),.05)
    for sg in(1,-1):
        s.cone((sg*.02,2.27,-.03),(sg*.185,2.115,-.03),.026,.034,.04);s.path([V(sg*.195,2.05,.035),V(sg*.12,2.015,.088),V(sg*.03,1.985,.098)],.026,.016,.03);s.cone((sg*.165,2.00,-.065),(sg*.085,1.60,-.055),.036,.022,.045);s.cone((sg*.125,1.80,.02),(sg*.115,1.47,.03),.028,.026,.04);s.cone((sg*.030,1.90,.092),(sg*.028,1.50,.074),.017,.014,.02)
    for k in range(9): # costelas
        y=2.10-.034*k;w=.150+.040*np.sin(k/8*2.6+.35);dz=.098+.022*np.sin(k/8*3);pts=[V(sg*w*np.sin(t),y-.055*np.sin(t*.9)*(1+.05*k)+(.02 if t>2.3 else 0)*(t-2.3),-.02-dz*np.cos(t)*1.05) for sg in(1,) for t in np.linspace(.12,2.75 if k<7 else 2.0,11)]
        s.path(pts,.0092,.0076,.011);s.path([p*V(-1,1,1) for p in pts],.0092,.0076,.011)
    s.path([V(0,2.10,.088),V(0,1.98,.104),V(0,1.88,.088)],.012,.007,.012)
    for k in range(20): y=2.30-.047*k;s.ell((0,y,-.128+.085*max(0,(y-2.1)/.2)+.040*max(0,(1.75-y)/.35)),(.009,.012,.017),.012)
    for sg in(1,-1):
        X=lambda a:V(sg*a[0],a[1],a[2])
        s.path([X((.012,2.115,.080)),X((.105,2.140,.068)),X((.205,2.108,-.002))],.012,.013,.014) # clavícula
        s.path([X((.07,2.10,-.130)),X((.145,1.99,-.128)),X((.085,1.88,-.118)),X((.07,2.10,-.130))],.015,.012,.02) # escápula
        s.path([X((.03,1.48,-.070)),X((.115,1.485,-.035)),X((.138,1.445,.035)),X((.085,1.40,.068))],.017,.014,.02);s.g=2.0 # crista ilíaca
        n='L' if sg>0 else 'R';a,e,w=P('uarm'+n),P('farm'+n),P('hand'+n)
        s.ell(a,(.031,.036,.030),.03);s.cone(a,a+(e-a)*.5,.0245,.0215,.022);s.cone(a+(e-a)*.5,e,.0215,.0155,.02);s.ell(a+(e-a)*.38+V(0,0,.012),(.018,.13,.017),.02);s.ell(e+V(0,0,-.012),(.0195,.028,.023),.012)
        s.cone(e,e+(w-e)*.3,.021,.0225,.02);s.cone(e+(w-e)*.3,w,.0215,.0135,.02)
        for q in range(4): o=V((q-1.5)*.017,0,.026*(1 if q%2 else -1));s.cone(e+(w-e)*.25+o*1.2,w+o*.8,.0045,.0035,.006) # tendões
        s.g=1.38;s.ell(w+V(sg*.008,.008,-.012),(.013,.014,.013),.01);k1=[P(f'f{f}0{n}') for f in range(5)];pc=(w+k1[2])/2
        s.ell(pc,(.017,.082,.047),.018)
        for f in range(5):
            j=[P(f'f{f}{k}{n}') for k in range(3)]+[P(f'tip{f}{n}')];s.cone(w+(k1[f]-w)*.3,j[0],.008,.0095,.010)
            for k in range(3): s.cone(j[k],j[k+1],.0098-.0013*k,.0080-.0013*k if k<2 else .0042,.006);s.ell(j[k],(.0122-.0012*k,)*3,.006)
            d=(j[3]-j[2])/np.linalg.norm(j[3]-j[2]);s.cone(j[3]-d*.012+V(sg*.002,0,0),j[3]+d*.030,.0042,.0012,.003) # garra
        s.g=2.05;h,kn,an=P('thigh'+n),P('shin'+n),P('foot'+n)
        s.ell(h,(.040,.05,.042),.035);s.cone(h,h+(kn-h)*.55,.036,.027,.03);s.cone(h+(kn-h)*.55,kn,.027,.0215,.02);s.ell(kn+V(0,.004,.013),(.025,.031,.024),.014);s.ell(kn+V(0,-.05,.012),(.012,.02,.012),.012)
        s.cone(kn,kn+(an-kn)*.32+V(0,0,-.014),.0225,.0245,.02);s.cone(kn+(an-kn)*.32+V(0,0,-.014),an,.0235,.0145,.02);s.cone(kn+V(0,-.06,.014),an+V(0,.02,.014),.007,.006,.012);s.cone(an+V(0,.13,-.022),an+V(0,-.05,-.045),.006,.009,.014)
        s.g=1.5;s.ell(an,(.023,.026,.027),.012);s.ell((sg*.122,.034,-.052),(.022,.027,.027),.02);s.cone(an+V(0,-.02,.01),V(sg*.128,.030,.115),.021,.017,.02)
        for t in range(5):
            tb=V(sg*(.092+.0185*t),.022,.120-.006*t);te=tb+V(sg*(t-1.5)*.006,-.004,.085-.010*t);s.cone(tb,te,.0095,.0065,.008);s.ell(tb+(te-tb)*.5+V(0,.004,0),(.0088,)*3,.005);s.cone(te,te+V(0,-.006,.022),.0045,.0015,.003)
    # pescoço e cabeça
    s.g=1.;s.cone((0,2.08,-.02),(0,2.34,.015),.080,.056,.05)
    for sg in(1,-1): s.path([V(sg*.022,2.12,.078),V(sg*.040,2.23,.052),V(sg*.055,2.375,.005)],.012,.012,.010);s.cone((sg*.10,2.10,-.03),(sg*.02,2.26,-.015),.016,.012,.03)
    s.ell((0,2.27,.064),(.010,.018,.012),.012);s.ell((0,2.53,.012),(.078,.105,.098),.02);s.ell((0,2.445,.050),(.054,.098,.056),.03);s.ell((0,2.565,.085),(.05,.022,.022),.03)
    s.path([V(-.047,2.40,.02),V(-.036,2.352,.068),V(0,2.340,.093),V(.036,2.352,.068),V(.047,2.40,.02)],.0135,.0135,.018)
    for sg in(1,-1):
        s.ell((sg*.050,2.475,.068),(.017,.013,.022),.018);s.ell((sg*.050,2.420,.062),(.016,.034,.026),.022,'-');s.ell((sg*.030,2.512,.104),(.0225,.0205,.030),.012,'-');s.ell((sg*.073,2.55,.035),(.02,.045,.04),.03,'-')
        s.ell((sg*.0065,2.462,.108),(.0042,.0085,.016),.004,'-');s.ell((sg*.076,2.475,-.002),(.006,.018,.012),.01)
    s.cone((0,2.505,.100),(0,2.465,.108),.0065,.0080,.012);s.ell((0,2.392,.105),(.036,.0058,.055),.005,'-');s.ell((0,2.392,.06),(.030,.022,.045),.008,'-')
    for sg in(1,-1): # pálpebras caídas e rugas
        s.path([V(sg*(.030+.0205*np.cos(t)),2.5185+.0075*np.sin(t),.0915-.0065*np.cos(t)**2) for t in np.linspace(.15,3.0,9)],.0052,.0046,.006);s.path([V(sg*(.030+.0195*np.cos(t)),2.5035-.0065*np.sin(t),.0905-.006*np.cos(t)**2) for t in np.linspace(.15,3.0,9)],.0040,.0036,.005)
        for k in range(3): s.path([V(sg*(.034+.004*k),2.492-.012*k,.088-.004*k),V(sg*(.050+.002*k),2.478-.016*k,.076-.005*k)],.0016,.0012,.003)
    for k in range(4): s.path([V(x,2.555+.011*k+.004*np.cos(x*60+k),.098-.006*k-9*x*x) for x in np.linspace(-.04,.04,9)],.0022,.0022,.004)
    # ---- carne: feixes de músculo por cima da massa, sem simetria entre os lados
    s.g=1.;R_=np.random.default_rng(77);strips=[]
    def perp(d):
        d=d/np.linalg.norm(d);x=np.cross(d,V(0,0,1.));x/=np.linalg.norm(x);return x,np.cross(d,x)
    def bundle(a,e,n,ra,rb,w,tw=.5,t0=.02,t1=.98,mid=.35,skip=.12):
        x,z=perp(e-a)
        for i in range(n):
            if R_.random()<skip: continue
            f=2*np.pi*i/n+R_.normal(0,.16);tt=np.linspace(t0+R_.uniform(0,.10),t1-R_.uniform(0,.14),11);wk=w*R_.uniform(.62,1.30);pts=[]
            for t in tt:
                g=f+tw*(t-.5)+.10*np.sin(t*9+i);bul=np.sin(np.pi*np.clip(t,0,1)**(.5+mid));ro=(ra+(rb-ra)*t)*(.70+.26*bul);pts.append(a+(e-a)*t+(x*np.cos(g)+z*np.sin(g))*ro)
            for j in range(10):
                u=(j+.5)/10;rr=wk*(.35+.75*np.sin(np.pi*u)**.7);s.cone(pts[j],pts[j+1],rr*(1 if j else .7),rr,.0042)
    def fan(o,ends,w,bow):
        for i,e_ in enumerate(ends):
            if R_.random()<.08: continue
            o2=o+R_.normal(0,.006,3);pts=[o2+(e_-o2)*t+bow*np.sin(np.pi*t)+R_.normal(0,.0016,3) for t in np.linspace(0,1,9)];ww=w*R_.uniform(.65,1.3)
            for j in range(8): u=(j+.5)/8;s.cone(pts[j],pts[j+1],ww*(.45+.65*np.sin(np.pi*u)),ww*(.45+.65*np.sin(np.pi*u)),.0045)
    for sg in(1,-1):
        n='L' if sg>0 else 'R';X=lambda a:V(sg*a[0],a[1],a[2]);a,e,w=P('uarm'+n),P('farm'+n),P('hand'+n);h,kn,an=P('thigh'+n),P('shin'+n),P('foot'+n);f=1.18 if sg>0 else .96
        bundle(a+V(0,.02,0),e,9,.050*f,.036,.0155*f);bundle(e+(a-e)*.05,w,12,.045*f,.024,.0115*f,1.1,mid=0.);bundle(h,kn,12,.076*(1.08 if sg<0 else 1),.046,.0215,.45);bundle(kn+(h-kn)*.03,an,10,.050,.027,.0145,.35,mid=-.12)
        fan(X((.205,2.045,.030)),[X((.020,2.105-.021*i,.098+.006*np.sin(i))) for i in range(10)],.0112,X((0,0,.022)))
        fan(X((.185,2.00,-.060)),[X((.022,2.00-.055*i,-.112+.005*i)) for i in range(10)],.0125,X((.018,0,-.014)))
        fan(X((.045,2.33,-.025)),[X((.05+.018*i,2.145-.004*i,-.085+.008*i)) for i in range(9)],.0105,X((0,0,-.012)))
        fan(X((.158,1.83,.030)),[X((.030+.012*i,1.70-.030*i,.095-.003*i)) for i in range(8)],.0100,X((.012,0,.020)))
        fan(X((.055,2.482,.062)),[X((.030+.006*i,2.362+.004*i,.070-.012*i)) for i in range(5)],.0046,X((.006,0,.002)))
    bundle(V(0,2.10,-.015),V(0,2.36,.012),13,.082,.058,.0105,.7)
    for sg in(1,-1):
        X=lambda a:V(sg*a[0],a[1],a[2])
        fan(X((.150,1.555,.030)),[X((.020+.013*i,1.415-.006*i,.090-.002*i)) for i in range(9)],.0110,X((0,0,.016)))
        fan(X((.055,1.565,-.075)),[X((.050+.016*i,1.385-.004*i,-.110+.009*i)) for i in range(9)],.0135,X((0,0,-.020)))
    # massa disforme no ombro esquerdo, nódulos descendo pelas costas e pelo pescoço
    s.ell((.205,2.135,-.035),(.085,.070,.078),.035)
    for i in range(46):
        c_=V(.19,2.13,-.05)+V(R_.normal(-.02,.065),R_.normal(-.03,.09),R_.normal(-.03,.040));rr=R_.uniform(.007,.027)**1.0;s.ell(c_,(rr,rr*R_.uniform(.8,1.3),rr),.007)
    for i in range(26): t=R_.random();b0,b1=((P('shinR'),P('thighR')),(P('farmL'),P('handL')),(P('spine1'),P('chest')))[i%3];x,z=perp(b1-b0);g=R_.uniform(0,6.28);ro=(.062,.040,.12)[i%3];rr=R_.uniform(.006,.017);s.ell(b0+(b1-b0)*t+(x*np.cos(g)+z*np.sin(g))*ro,(rr,rr,rr),.005)
    # rasgos fundos: flanco direito aberto com vísceras e costelas, antebraço até o osso, coxa, bochecha
    s.ell((-.125,1.70,.060),(.062,.105,.060),.010,'-')
    for i in range(5): y0=1.77-.032*i;s.path([V(-.055-.022*np.sin(t*1.3+i)-.030*t/3,y0-.020*np.sin(t*2.1+i),.030+.030*np.sin(t+i*.7)) for t in np.linspace(0,3.1,12)],.0145,.0125,.004)
    for i in range(3): s.path([V(-.055,1.800-.036*i,.092),V(-.110,1.790-.038*i,.084),V(-.160,1.785-.040*i,.040),V(-.168,1.80-.04*i,-.01)],.0072,.0062,.004)
    wR,eR=P('handR'),P('farmR');x,z=perp(wR-eR);s.ell(eR+(wR-eR)*.42+z*.036,(.028,.115,.030),.007,'-',None);s.cone(eR,wR,.0125,.0100,.003)
    s.ell(P('thighL')+(P('shinL')-P('thighL'))*.40+V(.02,0,.070),(.022,.120,.036),.006,'-');s.ell((.058,2.415,.055),(.020,.026,.030),.004,'-');s.ell((-.045,2.605,.030),(.030,.022,.040),.005,'-');s.ell((-.045,2.600,.025),(.028,.020,.036),.003)
    for i in range(70): # mordidas e buracos menores
        b0,b1,ro=[(P('uarmL'),P('farmL'),.054),(P('uarmR'),P('farmR'),.050),(P('thighR'),P('shinR'),.080),(P('shinL'),P('footL'),.050),(P('spine1'),P('chest'),.135),(P('farmL'),P('handL'),.042)][i%6];x,z=perp(b1-b0);g=R_.uniform(0,6.28);rr=R_.uniform(.005,.015);s.ell(b0+(b1-b0)*R_.random()+(x*np.cos(g)+z*np.sin(g))*ro,(rr,rr*R_.uniform(1,2.6),rr),.0035,'-')
    p,T=biggest(*s.mesh());n=norms(p,T)
    q=p*V(38,9,38);d=fbm(q,4)-.5;d2=fbm(p*V(110,26,110),3)-.5;hd=np.clip((p[:,1]-2.3)/.1,0,1);ext=np.clip((.75-p[:,1])/.15,0,1)*(np.abs(p[:,0])>.40)
    # pele: camada fina que cobre só parte do corpo, com borda levantada e rasgada
    cover=fbm(p*V(8.5,5.,8.5)+31,4)+.16*(fbm(p*42,2)-.5);jn=lambda a,r:np.exp(-(((p-P(a))**2).sum(1))/r**2)
    bias=.02+.22*hd+.10*np.clip(-p[:,2]*9,0,1)-.10*np.clip((p[:,2]-.02)*12,0,1)*(p[:,1]>1.45)*(p[:,1]<2.12)-.05*(p[:,0]<0)+.10*np.clip((.75-p[:,1])/.3,0,1)-.30*np.exp(-((p[:,1]-1.46)/.10)**2)
    m_=np.clip((cover+bias-.50)/.030,0,1);m_=m_*m_*(3-2*m_);edge=np.exp(-((cover+bias-.515)/.020)**2)
    p=p+n*(d*.0050*(1-.5*hd)*(1-.6*ext)+d2*.0022+m_*.0034+edge*.0016)[:,None].astype(np.float32);n=norms(p,T);c=curv(p,T,n);cv=np.clip(c*1500,0,1);pk=np.clip(-c*900,0,1)
    t=fbm(p*V(24,5,24),4);f1=fbm(p*V(150,9,150),2);mus=lerp(np.tile(V(.135,.017,.013),(len(p),1)),V(.265,.050,.036),t*1.7-.4);mus=lerp(mus,V(.075,.006,.006),np.clip((f1-.45)*3,0,.7));mus=lerp(mus,V(.36,.21,.155),pk*.45)
    ten=np.clip(sum(jn(a+x,.085) for a in('farm','hand','shin','foot') for x in 'LR'),0,1)*np.clip(f1*2.4-.55,0,1);mus=lerp(mus,V(.42,.33,.25),ten*.75);mus=lerp(mus,V(.030,.003,.003),cv*.9)
    sk_=lerp(np.tile(V(.205,.158,.125),(len(p),1)),V(.300,.245,.200),t*1.6-.4);sk_=lerp(sk_,V(.115,.066,.082),np.clip((fbm(p*11+7,3)-.50)*5,0,.75));sk_=lerp(sk_,V(.17,.155,.075),np.clip((fbm(p*8+19,3)-.55)*5,0,.5));sk_=lerp(sk_,V(.060,.030,.028),cv*.85);sk_=lerp(sk_,V(.38,.315,.265),pk*.35)
    g_=mus.sum(1,keepdims=True)/3;mus=(mus*.80+g_*.20)*V(.50,.60,.60)*(.70+.6*np.clip(fbm(p*V(6,3,6)+50,3),0,1))[:,None];sk_=sk_*V(.50,.50,.51)*(.62+.75*np.clip(fbm(p*V(9,6,9)+60,4),0,1))[:,None]
    base=lerp(mus,sk_,m_);base=lerp(base,V(.19,.115,.055),edge*.55*(fbm(p*60,2)>.42));base=lerp(base,V(.055,.004,.004),np.exp(-((cover+bias-.487)/.013)**2)*.8)
    def near(ce,r_): return np.exp(-(((p-V(*ce))/V(*r_))**2).sum(1)**2)
    gut=near((-.105,1.70,.045),(.062,.105,.062));base=lerp(base,lerp(np.tile(V(.115,.012,.012),(len(p),1)),V(.20,.080,.070),pk+.35*t),gut)
    ab=wR-eR;tq=np.clip((p-eR)@ab/(ab@ab),0,1);bd=np.linalg.norm(p-eR-tq[:,None]*ab,axis=1);base=lerp(base,V(.30,.235,.155),np.clip((.0165-bd)/.003,0,1)*(tq>.05)*(tq<.95))
    base=lerp(base,V(.28,.225,.155),near((-.045,2.612,.030),(.030,.022,.040))*.8);base=lerp(base,V(.030,.022,.018),ext*.55*np.clip((.68-p[:,1])/.12,0,1));base=lerp(base,V(.035,.026,.020),np.clip((.20-p[:,1])/.2,0,.75))
    mouth=np.exp(-(((p-V(0,2.392,.10))/V(.046,.016,.06))**2).sum(1));base=lerp(base,V(.12,.008,.007),mouth*1.5);sock=np.maximum(*[np.exp(-(((p-V(sg*.03,2.512,.10))/V(.021,.02,.035))**2).sum(1)*1.2) for sg in(1,-1)]);base=lerp(base,V(.030,.008,.008),sock*1.2)
    # esqueleto -> segmentos
    ch={};[ch.setdefault(x[1],[]).append(i) for i,x in enumerate(B)];seg=[]
    for i,(nm,pa,pos) in enumerate(B):
        if nm=='head': e=V(0,2.60,.02);r=.075
        elif nm=='jaw': e=V(0,2.345,.10);r=.012
        elif nm[0]=='f' and nm[1].isdigit(): e=ix[f'tip{nm[1]}{nm[3]}'] if nm[2]=='2' else P(f'f{nm[1]}{int(nm[2])+1}{nm[3]}');r=.008
        elif nm[:4]=='foot': e=pos+V(0,-.06,.2);r=.018
        elif nm[:4]=='hand': e=P('f20'+nm[4]);r=.028
        elif nm=='pelvis': e=pos+V(0,.08,0);r=.11
        elif nm=='chest': e=pos+V(0,.16,0);r=.145
        elif nm=='neck': e=P('head');r=.05
        else: e=B[ch[i][0]][2];r={'spine1':.10,'spine2':.11,'uarm':.035,'farm':.03,'thig':.05,'shin':.035}.get(nm if nm in('spine1','spine2') else nm[:4],.02)
        seg.append((pos,e,r))
    nm=[x[0] for x in B]
    def allow(i,p):
        k=nm[i]
        if k=='jaw': return (p[:,1]<2.391)&(p[:,1]>2.32)&(p[:,2]>.018)
        if k=='head': return (p[:,1]>2.391)|(p[:,2]<.03)&(p[:,1]>2.30)
        sd=1 if k[-1]=='L' and k!='pelvis' else -1 if k[-1]=='R' else 0
        if k[:4] in('hand','farm') or k[0]=='f' and k[1].isdigit(): return (p[:,0]*sd>.330)
        if k[:4]=='uarm':
            a,e=seg[i][0],seg[i][1];t=np.clip((p-a)@(e-a)/((e-a)@(e-a)),0,1);return (p[:,0]*sd>.150)&(np.linalg.norm(p-a-t[:,None]*(e-a),axis=1)<.080)
        if k[:4] in('thig','shin','foot'): return (p[:,0]*sd>-.004)&(np.abs(p[:,0])<.262)&(p[:,1]<1.48)
        return np.abs(p[:,0])<np.where(p[:,1]>1.98,.262,.222)
    v,T=pack(p,T,base,np.clip(.30+.45*(1-m_)+.5*cv+.4*gut+mouth*.6,0,1));sk=skin(p,B,seg,allow)
    ax=np.abs(p[:,0]);sk=soften(sk,p,T,(ax>.10)&(ax<.345)&(p[:,1]>1.70)&(p[:,1]<2.24),110);sk=soften(sk,p,T,(ax<.24)&(p[:,1]>1.28)&(p[:,1]<1.62),60)
    G=[(M['monster'],v,T,sk)]
    # tiras de pele e tendão penduradas nas bordas das feridas
    fr_=(m_>.25)&(m_<.75)&(p[:,1]>.55)&(n[:,1]<.35)&(hd<.5);cand=np.flatnonzero(fr_);cand=cand[R_.permutation(len(cand))[:46]];jaw_=np.flatnonzero((np.abs(p[:,1]-2.352)<.008)&(p[:,2]>.03));cand=np.r_[cand,jaw_[R_.permutation(len(jaw_))[:9]]] if len(jaw_)>9 else cand
    for i_ in cand:
        L_=R_.uniform(.025,.15)*(1. if R_.random()<.8 else 1.6);o_=p[i_]-n[i_]*.003;dr=n[i_]*.35+V(0,-1,0);dr/=np.linalg.norm(dr);w_=R_.uniform(.0014,.0046);k_=R_.uniform(0,6.28)
        pts=[o_+n[i_]*.010*np.sin(min(t*3,1.57))+V(0,-L_*t,0)+V(np.sin(t*4+k_),0,np.cos(t*3+k_))*.010*t for t in np.linspace(0,1,9)];pa,ta=tube(pts,list(np.linspace(w_*1.5,w_*.35,9)),7);cc=V(.085,.018,.015) if R_.random()<.55 else V(.13,.095,.070)
        q_=np.zeros(len(pa),ST);q_['b'][:]=sk['b'][i_];q_['w'][:]=sk['w'][i_];v_,t_=pack(pa,ta,np.tile(cc*R_.uniform(.6,1.2),(len(pa),1)),.8);G.append((M['monster'],v_,t_,q_))
    # olhos, dentes
    def rigid(m,p,T,rgb,bone,a=1.): 
        q=np.zeros(len(p),ST);q['b'][:,0]=ix[bone];q['w'][:,0]=255;v,T=pack(p,T,np.tile(V(*rgb),(len(p),1)),a);G.append((M[m],v,T,q))
    for sg in(1,-1): p2,T2=sphere(V(sg*.030,2.511,.080),.0145);rigid('eye',p2,T2,(.62,.60,.54),'head')
    for up in(1,0):
        P_=[];T_=[];o=0
        for k in range(15):
            if rng.random()<.16: continue
            a=(k-7)/7+rng.normal(0,.035);x=.033*a;z=.097-.022*a*a+rng.normal(0,.0012);L=(.010 if up else .008)*rng.uniform(.45,1.55);y=2.3975 if up else 2.3865;p3,t3=tube([V(x,y+(.004 if up else -.004),z-.004),V(x+rng.normal(0,.0019),y-(L if up else -L),z)],[.0021,.0006],7);P_.append(p3);T_.append(t3+o);o+=len(p3)
        rigid('bone',np.concatenate(P_),np.concatenate(T_),(.20,.135,.065),'head' if up else 'jaw')
    K.bones=B;K.proto('monster',G)
def sphere(c,r,n=20):
    r=np.broadcast_to(r,3);u=np.linspace(0,np.pi,n);w=np.linspace(0,2*np.pi,2*n+1)[:-1];p=np.array([[np.sin(a)*np.cos(b),np.cos(a),np.sin(a)*np.sin(b)] for a in u for b in w],np.float32)*r+c;m=2*n
    T=[t for i in range(n-1) for j in range(m) for t in((i*m+j,i*m+(j+1)%m,(i+1)*m+j),((i+1)*m+j,i*m+(j+1)%m,(i+1)*m+(j+1)%m))];return p.astype(np.float32),np.array(T)
def tube(pts,rad,n=10,cap=True):
    pts=np.array(pts,np.float32);rad=np.broadcast_to(rad,len(pts));P=[];T=[];d0=pts[-1]-pts[0];up=V(0,0,1) if abs(d0[2])<.8*np.linalg.norm(d0) else V(1,0,0)
    for i in range(len(pts)):
        d=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)];d=d/max(np.linalg.norm(d),1e-9);x=np.cross(d,up);x/=max(np.linalg.norm(x),1e-9);y=np.cross(d,x)
        for a in np.arange(n)/n*2*np.pi: P.append(pts[i]+rad[i]*(np.cos(a)*x+np.sin(a)*y))
        if i:
            for k in range(n): a,b_,c,d_=(i-1)*n+k,(i-1)*n+(k+1)%n,i*n+k,i*n+(k+1)%n;T+=[(a,c,b_),(b_,c,d_)]
    if cap:
        for e,i in((0,0),(1,len(pts)-1)):
            P.append(pts[i]);
            for k in range(n): a,b_=i*n+k,i*n+(k+1)%n;T.append((len(P)-1,a,b_) if e==0 else (len(P)-1,b_,a))
    return np.array(P,np.float32),np.array(T)
def box(c,h,R=None,bev=.006):
    s_=S(-np.array(h)-.02,np.array(h)+.02,1) if 0 else None;h=np.array(h,np.float32);b=min(bev,h.min()*.45);P=[];F=[]
    for ax in range(3):
        for sg in(1,-1):
            o=len(P);u,w=(ax+1)%3,(ax+2)%3
            for a,b2 in((-1,-1),(1,-1),(1,1),(-1,1)): q=np.zeros(3);q[ax]=sg*h[ax];q[u]=a*(h[u]-b);q[w]=b2*(h[w]-b);P.append(q)
            F+=[(o,o+1,o+2),(o,o+2,o+3)] if sg>0 else [(o,o+2,o+1),(o,o+3,o+2)]
    P=np.array(P)
    # chanfros: casco convexo simples ligando faces vizinhas
    key={};
    for i,q in enumerate(P): key.setdefault(tuple(np.sign(np.round(q,6)).astype(int)),[]).append(i)
    for k,v in key.items():
        if len(v)==3: F.append(tuple(v));F.append(tuple(v[::-1]))
    for ax in range(3):
        for a in(1,-1):
            for b2 in(1,-1):
                u,w=(ax+1)%3,(ax+2)%3;f=lambda s1,face:[i for i in key[tuple({ax:s1,u:a,w:b2}[t] for t in range(3))] if abs(abs(P[i][face])-h[face])<1e-6][0];q=[f(-1,u),f(1,u),f(1,w),f(-1,w)];F+=[(q[0],q[1],q[2]),(q[0],q[2],q[3]),(q[0],q[2],q[1]),(q[0],q[3],q[2])]
    if R is not None: P=P@np.asarray(R).T
    # vértices por face para arestas firmes
    F=np.array(F);return (P[F.ravel()]+np.asarray(c)).astype(np.float32),np.arange(F.size).reshape(-1,3)
def rot(ax,a): c,s_=np.cos(a),np.sin(a);return np.array({'x':[[1,0,0],[0,c,-s_],[0,s_,c]],'y':[[c,0,s_],[0,1,0],[-s_,0,c]],'z':[[c,-s_,0],[s_,c,0],[0,0,1]]}[ax])
def join(parts):
    P=[];T=[];C=[];o=0
    for p,t,c in parts: P.append(p);T.append(t+o);C.append(np.tile(V(*c),(len(p),1)) if np.ndim(c)==1 else c);o+=len(p)
    return np.concatenate(P),np.concatenate(T),np.concatenate(C)
# ======================= HUMANO =======================
def J(**k):
    j=dict(pel=(0,.98,0),sp=(0,1.20,.0),ch=(0,1.42,-.01),nk=(0,1.52,.0),hd=(0,1.66,.03));
    for s,n in((1,'L'),(-1,'R')): j.update({'sh'+n:(s*.185,1.44,-.01),'el'+n:(s*.27,1.16,-.03),'wr'+n:(s*.31,.90,.04),'hi'+n:(s*.095,.93,0),'kn'+n:(s*.11,.50,.02),'an'+n:(s*.11,.09,-.02)})
    j.update(k);return {a:V(*b) for a,b in j.items()}
def bounds(j,m=.2): a=np.array(list(j.values()));return a.min(0)-m,a.max(0)+m
def fr(d,f): d=d/np.linalg.norm(d);x=np.cross(d,f);x/=max(np.linalg.norm(x),1e-6);return np.stack([x,d,np.cross(x,d)],1).astype(np.float32)
def hand(s,w,d,sc=1.,curl=.5,side=1,bony=False):
    f=V(0,0,1) if abs(d[2])<.8 else V(0,1,0);F=fr(d,f);r=.8 if bony else 1.;L=lambda x,y,z:w+F@V(x*side,y,z)*sc
    s.cone(w,L(0,.05,0),.022*r*sc,.028*r*sc,.02);s.ell(L(0,.062,0),(.040*r*sc,.048*sc,.016*r*sc),.012,R=F)
    for i in range(4):
        x=-.030+.0195*i;l=[.034,.040,.037,.028][i];a=0;p=L(x,.098,0);s.ell(p,(.0105*r*sc,)*3,.008)
        for k in range(3): a+=curl*(.6+.4*rng.random());q=p+F@V(x*side*.12,np.cos(a),np.sin(a))*l*sc*(1-.17*k);s.cone(p,q,(.0092-.0011*k)*r*sc,(.0082-.0011*k)*r*sc,.004);p=q
    p=L(-.036,.03,.006);q=L(-.066,.066,.018);s.cone(L(-.012,.02,0),p,.013*sc,.013*r*sc,.014);s.cone(p,q,.012*r*sc,.0105*r*sc,.006);s.cone(q,L(-.074,.096,.026),.010*r*sc,.0085*r*sc,.004)
def head(s,c,R,gaunt=0.,mouth=.4):
    E=lambda o,r,k=.02,op='+':s.ell(c+R@V(*o),r,k,op,R)
    E((0,.045,-.012),(.076,.092,.095),.02);E((0,-.02,.035),(.056,.085,.060),.03);E((0,.052,.066),(.050,.018,.020),.025);E((0,-.092,.062),(.026,.018,.022),.02);E((0,.008,.105),(.0105,.026,.013),.012);E((0,-.012,.112),(.014,.010,.012),.010)
    for g in(1,-1): E((g*.031,.028,.094),(.0195,.0135-.002+.006*gaunt,.018),.010,'-');E((g*.046,.0,.066),(.018,.014,.020),.018);E((g*.045,-.045,.062),(.016,.024,.022),.02+.0*gaunt,'-') if gaunt>.2 else None;E((g*.078,.012,-.008),(.007,.030,.017),.006);E((g*.031,.027,.076),(.0122,)*3,.002)
    E((0,-.052,.095),(.024,.006+.016*mouth,.022),.007,'-');E((0,-.0405-.0*mouth,.093),(.023,.0055,.011),.006);E((0,-.064-.012*mouth,.090),(.021,.0055,.011),.006)
CJ,JE,BO,SK=V(.060,.058,.036),V(.026,.034,.055),V(.030,.020,.014),V(.44,.27,.20)
def body(j,h=.0045,parts=('torso',),decay=0.,open_=0.,curl=.6,face=None,cut=()):
    lo,hi=bounds(j);s=S(lo,hi,h);up=j['ch']-j['pel'];up/=np.linalg.norm(up);sx=j['shL']-j['shR'];sx/=np.linalg.norm(sx);fw=np.cross(sx,up);R=np.stack([sx,up,fw],1).astype(np.float32);lab=[]
    def A(kind,a,b,r): lab.append((kind,np.asarray(a),np.asarray(b),r))
    if 'torso' in parts:
        s.ell(j['ch']+up*-.06,(.150,.185,.105),.05,R=R);s.cone(j['sp']-up*.02,j['pel']+up*.02,.112,.120,.06);s.ell(j['sp'],(.128,.14,.092),.05,R=R);s.ell(j['pel'],(.150,.10,.110),.05,R=R)
        for n in'LR': s.cone(j['ch']+up*.02,j['sh'+n],.075,.062,.05)
        s.path([j['ch']+up*.065+R@V(.07*np.cos(a),.018*np.sin(a),.07*np.sin(a)) for a in np.linspace(0,6.3,13)],.014,.014,.012) # gola
        s.path([j['pel']+up*.0+R@V(.153*np.cos(a),0,.113*np.sin(a)) for a in np.linspace(0,6.3,17)],.012,.012,.008);A('jacket',j['pel'],j['ch'],.13);s.cone(j['nk']-up*.06,j['nk']+up*.05,.052,.048,.02);A('skin',j['nk']-up*.005,j['nk']+up*.06,.05)
    if 'head' in parts: F=R if face is None else face;s.cone(j['nk'],j['hd']-F@V(0,.06,.02),.050,.046,.03);head(s,j['hd'],F,decay,.5+decay*.6);A('skin',j['nk']+(j['hd']-j['nk'])*.4,j['hd'],.09)
    for n,g in(('L',1),('R',-1)):
        if 'arm'+n in parts:
            a,e,w=j['sh'+n],j['el'+n],j['wr'+n];s.ell(a,(.062,)*3,.03);s.cone(a,e,.058,.047,.03);s.cone(e,w-(w-e)*.08,.047,.036,.03);s.cone(w-(w-e)*.13,w-(w-e)*.05,.038,.038,.008);A('jacket',a,w-(w-e)*.06,.045);d=(w-e)/np.linalg.norm(w-e);hand(s,w,d,.98,curl,g,decay>.4);A('skin',w,w+d*.18,.03)
        if 'leg'+n in parts:
            a,k,q=j['hi'+n],j['kn'+n],j['an'+n];s.ell(a,(.085,)*3,.04);s.cone(a,k,.086,.060,.04);s.cone(k,q,.060,.050,.03);A('jeans',a,q+(k-q)*.18,.06);d=(k-q)/np.linalg.norm(k-q);f=np.cross(sx,d);f/=np.linalg.norm(f)
            s.cone(q+d*.10,q-d*.03,.056,.050,.02);s.cone(q-d*.045,q-d*.05+f*.13,.045,.040,.03);s.ell(q-d*.045+f*.145,(.044,.036,.044),.02);A('boot',q+d*.10,q-d*.05,.055);A('boot',q-d*.05,q-d*.05+f*.17,.045)
    for c,r in cut: s.ell(c,(r,)*3,.004,'-')
    if open_: # cavidade aberta com costelas e vísceras
        c=j['sp']+up*.03+fw*.10;s.ell(c,(.105,.19,.095),.02,'-',R=R)
    p,T=s.mesh();n=norms(p,T);D=np.array([np.linalg.norm(p-a-np.clip((p-a)@(b-a)/max((b-a)@(b-a),1e-9),0,1)[:,None]*(b-a),axis=1)-r for _,a,b,r in lab]);w=D.argmin(0);kind=np.array([l[0] for l in lab])[w];cl=kind!='skin'
    fo=(fbm(p*V(8,13,8)+3,3)-.5)*.016+np.abs(fbm(p*V(11,17,11)+fbm(p*6,2)[:,None]*4.5+9,3)-.5)*-.024+.002;p=p+(n*np.where(cl&(kind!='boot'),fo,(fbm(p*60,3)-.5)*.003+(decay*.010)*(fbm(p*22,3)-.5))[:,None]).astype(np.float32);n=norms(p,T);c=curv(p,T,n);N1=fbm(p*14,4);N2=fbm(p*55+5,3)
    rgb=np.zeros((len(p),3),np.float32);sk=lerp(np.tile(SK,(len(p),1)),V(.50,.22,.17),N1*1.4-.5);
    if decay: sk=lerp(sk,V(.20,.19,.11),decay*(.5+N1*.7));sk=lerp(sk,V(.055,.040,.030),np.clip((N2-.45)*4,0,1)*decay);sk=lerp(sk,V(.19,.045,.03),np.clip((N1-.55)*7,0,1)*decay)
    for k,cc in(('jacket',CJ),('jeans',JE),('boot',BO)): rgb[kind==k]=cc*(.75+.5*N1[kind==k,None])
    rgb[~cl]=sk[~cl];dirt=np.clip((N1-.5)*3+.25,0,.7);rgb=lerp(rgb,V(.075,.052,.034),dirt*(cl*.7+.25+decay*.3));rgb=lerp(rgb,rgb*.35,np.clip(c*600,0,.8));wet=np.full(len(p),.35)
    def bloody(ce,r):
        nonlocal rgb,wet;q=np.clip(1.25-np.linalg.norm(p-ce,axis=1)/r+(N1-.5)*1.2,0,1);rgb=lerp(rgb,V(.13,.008,.006) if decay<.3 else V(.07,.018,.012),q*1.3);wet=np.maximum(wet,q)
    for ce,r in cut: bloody(ce,r*2.2)
    if open_: bloody(j['sp']+up*.03+fw*.08,.22)
    if 'head' in parts:
        F=R if face is None else face;q=(p-j['hd'])@F;hr=np.clip((q[:,1]*1.0-q[:,2]*.95-.012+(fbm(q*V(60,20,60),3)-.5)*.035)/.014,0,1)*(np.abs(q[:,1]-.03)<.13)*(np.linalg.norm(q,axis=1)<.17)*(1-.55*np.clip((fbm(p*30,3)-.5)*8,0,1)*decay)
        if cut==() or 1:
            st_n=np.abs(np.sin((np.arctan2(q[:,0],q[:,1]+.02)*26+fbm(q*V(30,30,14),3)*9)));p=p+(n*(hr*(.004+.0065*st_n+.006*fbm(q*40,2)))[:,None]).astype(np.float32);n=norms(p,T);rgb=lerp(rgb,V(.030,.019,.012)*(1 if decay<.3 else 1.4),hr*(~cl));wet=np.where((hr>.5)&~cl,.22,wet)
    solid=[p,T,rgb,wet,cl];out=[]
    for mk,sel in(('cloth',cl),('flesh',~cl)):
        t=T[sel[T].sum(1)>=2]
        if len(t): u,i=np.unique(t,return_inverse=True);out.append((M[mk],verts(p[u],n[u],None,col(np.c_[rgb[u],wet[u]])),i.reshape(-1,3),p[u]))
    if open_:
        for q in range(7):
            y=.13-.034*q
            for g in(1,-1):
                pts=[j['sp']+R@V(g*.118*np.sin(t),y-.03*np.sin(t),-.055*np.cos(t)-.005+.02*rng.random()) for t in np.linspace(.2,rng.uniform(1.6,2.6),8)];a,b=tube(pts,np.linspace(.0085,.005,8),8);v,b=pack(a,b,np.tile(V(.42,.30,.19)*(1-.45*decay),(len(a),1))*rng.uniform(.75,1.,(len(a),1)),.6);out.append((M['bone'],v,b,a))
        a,b,cc=guts(j['sp']+fw*.055-up*.05,.085,9);v,b=pack(a,b,cc*(1-.4*decay),1.);out.append((M['gore'],v,b,a))
    return out
def guts(c,r,n,h=.004):
    s=S(c-r*2.2,c+r*2.2,h);p=c.copy();d=rng.normal(size=3)
    for i in range(n*14):
        d+=rng.normal(size=3)*.9;d-=(p-c)/r*.8;d/=np.linalg.norm(d);q=p+d*.018;s.cone(p,q,.0125*(1+.15*np.sin(i*1.1)),.0125*(1+.15*np.sin(i*1.1+1.1)),.004);p=q
    p,T=s.mesh();N1=fbm(p*30,3);return p,T,lerp(np.tile(V(.32,.075,.06),(len(p),1)),V(.10,.012,.012),N1*2-.6)
def ragged(c,d,r,bone_r=.013,bl=.05,h=.0035):
    """toco de amputação: carne rasgada, gordura e osso partido"""
    d=d/np.linalg.norm(d);F=fr(d,V(0,0,1) if abs(d[2])<.8 else V(0,1,0));s=S(c-r*1.6-.04,c+r*1.6+.04,h);s.ell(c,(r*.93,r*.35,r*.93),.01,R=F)
    for i in range(34): a=rng.random()*6.28;q=r*np.sqrt(rng.random())*.86;b=c+F@V(q*np.cos(a),0,q*np.sin(a));s.cone(b,b+d*rng.uniform(.01,.05)+rng.normal(0,.008,3),rng.uniform(.005,.012),.0025,.008)
    p,T=s.mesh();N1=fbm(p*45,3);k=np.linalg.norm(p-c-((p-c)@d)[:,None]*d,axis=1)/r;g=lerp(np.tile(V(.30,.022,.016),(len(p),1)),V(.09,.004,.004),N1*2-.5);g=lerp(g,V(.50,.33,.13),np.clip((k-.78)*7,0,.7)*(N1>.42));v,T=pack(p,T,g,1.)
    a,b=tube([c-d*.03,c+d*bl*.8]+[c+d*bl+rng.normal(0,.004,3)],[bone_r,bone_r*.95,bone_r*.3],12);w,b=pack(a,b,np.tile(V(.62,.50,.36),(len(a),1)),.8);return [(M['gore'],v,T),(M['bone'],w,b)]
def st(o): return [x[:3] for x in o]
def victim():
    j=J();B=[('pelvis',-1,j['pel']),('chest',0,j['sp']),('head',1,j['nk'])]
    for n in'LR': i=len(B);B+=[('uarm'+n,1,j['sh'+n]),('farm'+n,i,j['el'+n]),('hand'+n,i+1,j['wr'+n]),('thigh'+n,0,j['hi'+n]),('shin'+n,i+3,j['kn'+n]),('foot'+n,i+4,j['an'+n])]
    ix={b[0]:i for i,b in enumerate(B)};off=len(K.bones);K.bones+=[('V'+b[0],b[1],b[2]) for b in B]
    def sk(pts,names):
        g=[]
        for n in names:
            i=ix[n];ch=[b for b in B if b[1]==i and b[0][:4]==dict(uarm='farm',farm='hand',thig='shin',shin='foot').get(n[:4],'x')];e=ch[0][2] if ch else B[i][2]+(V(0,.2,.02) if n in('chest','head') else V(0,-.12,.05));g.append((B[i][2],e,.04))
        if len(g)==1: q=np.zeros(len(pts),ST);q['b'][:,0]=ix[names[0]];q['w'][:,0]=255;return q
        while len(g)<5: g.append((V(9,9,9),V(9,9.1,9),0));
        q=skin(pts,B,g,None,4,.03);m=np.array([ix[n] for n in names]+[0]*8);q['b']=m[q['b']];return q
    def P(name,parts,names,stump,bn):
        g=[(m,v,t,sk(pp,names)) for m,v,t,pp in body(j,.0045,parts,curl=.35)]
        for c,d,r,br,bl in stump: g+=[(m,v,t,sk(v['p'],[bn])) for m,v,t in ragged(c,d,r,br,bl)]
        K.proto(name,g)
    st_=[];
    for n in'LR': dA=j['el'+n]-j['sh'+n];dA/=np.linalg.norm(dA);P('v_arm'+n,('arm'+n,),['uarm'+n,'farm'+n,'hand'+n],[(j['sh'+n]-dA*.035,-dA,.052,.013,.05)],'uarm'+n);st_.append((j['sh'+n]-V(.01 if n=='L' else -.01,.0,0),V(1 if n=='L' else -1,-.15,0),.060,.014,.03))
    for n in'LR': dL=V(0,-1,0);P('v_leg'+n,('leg'+n,),['thigh'+n,'shin'+n,'foot'+n],[(j['hi'+n]+V(0,.055,0),-dL,.074,.018,.055)],'thigh'+n);st_.append((j['hi'+n]+V(0,-.005,0),dL,.080,.018,.03))
    g=[(m,v,t,sk(pp,['pelvis','chest'])) for m,v,t,pp in body(j,.0045,('torso',))]
    for i,q in enumerate(st_): g+=[(m,v,t,sk(v['p'],['chest' if i<2 else 'pelvis'])) for m,v,t in ragged(*q)]
    K.proto('v_torso',g);P('v_head',('head',),['head'],[(j['nk']+V(0,-.012,0),V(0,-1,0),.044,.016,.03)],'head')
    a,b,c=guts(V(0,1.17,.13),.09,10);v,b=pack(a,b,c,1.);K.proto('v_guts',[(M['gore'],v,b,sk(a,['pelvis','chest']))]);print('vitima ossos offset',off)
# ======================= CADÁVERES E ANIMAIS =======================
def corpses():
    ang=rot('x',.75)
    sit=J(pel=(0,.13,0),sp=(0,.34,-.05),ch=(0,.55,-.11),nk=(0,.66,-.10),hd=(.03,.77,-.01),hiL=(.1,.12,.03),knL=(.17,.30,.42),anL=(.19,.06,.74),hiR=(-.1,.12,.03),knR=(-.20,.14,.47),anR=(-.31,.07,.88),shL=(.18,.57,-.11),elL=(.28,.31,-.05),wrL=(.33,.08,.10),shR=(-.18,.57,-.11),elR=(-.33,.34,-.02),wrR=(-.38,.09,.13));al=('torso','head','armL','armR','legL','legR')
    K.proto('corpse_sit',st(body(sit,.0045,al,.85,1.,.9,np.array(rot('x',.55),np.float32))))
    lay=J(pel=(0,.11,0),sp=(.02,.115,.22),ch=(.03,.12,.44),nk=(.03,.13,.54),hd=(.07,.13,.68),hiL=(.1,.10,-.05),knL=(.27,.13,-.43),anL=(.18,.06,-.84),hiR=(-.09,.10,-.05),knR=(-.13,.09,-.50),anR=(-.12,.06,-.92),shL=(.21,.12,.45),elL=(.47,.08,.52),wrL=(.60,.05,.74),shR=(-.15,.12,.46),elR=(-.40,.07,.30),wrR=(-.50,.05,.06))
    F=np.array([[1,0,0],[0,0,-1],[0,1,0]],np.float32).T@np.array(rot('y',.5),np.float32);F=np.stack([V(.95,0,.31),V(-.31,0,.95)*-1*-1,V(0,1,0)],1);F[:,0]=np.cross(F[:,1],F[:,2])
    c=[(V(-.19,.12,.46),.09)];K.proto('corpse_lay',st(body(lay,.0045,('torso','head','armL','legL','legR'),.7,1.,.8,F.astype(np.float32),c))+ragged(V(-.13,.12,.455),V(-1,0,0),.055))
    hang=J(pel=(0,.0,0),sp=(0,-.22,.0),ch=(0,-.44,.01),nk=(0,-.55,.01),hd=(.02,-.69,.03),hiL=(-.095,.05,0),knL=(-.10,.47,.02),anL=(-.03,.88,0),hiR=(.095,.05,0),knR=(.22,.40,.22),anR=(.12,.18,.50),shL=(-.18,-.46,.01),elL=(-.21,-.75,.02),wrL=(-.19,-1.02,.05),shR=(.18,-.46,.01),elR=(.20,-.74,.03),wrR=(.23,-1.00,.08))
    r,tr=tube([V(-.03,.80,0),V(-.02,1.1,0),V(0,3.6,0)],.012,8);v,tr=pack(r,tr,np.tile(V(.16,.12,.075),(len(r),1)),.2);K.proto('corpse_hang',st(body(hang,.0045,al,.6,1.,.5,np.stack([V(-1,0,0),V(0,-1,0),V(0,0,1)],1)))+[(M['cloth'],v,tr)])
    a=J();dA=a['elL']-a['shL'];dA/=np.linalg.norm(dA);g=st(body(a,.004,('armL',),.45,curl=1.))+ragged(a['shL']-dA*.03,-dA,.05)
    Q=np.array([[0,0,1],[1,0,0],[0,1,0]],np.float32);g2=[]
    for m,v,t in g: v=v.copy();q=(v['p']-a['elL'])@Q.T;n=norms(q,t);v['p']=q+V(0,.03,0);v['n']=octn(n);g2.append((m,v,t))
    K.proto('arm_loose',g2)
    # crânio, caixa torácica, fêmur
    s=S((-.12,-.14,-.14),(.12,.15,.14),.0026);E=s.ell;E((0,.045,-.015),(.072,.080,.092),.02);E((0,-.02,.045),(.045,.055,.045),.02)
    for g in(1,-1): E((g*.031,.012,.088),(.0195,.0175,.028),.006,'-');s.path([V(g*.045,-.005,.075),V(g*.066,-.006,.04),V(g*.068,.0,.0)],.007,.005,.010);E((g*.058,.02,.045),(.014,.032,.024),.012,'-');s.path([V(g*.056,-.02,.0),V(g*.050,-.08,.015),V(g*.028,-.094,.072),V(0,-.096,.082)],.010,.011,.008)
    E((0,-.018,.098),(.0105,.017,.02),.005,'-');E((0,-.045,.025),(.032,.018,.05),.01,'-')
    for i in range(12):
        x=(i-5.5)/5.5*.028;z=.086-.018*(i-5.5)**2/30;s.cone((x,-.054,z),(x,-.066,z+.002),.0030,.0026,.0012)
        if i not in(3,8): s.cone((x,-.086,z-.004),(x,-.075,z-.002),.0028,.0024,.0012)
    p,T=s.mesh();n=norms(p,T);p=p+n*((fbm(p*90,3)-.5)*.0022)[:,None].astype(np.float32);c=curv(p,T,norms(p,T));old=lambda p,c:lerp(lerp(lerp(np.tile(V(.44,.36,.24),(len(p),1)),V(.21,.15,.085),fbm(p*22,4)*2-.6),V(.045,.032,.02),np.clip(c*2500,0,.9)),V(.10,.13,.05),np.clip((fbm(p*12+3,3)-.55)*5,0,.6))
    v,T=pack(p,T,old(p,c),.3);skull=(M['bone'],v,T);K.proto('skull',[skull])
    s=S((-.2,-.05,-.36),(.2,.27,.36),.0035)
    for k in range(17): z=-.32+.04*k;s.ell((0,.02+.012*np.sin(k*.4),z),(.017,.015,.014),.006);s.cone((0,.03,z),(0,.052,z-.012),.006,.003,.005)
    for k in range(10):
        z=-.10+.038*k;w=.075+.055*np.sin(k/9*2.4+.5)
        for g in(1,-1):
            tm=rng.uniform(1.5,2.9);s.path([V(g*w*np.sin(t)*1.05,.03+.115*(1-np.cos(t)),z-.03*np.sin(t)) for t in np.linspace(.12,tm,11)],.0070,.0045,.004)
    p,T=s.mesh();c=curv(p,T,norms(p,T));v,T=pack(p,T,old(p,c),.3);K.proto('ribcage',[(M['bone'],v,T)])
    s=S((-.06,-.04,-.27),(.06,.05,.27),.003);s.cone((0,0,-.2),(0,.005,.2),.0125,.0135,.01);s.ell((.022,.004,.225),(.021,)*3,.012);s.ell((-.018,0,.205),(.016,.016,.02),.012)
    for g in(1,-1): s.ell((g*.018,0,-.222),(.018,.02,.022),.014)
    p,T=s.mesh();c=curv(p,T,norms(p,T));v,T=pack(p,T,old(p,c),.3);K.proto('femur',[(M['bone'],v,T)])
    # quadrúpedes
    def quad(name,sc,furA,furB,antl):
        s=S((-.45,-.02,-.95),(.75,.55,1.35),.0065);R_=rot('z',0)
        s.ell((0,.17,.0),(.20,.165,.42),.05);s.ell((0,.18,.36),(.17,.155,.20),.06);s.ell((0,.165,-.38),(.185,.155,.21),.06);s.cone((0,.18,.48),(.13,.11,.86),.105,.070,.05);s.ell((.16,.095,.95),(.062,.068,.10),.04);s.cone((.17,.085,.99),(.235,.06,1.17),.052,.033,.03);s.ell((.245,.055,1.19),(.030,.028,.026),.015)
        s.ell((.155,.10,1.165),(.02,.008,.05),.01,'-');s.ell((.215,.128,1.0),(.017,.017,.02),.008,'-');s.cone((.12,.15,.90),(.045,.27,.83),.024,.010,.02);s.cone((.20,.13,.88),(.27,.19,.76),.022,.010,.02);s.cone((0,.2,-.55),(-.03,.12,-.68),.035,.018,.03)
        # pernas dobradas com capricho, como na fita do Tom
        for (h,k,q,f) in [((.12,.12,.36),(.42,.07,.42),(.40,.045,.10),(.43,.03,.02)),((.10,.2,.40),(.50,.075,.52),(.49,.06,.18),(.52,.045,.09)),((.12,.13,-.36),(.44,.08,-.22),(.46,.05,-.58),(.42,.035,-.68)),((.1,.2,-.40),(.53,.10,-.30),(.56,.06,-.66),(.52,.045,-.77))]:
            s.cone(h,k,.082,.040,.05);s.ell(k,(.042,)*3,.02);s.cone(k,q,.030,.021,.02);s.ell(q,(.026,)*3,.012);s.cone(q,f,.020,.021,.012);s.cone(f,np.array(f)+V(.0,-.004,-.045),.023,.014,.006)
        s.ell((.13,.27,-.02),(.15,.12,.25),.02,'-');p,T=s.mesh();n=norms(p,T);N1=fbm(p*12,4);N2=fbm(p*40+3,3);p=p+n*((N1-.5)*.022+(fbm(p*V(70,70,16),3)-.5)*.010)[:,None].astype(np.float32)
        rgb=lerp(np.tile(V(*furA),(len(p),1)),V(*furB),np.clip(p[:,1]*4-.2+N1-.5,0,1));w=np.clip(1.35-np.linalg.norm((p-V(.13,.26,-.02))/V(.17,.14,.27),axis=1)+(N1-.5)*.8,0,1);rgb=lerp(rgb,V(.10,.014,.010),w*2);rgb=lerp(rgb,V(.05,.035,.022),np.clip((N2-.5)*4,0,.8));rgb=lerp(rgb,V(.23,.17,.13),np.clip((fbm(p*7+9,3)-.6)*9,0,.9));inn=w>.55
        p*=sc;g=[];n=norms(p,T)
        for mk,sel in(('fur',~inn),('gore',inn)): t=T[sel[T].sum(1)>=2];u,i=np.unique(t,return_inverse=True);g.append((M[mk],verts(p[u],n[u],None,col(np.c_[rgb[u],np.clip(w[u]+.1,0,1)])),i.reshape(-1,3)))
        for k in range(10):
            z=-.18+.04*k;a,b=tube([V(.02+.15*np.sin(t),.17-.165*np.cos(t),z+.015*np.sin(t*2)) for t in np.linspace(1.5,3.0+rng.uniform(-.5,.2),9)],np.linspace(.009,.006,9),8);v,b=pack(a*sc,b,np.tile(V(.50,.37,.24)*rng.uniform(.6,1),(len(a),1)),.6);g.append((M['bone'],v,b))
        a,b,cc=guts(V(.13,.17,0),.10,10);v,b=pack(a*V(1,.7,1.6)*sc,b,cc*.7,1.);g.append((M['gore'],v,b))
        a,b=sphere(V(.208,.120,1.0),.0145);v,b=pack(a*sc,b,np.tile(V(.55,.55,.50),(len(a),1)),1.);g.append((M['eye'],v,b))
        if antl:
            for g_ in(1,-1):
                o=V(.13+.03*g_,.155,.90);m=[o,o+V(g_*.05-.03,.10,-.06),o+V(g_*.13-.05,.22,-.09),o+V(g_*.17-.05,.36,-.02)]
                for pts in(m,[m[1],m[1]+V(g_*.02,.09,.10)],[m[2],m[2]+V(g_*.05,.10,.09)]): a,b=tube(pts,np.linspace(.013,.004,len(pts)),9);v,b=pack(a,b,np.tile(V(.30,.21,.12),(len(a),1)),.3);g.append((M['bone'],v,b))
        K.proto(name,g)
    quad('deer',1.,(.30,.22,.15),(.155,.090,.048),True);quad('fox',.42,(.30,.25,.20),(.26,.095,.028),False)
    # corvo morto
    s=S((-.22,-.02,-.2),(.3,.12,.24),.0035);s.ell((0,.04,0),(.045,.038,.085),.02);s.ell((.02,.035,.11),(.026,.025,.030),.02);s.cone((.03,.032,.13),(.045,.022,.185),.012,.003,.008)
    for g in(1,-1):
        for k in range(9): s.path([V(g*.04,.04,.03),V(g*(.09+.008*k),.045,.03-.018*k),V(g*(.13+.012*(8-k)),.012+.002*k,.02-.024*k)],.007,.0035,.006)
    for k in range(5): s.cone((0,.03,-.07),((k-2)*.018,.012,-.18),.010,.005,.008)
    p,T=s.mesh();n=norms(p,T);p=p+n*((fbm(p*V(120,120,30),3)-.5)*.006)[:,None].astype(np.float32);v,T=pack(p,T,np.tile(V(.012,.012,.017),(len(p),1))*(0.6+fbm(p*50,2)[:,None]),.55);K.proto('crow',[(M['fur'],v,T)])
# ======================= OBJETOS =======================
def props():
    def hard(name,groups):
        g=[]
        for mk,parts,a in groups: p,T,c=join(parts);c=c*(.8+.4*fbm(p*17,3))[:,None];v,T=pack(p,T,c,a);g.append((M[mk],v,T))
        K.proto(name,g)
    def lathe(prof,n=48): 
        P=[];T=[];m=len(prof)
        for r,y in prof: P+=[(r*np.cos(a),y,r*np.sin(a)) for a in np.arange(n)/n*2*np.pi]
        for i in range(m-1):
            for k in range(n): a,b,c,d=i*n+k,i*n+(k+1)%n,(i+1)*n+k,(i+1)*n+(k+1)%n;T+=[(a,c,b),(b,c,d)]
        P=np.array(P,np.float32);T=np.array(T);return P[T.ravel()],np.arange(T.size).reshape(-1,3)
    can=lathe([(0,0),(.130,0),(.134,.004),(.134,.020),(.137,.021),(.137,.041),(.133,.045),(.118,.045),(.115,.042),(.03,.042),(.027,.045),(0,.045)]);lab=box((0,.0455,.075),(.055,.0006,.022),None,.0002);hard('reel',[('metal',[(*can,(.40,.40,.38))],.4),('paper',[(*lab,(.62,.55,.40))],.1)])
    cs=[(*box((0,.008,0),(.050,.0075,.032)),(.055,.05,.045)),(*box((0,.0158,-.004),(.043,.0006,.019),None,.0002),(.60,.52,.36))];hard('cassette',[('paper',cs,.5)])
    hard('battery',[('metal',[(*box((0,.055,0),(.034,.05,.034)),(.30,.05,.03)),(*box((0,.108,0),(.030,.004,.030)),(.05,.05,.05)),(*lathe([(.0,.112),(.006,.112),(.006,.122),(0,.122)],12),(.6,.5,.3))],.4)])
    a=tube([V(-.05,.015,0),V(.05,.015,0)],.011,14);hard('fuse',[('metal',[(*a,(.55,.45,.35)),(*tube([V(-.06,.015,0),V(-.035,.015,0)],.0135,14),(.6,.42,.2)),(*tube([V(.035,.015,0),V(.06,.015,0)],.0135,14),(.6,.42,.2))],.6)])
    base=lathe([(0,0),(.075,0),(.078,.01),(.075,.05),(.05,.062),(.045,.075),(.0,.075)]);top=lathe([(0,.245),(.05,.245),(.055,.225),(.045,.215),(0,.215)]);w=[tube([V(.052*np.cos(q),.07,.052*np.sin(q)),V(.060*np.cos(q),.145,.060*np.sin(q)),V(.048*np.cos(q),.22,.048*np.sin(q))],.0028,7) for q in(0,1.57,3.14,4.71)];hd=tube([V(-.065,.2,0),V(-.06,.30,0),V(0,.34,0),V(.06,.30,0),V(.065,.2,0)],.0028,7);fl=sphere(V(0,.12,0),(.012,.028,.012),10)
    hard('lantern',[('metal',[(*base,(.25,.07,.045)),(*top,(.25,.07,.045)),(*hd,(.2,.2,.2))]+[(*x,(.2,.2,.2)) for x in w],.4),('glow',[(*fl,(1.,.48,.14))],1.)])
    # barraca rasgada
    n=60;u,w_=np.meshgrid(np.linspace(-1,1,n),np.linspace(-1,1,n),indexing='ij');q=np.c_[u.ravel(),w_.ravel()];y=1.15*(1-np.abs(q[:,0]))**.92;y=y*(1-.35*np.clip(q[:,1]*1.2,0,1)**2);nz=fbm(np.c_[q*3,q[:,:1]*0],4)-.5;P=np.c_[q[:,0]*1.05+nz*.10,np.maximum(y+nz*.22-.05*np.sin(q[:,1]*8)**2*(1-np.abs(q[:,0])),.01),q[:,1]*1.25+nz*.05].astype(np.float32)
    T=np.array([t for i in range(n-1) for k in range(n-1) for t in((i*n+k,i*n+k+1,(i+1)*n+k),((i+1)*n+k,i*n+k+1,(i+1)*n+k+1))]);rip=fbm(np.c_[q*4.3+7,q[:,:1]*0+2],3);T=T[(rip[T]<.63).all(1)];c=lerp(np.tile(V(.20,.17,.095),(len(P),1)),V(.07,.06,.035),fbm(np.c_[q*6,q[:,:1]],4)*1.9-.5);v,T=pack(P,T,c,.2);poles=[tube([V(0,-.1,-1.2),V(0,1.14,-1.2)],.014,8),tube([V(0,-.1,1.2),V(.1,.72,1.2)],.014,8)];p2,t2,c2=join([(*x,(.22,.15,.09)) for x in poles]);v2,t2=pack(p2,t2,c2,.2);K.proto('tent',[(M['canvas'],v,T),(M['wood'],v2,t2)])
    # câmera de cinema em tripé
    L=[tube([V(0,1.25,0),V(.5*np.cos(q),0,.5*np.sin(q))],[.016,.011],8) for q in(.5,2.6,4.7)];cm=[(*box((0,1.38,0),(.055,.085,.13)),(.05,.05,.052)),(*box((0,1.27,0),(.05,.02,.06)),(.09,.09,.09))];R=rot('z',np.pi/2);mg=[]
    for z,yy in((-.075,1.54),(.085,1.56)): a,b=lathe([(0,-.022),(.085,-.022),(.088,-.018),(.088,.018),(.085,.022),(0,.022)]);mg.append(((a@R.T+V(0,yy,z)).astype(np.float32),b,(.06,.06,.062)))
    a,b=lathe([(0,0),(.028,0),(.028,.05),(.036,.055),(.036,.09),(.030,.09),(.026,.075),(0,.075)]);le=((a@rot('x',np.pi/2).T+V(0,1.39,.13)).astype(np.float32),b,(.07,.07,.07));hard('camera',[('wood',[(*x,(.22,.13,.07)) for x in L],.3),('metal',cm+mg+[le],.4)])
    # torre de rádio 26 m
    P=[];H=26;leg=lambda y,k:V((1.15-.95*y/H)*[1,1,-1,-1][k],y,(1.15-.95*y/H)*[1,-1,-1,1][k]);c=(.24,.14,.09)
    for k in range(4): P.append((*tube([leg(0,k),leg(H,k)],[.045,.028],8),c))
    for i in range(18):
        a,b=i*H/18,(i+1)*H/18
        for k in range(4): P+=[(*tube([leg(a,k),leg(b,(k+1)%4)],.014,6),c),(*tube([leg(b,k),leg(a,(k+1)%4)],.014,6),c),(*tube([leg(b,k),leg(b,(k+1)%4)],.016,6),c)]
    P.append((*tube([V(0,H,0),V(0,H+3.2,0)],[.03,.012],8),c));hard('tower',[('metal',P,.3),('glow',[(*sphere(V(0,H+.2,0),.13,12),(1.,.05,.02))],1.)])
    # bancada do rádio com caixa de força
    W=(.20,.14,.085);hard('bench',[('wood',[(*box((0,.80,0),(.75,.025,.34)),W)]+[(*box((x,.39,z),(.04,.39,.04)),W) for x in(-.68,.68) for z in(-.27,.27)]+[(*box((0,.3,-.02),(.66,.015,.27)),W)]+[(*box((0,1.02+.21*i,-.36),(.76,.098,.013)),W) for i in range(5)]+[(*box((x,1.1,-.40),(.05,1.1,.04)),W) for x in(-.74,.74)]+[(*box((0,2.12,.1),(.95,.018,.62),rot('x',.12)),W)],.2),('metal',[(*box((.52,.98,-.24),(.13,.17,.09)),(.20,.23,.19)),(*box((.52,1.0,-.145),(.09,.10,.008)),(.08,.08,.08)),(*tube([V(.52,1.14,-.3),V(.52,2.3,-.35)],.012,8),(.1,.1,.1))],.4)])
    # portão, placa, cruz, cerca, estaca, boneco de gravetos
    G=[(*tube([V(-2.2,h,0),V(2.2,h,0)],.024,10),(.33,.31,.27)) for h in(.35,.62,.90,1.18,1.42)]+[(*tube([V(x,.3,0),V(x,1.46,0)],.028,10),(.33,.31,.27)) for x in(-2.2,0,2.2)]+[(*tube([V(-2.2,.35,.02),V(2.2,1.42,.02)],.018,8),(.33,.31,.27))]+[(*tube([V(x,-.4,0),V(x,2.0,0)],.075,14),(.26,.20,.15)) for x in(-2.4,2.4)];hard('gate',[('metal',G,.3)])
    hard('sign',[('wood',[(*box((x,.75,0),(.055,.95,.055)),W) for x in(-.7,.7)]+[(*box((0,1.05+.21*i,.065),(.86,.098,.016)),(.17,.115,.07)) for i in range(3)],.2)])
    hard('cross',[('wood',[(*box((0,.45,0),(.045,.62,.025),rot('z',.06)),(.22,.18,.14)),(*box((0,.72,.03),(.27,.042,.018),rot('z',-.05)),(.22,.18,.14))],.2)])
    hard('fence',[('wood',[(*box((x,.5,0),(.05,.75,.05),rot('z',.04*(-1)**i)),W) for i,x in enumerate((-1.4,0,1.4))]+[(*box((0,y,.06),(1.6,.055,.016),rot('z',r)),W) for y,r in((.92,.015),(.52,-.03))],.2)])
    P=[]
    for a,b in(((0,.1,0),(0,.95,0)),((-.42,1.02,0),(.40,.62,.03)),((.42,1.02,0),(-.40,.62,-.03)),((0,.45,0),(-.22,0,.02)),((0,.45,0),(.22,0,-.02)),((-.10,.95,0),(.12,1.18,0)),((.10,.95,0),(-.12,1.18,0))):
        for q in range(3): o=rng.normal(0,.014,3);P.append((*tube([V(*a)+o,(V(*a)+V(*b))/2+rng.normal(0,.02,3),V(*b)+rng.normal(0,.03,3)],[.011,.009,.004],6),(.15,.105,.07)))
    hard('effigy',[('wood',P,.2)])
    # gota de sangue, tendão, corda de carne
    a,b=sphere(V(0,0,0),1.,8);v,b=pack(a,b,np.tile(V(.16,.004,.003),(len(a),1)),1.);K.proto('drop',[(M['gore'],v,b)])
    pts=[V(.03*np.sin(t*9),t,.03*np.cos(t*7)) for t in np.linspace(0,1,14)];P=[];
    for q in range(5): o=rng.normal(0,.35,3)*V(1,0,1);P.append((*tube([p*V(6,1,6)+o*(1-.75*np.sin(p[1]*3.14)) for p in pts],[.30-.20*np.sin(p[1]*3.14) for p in pts],7),(.27,.035,.025)))
    p,T,c=join(P);v,T=pack(p,T,c,1.);K.proto('sinew',[(M['gore'],v,T)])
t=time.time();monster();print('monstro',round(time.time()-t,1));victim();corpses();props()
K.write(argv[0]);print('tris',K.ni//3,'ossos',len(K.bones),os.path.getsize(argv[0])//2**20,'MB',round(time.time()-t),'s')
