"""Converte os scans do Poly Haven em world.pak, reduzindo as agulhas por amostragem estocástica."""
import sys,os,json,ctypes,numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from pak import *; from PIL import Image
R,OUT,CC=sys.argv[1:4]; lib=ctypes.CDLL(CC); rng=np.random.default_rng(7); K=Pak()
D={5126:np.float32,5125:np.uint32,5123:np.uint16,5121:np.uint8};N={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def acc(g,b,i):
    a=g['accessors'][i];v=g['bufferViews'][a['bufferView']];n=N[a['type']];o=v.get('byteOffset',0)+a.get('byteOffset',0)
    return np.frombuffer(b,D[a['componentType']],a['count']*n,o).reshape(-1,n)
def img(p,s,mode='RGB'): return np.asarray(Image.open(p).convert(mode).resize((s,s),Image.LANCZOS))
def pbr(diff,nor,arm,size,alpha=None,rough_only=None,**kw):
    a=np.dstack([img(diff,size),img(alpha,size,'L') if alpha else np.full((size,size),255,np.uint8)])
    n=img(nor,size); r=img(arm,size)
    n=np.dstack([n[...,0],n[...,1],r[...,1] if rough_only is None else img(rough_only,size)[...,0],r[...,0] if rough_only is None else np.full((size,size),255,np.uint8)])
    return K.mat(K.texture(a,1),K.texture(n,0),**kw)
def alpha(a): 
    for e in('jpg','png'):
        if os.path.exists(f'{R}/{a}/alpha.{e}'): return f'{R}/{a}/alpha.{e}'
class Model:
    def __init__(s,a,size=1024,foliage=(),share=None):
        s.a=a; s.g=json.load(open(f'{R}/{a}/{a}.gltf')); s.b=np.memmap(f'{R}/{a}/'+s.g['buffers'][0]['uri'],np.uint8,'r'); s.m=[]
        for m in s.g['materials']:
            if share and m['name'] in share: s.m.append(share[m['name']]); continue
            pm=m.get('pbrMetallicRoughness',{}); u=lambda t:f"{R}/{a}/"+s.g['images'][s.g['textures'][t['index']]['source']]['uri']
            if 'baseColorTexture' not in pm or 'normalTexture' not in m: s.m.append(K.mat(-1,-1,flags=128) if a=='pine_sapling_medium' else s.m[0] if s.m else -1); continue
            fol=any(k in m['name'] for k in foliage); arm=u(pm['metallicRoughnessTexture'])
            s.m.append(pbr(u(pm['baseColorTexture']),u(m['normalTexture']),arm,size,alpha(a) if fol else None,arm if '_rough_' in arm else None,flags=3 if fol else 128 if a in('pine_tree_01','fir_tree_01','pine_sapling_medium') and not any(k in m['name'] for k in('twig','dead')) else 0))
    def geom(s,mi,keep=None,grow=1.):
        o=[]
        for p in s.g['meshes'][mi]['primitives']:
            A=p['attributes']; P=acc(s.g,s.b,A['POSITION']); Nn=acc(s.g,s.b,A['NORMAL']); T=acc(s.g,s.b,A['TEXCOORD_0']) if 'TEXCOORD_0' in A else np.zeros((len(P),2),np.float32)
            I=acc(s.g,s.b,p['indices']).astype(np.uint32).reshape(-1,3); fol='twig' in s.g['materials'][p['material']]['name']
            if keep and fol and len(I)>keep:
                L=np.zeros(len(P),np.uint32); I=np.ascontiguousarray(I); lib.cc(L.ctypes.data_as(ctypes.c_void_p),len(P),I.ctypes.data_as(ctypes.c_void_p),ctypes.c_uint64(len(I)))
                f=keep/len(I); cnt=np.bincount(L[I[:,0]],minlength=len(P)); r=rng.random(len(P)); ok=(r<f)|(cnt>400)&(r<.35); I=I[ok[L[I[:,0]]]]
                u,inv=np.unique(I,return_inverse=True); I=inv.reshape(-1,3).astype(np.uint32); P=P[u].copy();Nn=Nn[u];T=T[u];L=L[u]
                _,l=np.unique(L,return_inverse=True); c=np.bincount(l).astype(np.float32); cen=np.stack([np.bincount(l,P[:,k])/c for k in range(3)],1)
                P=(cen[l]+(P-cen[l])*grow).astype(np.float32)
            nm_=s.g['materials'][p['material']]['name']
            if 'tree_01_trunk' in nm_: P=bark(P,Nn,I,.030)
            if s.a=='pine_sapling_medium' and 'twig' not in nm_: P,Nn,T,I=subdiv(P,Nn,I,.014,2.6); P=bark(P,Nn,I,.016)
            o.append((s.m[p['material']],verts(P,Nn,T),I))
        return o
def emit(name,geoms): K.proto(name,geoms)
_b=np.asarray(Image.open(f'{R}/textures/pine_bark_Displacement.jpg').convert('L').resize((1024,1024),Image.LANCZOS),np.float32);_b=np.clip((_b-np.percentile(_b,1))/(np.percentile(_b,99)-np.percentile(_b,1)),0,1)
def bilin(u,v):
    x=(u%1)*1024-.5;y=(v%1)*1024-.5;i=np.floor(x).astype(int);j=np.floor(y).astype(int);f=x-i;g=y-j;t=lambda a,b:_b[b%1024,a%1024]
    return (t(i,j)*(1-f)+t(i+1,j)*f)*(1-g)+(t(i,j+1)*(1-f)+t(i+1,j+1)*f)*g
BS=.95 # repetições por metro; igual a barkTri() no shader
def bark(P,N,I,amp):
    '''desloca o tronco escaneado com a mesma projeção tripla usada no shader'''
    N=N/np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-6);w=np.abs(N)**6;w/=w.sum(1,keepdims=True)
    h=bilin(P[:,2]*BS,-P[:,1]*BS)*w[:,0]+bilin(P[:,2]*BS,-P[:,0]*BS)*w[:,1]+bilin(P[:,0]*BS,-P[:,1]*BS)*w[:,2]
    k=np.clip((7.5-P[:,1])/3,0,1)
    return (P+N*((h-.55)*amp*k)[:,None]).astype(np.float32)
