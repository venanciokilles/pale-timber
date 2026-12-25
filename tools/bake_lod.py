"""Versões leves das árvores: blender -b --python tools/bake_lod.py -- saida.npz arvore...   (depois: python3 tools/bake_lod.py juntar assets/lod.pak *.npz)
~0 perto: modelo completo, agulhas opacas separadas das que precisam de recorte
~1 meia distância | ~2 longe e luz indireta (tudo opaco)"""
import sys,os,struct,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from pak import VT
OPQ=0x40000000
def world():
    b=np.memmap(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../assets/world.pak'),np.uint8,'r');h=struct.unpack('<8I',b[4:36].tobytes());p=36;R=lambda o,n:b[o:o+n].tobytes()
    mats=[struct.unpack('<iiIff',R(p+20*i,20)) for i in range(h[0])];p+=20*h[0];pr={R(p+64*i,32).split(b'\0')[0].decode():struct.unpack('<II',R(p+64*i+32,8)) for i in range(h[1])};p+=64*h[1]
    ge=[struct.unpack('<5I',R(p+20*i,20)) for i in range(h[2])];p+=20*h[2]+40*h[6];vp=p;p+=h[3]*24;ip=p;p+=h[4]*4+(h[3]*8 if h[5] else 0);tx=[]
    for i in range(h[7]): w,hh,s=struct.unpack('<3I',R(p,12));p+=12;tx.append((p,w,hh));p+=w*hh*4
    def geom(k): m,v0,nv,i0,ni=ge[k];return m,np.frombuffer(R(vp+v0*24,nv*24),VT),np.frombuffer(R(ip+i0*4,ni*4),np.uint32).reshape(-1,3).astype(np.int64)
    def alpha(m): q,w,hh=tx[mats[m][0]];return np.frombuffer(R(q,w*hh*4),np.uint8).reshape(hh,w,4)[...,3].astype(np.float32).reshape(hh//2,2,w//2,2).mean((1,3))/255
    return mats,pr,geom,alpha
def opaque(a,v,t):
    # triângulo é opaco se nenhum ponto amostrado cai no recorte (mesmo limiar do sombreador)
    H,W=a.shape;uv=v['uv'].astype(np.float32);N=10;ok=np.ones(len(t),bool);e=np.zeros(len(t),bool)|True
    for i in range(N+1):
        for j in range(N+1-i):
            q=uv[t[:,0]]*(1-(i+j)/N)+uv[t[:,1]]*(i/N)+uv[t[:,2]]*(j/N);x=q[:,0]*W-.5;y=q[:,1]*H-.5;xi=np.floor(x).astype(int);yi=np.floor(y).astype(int);fx=x-xi;fy=y-yi;g=lambda i,j:a[j%H,i%W]
            s=(g(xi,yi)*(1-fx)+g(xi+1,yi)*fx)*(1-fy)+(g(xi,yi+1)*(1-fx)+g(xi+1,yi+1)*fx)*fy;ok&=s>.46;e&=s<.36
    return ok,e
def sub(v,t): u,i=np.unique(t,return_inverse=True);return v[u],i.reshape(-1,3).astype(np.uint32)
def decim(v,t,ratio):
    import bpy;from mathutils import kdtree
    if ratio>=1 or len(t)<60: return v,t.astype(np.uint32)
    me=bpy.data.meshes.new('a');n=len(v);me.vertices.add(n);me.vertices.foreach_set('co',v['p'].astype(np.float32).ravel());me.loops.add(len(t)*3);me.loops.foreach_set('vertex_index',t.astype(np.int32).ravel());me.polygons.add(len(t));me.polygons.foreach_set('loop_start',np.arange(0,len(t)*3,3,dtype=np.int32))
    l=me.uv_layers.new(name='u');l.data.foreach_set('uv',v['uv'].astype(np.float32)[t.ravel()].ravel());me.update(calc_edges=True)
    ob=bpy.data.objects.new('a',me);bpy.context.collection.objects.link(ob);md=ob.modifiers.new('d','DECIMATE');md.ratio=ratio;md.use_collapse_triangulate=True
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();m=len(ev.vertices);P=np.zeros(m*3,np.float32);ev.vertices.foreach_get('co',P);P=P.reshape(-1,3);ev.calc_loop_triangles();L=np.zeros(len(ev.loop_triangles)*3,np.int32);ev.loop_triangles.foreach_get('vertices',L)
    LV=np.zeros(len(ev.loops),np.int32);ev.loops.foreach_get('vertex_index',LV);U=np.zeros(len(LV)*2,np.float32);ev.uv_layers[0].data.foreach_get('uv',U);U=U.reshape(-1,2);uv=np.zeros((m,2),np.float32);uv[LV]=U
    # normal e cor vêm do vértice original mais próximo
    S=np.arange(n) if n<250000 else np.random.default_rng(1).choice(n,250000,False);kd=kdtree.KDTree(len(S));[kd.insert(c,i) for i,c in enumerate(v['p'][S].tolist())];kd.balance();nn=S[np.fromiter((kd.find(c)[1] for c in P.tolist()),np.int64,m)]
    o=np.zeros(m,VT);o['p']=P;o['n']=v['n'][nn];o['c']=v['c'][nn];o['uv']=uv;bpy.data.objects.remove(ob);bpy.data.meshes.remove(me);return o,L.reshape(-1,3).astype(np.uint32)
def pieces(v,t):
    # peças soltas (raminhos de agulhas) por propagação do menor índice
    q=np.unique((v['p']*1e4).round().astype(np.int64),axis=0,return_inverse=True)[1].ravel();tt=q[t];l=np.arange(q.max()+1)
    while True:
        m=l[tt].min(1);n=l.copy()
        for i in range(3): np.minimum.at(n,l[tt[:,i]],m);np.minimum.at(n,tt[:,i],m)
        while True:
            k=n[n]
            if (k==n).all(): break
            n=k
        if (n==l).all(): return np.unique(l[tt[:,0]],return_inverse=True)[1].ravel()
        l=n
def thin(v,t,l,keep,sc):
    # tira raminhos inteiros e aumenta um pouco os que ficam: mesma massa de copa, sem deformar nenhum
    s=keep[l];t=t[s];l=l[s];q=v[t.ravel()].copy();L=np.repeat(l,3);n=len(keep);w=np.maximum(np.bincount(L,minlength=n),1);P=q['p'].astype(np.float64);c=np.stack([np.bincount(L,P[:,a],n)/w for a in range(3)],1)
    q['p']=c[L]+(P-c[L])*sc;u,i=np.unique(q,return_inverse=True);return u,i.reshape(-1,3).astype(np.uint32)
def make(name,W):
    mats,pr,geom,alpha=W;g0,c=pr[name];out={0:[],1:[],2:[]}
    for k in range(g0,g0+c):
        m,v,t=geom(k)
        if mats[m][2]&1:
            a=alpha(m);op,em=opaque(a,v,t);mx=~op&~em
            if op.any(): out[0].append((m|OPQ,)+sub(v,t[op]))
            if mx.any(): out[0].append((m,)+sub(v,t[mx]))
            l=pieces(v,t);n=np.bincount(l);r=np.random.default_rng(3).random(len(n));small=n<=60;st=~small[l]
            out[1].append((m|OPQ,)+thin(v,t,l,small&(r<.45),1.3));out[2].append((m|OPQ,)+thin(v,t,l,small&(r<.13),2.1))
            if st.any(): v2,t2=sub(v,t[st]);t2=t2.astype(np.int64);out[1].append((m|OPQ,)+decim(v2,t2,.5));out[2].append((m|OPQ,)+decim(v2,t2,.14))
        else:
            out[0].append((m|OPQ,v,t.astype(np.uint32)));out[1].append((m|OPQ,)+decim(v,t,.5));out[2].append((m|OPQ,)+decim(v,t,.12))
    print(name,[sum(len(g[2]) for g in out[i]) for i in range(3)],'recorte',sum(len(g[2]) for g in out[0] if not g[0]&OPQ),flush=True);return out
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    if a[0]=='juntar':
        P=[];G=[];Vs=[];Is=[];nv=ni=0
        for f in a[2:]:
            z=np.load(f)
            for n in sorted({k.rsplit('|',2)[0] for k in z.files}):
                gs=[];i=0
                while f'{n}|{i}|v' in z.files: gs.append((int(z[f'{n}|{i}|m']),z[f'{n}|{i}|v'],z[f'{n}|{i}|t'].astype(np.int64)));i+=1
                # três caixas: base com raízes, tronco fino, copa. Raios na altura dos olhos só cruzam o tronco
                for part,(y0,y1) in zip('abc',((-99,.95),(.95,4.8),(4.8,999))):
                    g0=len(G);lo=np.full(3,9e9);hi=-lo
                    for m,v,t in gs:
                        y=v['p'][:,1][t].mean(1);s_=(y>=y0)&(y<y1)
                        if not s_.any(): continue
                        v2,t2=sub(v,t[s_]);t2=t2.ravel();G.append((m,nv,len(v2),ni,len(t2)));Vs.append(v2);Is.append(t2);nv+=len(v2);ni+=len(t2);lo=np.minimum(lo,v2['p'].min(0));hi=np.maximum(hi,v2['p'].max(0))
                    if len(G)>g0: P.append((n+part,g0,len(G)-g0,lo,hi))
        # ~3c: copa só para a luz indireta: 1 em cada KP triângulos, aumentado para manter a mesma área de cobertura
        KP=12;rg=np.random.default_rng(7)
        for n,g0,c,lo,hi in [p for p in P if p[0].endswith('~2c')]:
            gs=[(G[k][0],Vs[k],Is[k].reshape(-1,3).astype(np.int64)) for k in range(g0,g0+c)];g1=len(G);l2=np.full(3,9e9);h2=-l2
            for m,v,t in gs:
                t=t[rg.random(len(t))<1/KP]
                if not len(t): continue
                q=v[t.ravel()].copy();p=q['p'].reshape(-1,3,3);ce=p.mean(1,keepdims=True);q['p']=(ce+(p-ce)*KP**.5).reshape(-1,3);i=np.arange(len(q),dtype=np.uint32)
                G.append((m,nv,len(q),ni,len(i)));Vs.append(q);Is.append(i);nv+=len(q);ni+=len(i);l2=np.minimum(l2,q['p'].min(0));h2=np.maximum(h2,q['p'].max(0))
            P.append((n[:-3]+'~3c',g1,len(G)-g1,l2,h2))
        with open(a[1],'wb') as f:
            f.write(b'PTPK'+struct.pack('<8I',0,len(P),len(G),nv,ni,0,0,0))
            for n,g,c,lo,hi in P: f.write(n.encode()[:31].ljust(32,b'\0')+struct.pack('<II6f',g,c,*lo,*hi))
            for g in G: f.write(struct.pack('<5I',*g))
            for v in Vs: f.write(v.tobytes())
            for t in Is: f.write(t.tobytes())
        print('lod.pak',len(P),'modelos',ni//3000,'mil tris')
    else:
        W=world();d={}
        for n in a[1:]:
            for l,gs in make(n,W).items():
                for i,(m,v,t) in enumerate(gs): d[f'{n}~{l}|{i}|v']=v;d[f'{n}~{l}|{i}|t']=t;d[f'{n}~{l}|{i}|m']=m
        np.savez(a[0],**d)
