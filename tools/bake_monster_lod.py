"""Corpo do monstro para meia distância: blender -b --python tools/bake_monster_lod.py -- assets/monster_lod.pak
Mesma pele e mesmos ossos, com as normais do corpo completo; o completo continua em uso de perto e na captura."""
import sys,os,struct,numpy as np
D=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,D);from pak import VT,ST;import bake_lod
def ler(f):
    b=np.memmap(f,np.uint8,'r');h=struct.unpack('<8I',b[4:36].tobytes());return b,h
_,hw=ler(D+'/../assets/world.pak');b,h=ler(D+'/../assets/creatures.pak');R=lambda o,n:b[o:o+n].tobytes();p=36+20*h[0]
pr={R(p+64*i,32).split(b'\0')[0].decode():(struct.unpack('<II',R(p+64*i+32,8)),R(p+64*i+40,24)) for i in range(h[1])};p+=64*h[1];ge=[struct.unpack('<5I',R(p+20*i,20)) for i in range(h[2])];p+=20*h[2]+40*h[6];vp=p;ip=vp+h[3]*24;sp=ip+h[4]*4
(g0,c),box=pr['monster'];O=[]
import bpy
from mathutils import kdtree
for k in range(g0,g0+c):
    m,v0,nv,i0,ni=ge[k];v=np.frombuffer(R(vp+v0*24,nv*24),VT);t=np.frombuffer(R(ip+i0*4,ni*4),np.uint32).reshape(-1,3).astype(np.int64);s=np.frombuffer(R(sp+v0*8,nv*8),ST)
    o,l=bake_lod.decim(v,t,.20 if len(t)>4000 else 1.);S=np.arange(nv) if nv<250000 else np.random.default_rng(1).choice(nv,250000,False)
    if len(o)==nv: sk=s
    else:
        kd=kdtree.KDTree(len(S));[kd.insert(q,i) for i,q in enumerate(v['p'][S].tolist())];kd.balance();sk=s[S[np.fromiter((kd.find(q)[1] for q in o['p'].tolist()),np.int64,len(o))]]
    O.append((m+hw[0],o,l,sk));print('monstro geom',k-g0,len(t),'->',len(l),flush=True)
with open(sys.argv[sys.argv.index('--')+1],'wb') as f:
    nv=sum(len(o[1]) for o in O);ni=sum(len(o[2])*3 for o in O);f.write(b'PTPK'+struct.pack('<8I',0,1,len(O),nv,ni,1,0,0)+b'monster~1'.ljust(32,b'\0')+struct.pack('<II',0,len(O))+box);a=i=0
    for m,v,t,s in O: f.write(struct.pack('<5I',m,a,len(v),i,len(t)*3));a+=len(v);i+=len(t)*3
    for q,ty in ((1,None),(2,np.uint32),(3,None)):
        for o in O: f.write((o[q].astype(ty) if ty else o[q]).tobytes())