def subdiv(P,N,I,h,ymax):
    '''divide arestas longas (base do tronco) mantendo a malha fechada'''
    I=I.astype(np.int64)
    for _ in range(7):
        E=np.sort(np.stack([I[:,[0,1]],I[:,[1,2]],I[:,[2,0]]],1),2);k=E[...,0]*len(P)+E[...,1];u,inv=np.unique(k.ravel(),return_inverse=True);a,b=u//len(P),u%len(P)
        L=np.linalg.norm(P[a]-P[b],axis=1);y=np.minimum(P[a,1],P[b,1]);hh=np.where(y<ymax,h*(1+y.clip(0)*.6),1e9);cut=L>hh*1.35
        if not cut.any() or len(I)>260000: break
        id_=np.full(len(u),-1);id_[cut]=len(P)+np.arange(cut.sum());P=np.concatenate([P,(P[a[cut]]+P[b[cut]])/2]).astype(np.float32);n=N[a[cut]]+N[b[cut]];N=np.concatenate([N,n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-6)]).astype(np.float32)
        m=id_[inv].reshape(-1,3);c=(m>=0).sum(1);o=[I[c==0]]
        s=np.where(c==3)[0];A,B,C=I[s].T;x,y_,z=m[s].T;o+=[np.stack(t,1) for t in((A,x,z),(x,B,y_),(z,y_,C),(x,y_,z))]
        for r in range(3):
            R_=np.roll(I,-r,1);M=np.roll(m,-r,1)
            s=np.where((c==1)&(M[:,0]>=0))[0];A,B,C=R_[s].T;x=M[s,0];o+=[np.stack([A,x,C],1),np.stack([x,B,C],1)]
            s=np.where((c==2)&(M[:,2]<0))[0];A,B,C=R_[s].T;x,y_=M[s,0],M[s,1];o+=[np.stack([A,x,C],1),np.stack([x,y_,C],1),np.stack([x,B,y_],1)]
        I=np.concatenate(o)
    return P,N,np.zeros((len(P),2),np.float32),I.astype(np.uint32)
sz=dict(size=2048)
m=Model('pine_tree_01',foliage=['twig'])
for i,c in enumerate('abc'): emit('pine_'+c,m.geom(i,900000,1.42))
for i,c in enumerate('abc'): emit('snagp_'+c,m.geom(i,42000,1.5))
m=Model('fir_tree_01',foliage=['twig'])
for i,c in enumerate('abc'): emit('fir_'+c,m.geom(i,800000,1.34))
for i,c in enumerate('abc'): emit('snagf_'+c,m.geom(i,36000,1.5))
m=Model('pine_sapling_small',foliage=['twig'])
for i,c in enumerate('abc'): emit('pines_'+c,m.geom(i,45000,1.4))
m=Model('fir_sapling',foliage=['twig'])
for i,c in enumerate('abc'): emit('firs_'+c,m.geom(i,45000,1.5))
m=Model('fern_02',foliage=['fern']); F=[m.geom(i)[0] for i in range(4)]
for i in range(4): emit(f'fern_{i}',[F[i]])
def patch(name,parts,n,rad,sc):
    vs=[];is_=[];o=0;mt=parts[0][0]
    for k in range(n):
        _,v,i=parts[rng.integers(len(parts))]; a=rng.random()*6.283;s=rng.uniform(*sc);c_,s_=np.cos(a),np.sin(a);r=rad*np.sqrt(rng.random());t=rng.random()*6.283
        w=v.copy();P=v['p'];w['p']=np.stack([(P[:,0]*c_-P[:,2]*s_)*s+r*np.cos(t),P[:,1]*s,(P[:,0]*s_+P[:,2]*c_)*s+r*np.sin(t)],1); w['n']=octn(np.tile([0,1,0],(len(v),1)).astype(np.float32)+rng.normal(0,.25,(len(v),3)))
        vs.append(w);is_.append(i+o);o+=len(v)
    emit(name,[(mt,np.concatenate(vs),np.concatenate(is_))])
