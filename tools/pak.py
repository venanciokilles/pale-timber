"""Formato .pak: cabeçalho, materiais, protos, geometrias, vértices (24 B), índices, pele, ossos, texturas."""
import numpy as np,struct
VT=np.dtype([('p','<f4',3),('n','<i2',2),('uv','<f2',2),('c','u1',4)])
ST=np.dtype([('b','u1',4),('w','u1',4)])
def octn(n):
    n=np.where(np.linalg.norm(n,axis=1,keepdims=True)<1e-6,np.array([0,1,0],np.float32),n); n=n/np.linalg.norm(n,axis=1,keepdims=True); a=np.abs(n).sum(1,keepdims=True); o=n[:,:2]/a
    m=n[:,2]<0; s=np.where(o>=0,1,-1); o[m]=((1-np.abs(o[:,::-1]))*s)[m]
    return np.round(np.clip(o,-1,1)*32767).astype(np.int16)
def verts(P,N,T=None,C=None):
    v=np.zeros(len(P),VT); v['p']=P; v['n']=octn(np.asarray(N,np.float32)); v['c']=255
    if T is not None: v['uv']=T
    if C is not None: v['c']=C
    return v
class Pak:
    def __init__(s): s.tex=[];s.mats=[];s.protos=[];s.geoms=[];s.v=[];s.i=[];s.s=[];s.nv=0;s.ni=0;s.bones=[]
    def texture(s,arr,srgb): s.tex.append((arr,srgb)); return len(s.tex)-1
    # flags: 1 alpha, 2 folhagem translúcida, 4 procedural (cor de vértice), 8 metal, 16 emissivo, 32 molhado, 64 pele/carne
    def mat(s,alb=-1,nrm=-1,flags=0,rough=1.,scale=1.): s.mats.append((alb,nrm,flags,rough,scale)); return len(s.mats)-1
    def proto(s,name,geoms):
        """geoms: lista de (mat, verts, idx[, skin])"""
        g0=len(s.geoms); lo=np.min([g[1]['p'].min(0) for g in geoms],0); hi=np.max([g[1]['p'].max(0) for g in geoms],0)
        for g in geoms:
            v,i=g[1],np.asarray(g[2],np.uint32).ravel(); s.geoms.append((g[0],s.nv,len(v),s.ni,len(i))); s.v.append(v); s.i.append(i)
            s.s.append(g[3] if len(g)>3 else None); s.nv+=len(v); s.ni+=len(i)
        s.protos.append((name,g0,len(geoms),lo,hi)); print(f'  {name}: {sum(len(g[2]) if np.ndim(g[2])>1 else len(g[2])//3 for g in geoms)//1000}k tris')
    def write(s,path):
        with open(path,'wb') as f:
            sk=any(x is not None for x in s.s)
            f.write(b'PTPK'+struct.pack('<8I',len(s.mats),len(s.protos),len(s.geoms),s.nv,s.ni,int(sk),len(s.bones),len(s.tex)))
            for m in s.mats: f.write(struct.pack('<iiIff',*m))
            for n,g,c,lo,hi in s.protos: f.write(n.encode()[:31].ljust(32,b'\0')+struct.pack('<II6f',g,c,*lo,*hi))
            for g in s.geoms: f.write(struct.pack('<5I',*g))
            for b in s.bones: f.write(b[0].encode()[:23].ljust(24,b'\0')+struct.pack('<i3f',b[1],*b[2]))
            for v in s.v: f.write(v.tobytes())
            for i in s.i: f.write(i.tobytes())
            if sk:
                for x,v in zip(s.s,s.v): f.write((x if x is not None else np.zeros(len(v),ST)).tobytes())
            for a,srgb in s.tex: f.write(struct.pack('<3I',a.shape[1],a.shape[0],int(srgb))+a.tobytes())