m=Model('grass_medium_01',foliage=['grass']); G=[m.geom(i)[0] for i in (0,2,3,4,5,6,7,8)]
for i in range(4): patch(f'grass_{i}',G,46,1.1,(.9,1.9))
m=Model('moss_01',foliage=['moss']); G=[m.geom(i)[0] for i in range(12)]
for i in range(2): patch(f'moss_{i}',G,700,.45,(.8,1.6))
m=Model('nettle_plant',foliage=['nettle']); G=[m.geom(i)[0] for i in (0,1,4,5)]
for i in range(2): patch(f'nettle_{i}',G,9,.55,(2.2,4.2))
m=Model('shrub_04',foliage=['shrub']); emit('shrub',m.geom(0))
for a,n in [('dead_tree_trunk',1),('dead_tree_trunk_02',1),('tree_stump_01',1),('tree_stump_02',1),('pine_roots',2),('root_cluster_01',1),('boulder_01',1)]:
    m=Model(a,2048)
    for i in range(n): emit(a+('_'+str(i) if n>1 else ''),m.geom(i))
m=Model('bark_debris_01')
for i in range(4): emit(f'bark_{i}',m.geom(i))
m=Model('dry_branches_medium_01')
for i in range(3): emit(f'branch_{i}',m.geom(i))
for a,n in [('rock_moss_set_01',6),('rock_moss_set_02',7)]:
    m=Model(a,2048)
    for i in range(n): emit(f'rock{a[-1]}_{i}',m.geom(i))
m=Model('vintage_radio_transceiver'); g=[]
for nd in m.g['nodes']:
    if 'mesh' not in nd or nd.get('rotation') : 
        if 'mesh' not in nd: continue
    q=np.array(nd.get('rotation',[0,0,0,1]));S=np.array(nd.get('scale',[1,1,1]));t=np.array(nd.get('translation',[0,0,0]));x,y,z,w=q
    M=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
    for mt,v,i in m.geom(nd['mesh']): v=v.copy();v['p']=(v['p']*S)@M.T+t;g.append((mt,v,i))
emit('radio',g)
m=Model('vintage_flashlight'); emit('flashlight',m.geom(0)[:1])
# solo: albedo+altura, normal+rugosidade
nm=len(K.mats)
for a in ['forrest_ground_01','forest_leaves_03','brown_mud_leaves_01','forest_ground_04']:
    p=f'{R}/textures/{a}_'; h=np.asarray(Image.open(p+'Displacement.jpg').convert('L').resize((2048,2048)),np.float32); h=(h-h.min())/(h.max()-h.min())*255
    A=np.dstack([img(p+'Diffuse.jpg',2048),h.astype(np.uint8)]); n=img(p+'nor_gl.jpg',2048); B=np.dstack([n[...,0],n[...,1],img(p+'Rough.jpg',2048)[...,0],np.full((2048,2048),255,np.uint8)])
    K.mat(K.texture(A,1),K.texture(B,0),flags=0)
p=f'{R}/textures/pine_bark_';A=np.dstack([img(p+'Diffuse.jpg',2048),np.asarray(Image.fromarray((_b*255).astype(np.uint8)).resize((2048,2048),Image.BICUBIC))]);n=img(p+'nor_gl.jpg',2048);K.mat(K.texture(A,1),K.texture(np.dstack([n[...,0],n[...,1],img(p+'Rough.jpg',2048)[...,0],np.full((2048,2048),255,np.uint8)]),0))
open(OUT+'.ground','w').write(str(nm))
K.write(OUT); print('mats',len(K.mats),'tex',len(K.tex),'tris',K.ni//3,'verts',K.nv,os.path.getsize(OUT)//2**20,'MB; solo no material',nm)
