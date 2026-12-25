"""Preview de protos no Blender: preview.py -- pak saida.png dist alvoY nome[:giro] ..."""
import bpy,sys,struct,numpy as np,math
a=sys.argv[sys.argv.index('--')+1:];sys.path.insert(0,sys.path[0]);f=open(a[0],'rb');f.read(4);nm,np_,ng,nv,ni,sk,nb,nt=struct.unpack('<8I',f.read(32))
mats=[struct.unpack('<iiIff',f.read(20)) for _ in range(nm)];pr={}
for _ in range(np_): n=f.read(32).split(b'\0')[0].decode();pr[n]=struct.unpack('<II6f',f.read(32))
gs=[struct.unpack('<5I',f.read(20)) for _ in range(ng)];f.read(40*nb);o=f.tell()
VT=np.dtype([('p','<f4',3),('n','<i2',2),('uv','<f2',2),('c','u1',4)]);vs=np.memmap(a[0],VT,'r',o,(nv,));ix=np.memmap(a[0],np.uint32,'r',o+24*nv,(ni,))
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;x=0
m=bpy.data.materials.new('m');m.use_nodes=True;nt_=m.node_tree;b=nt_.nodes['Principled BSDF'];c=nt_.nodes.new('ShaderNodeVertexColor');c.layer_name='c';nt_.links.new(c.outputs[0],b.inputs['Base Color']);b.inputs['Roughness'].default_value=.45
sp=float(a[2])
for w in a[4:]:
    n,_,r=w.partition(':');g0,gc,*bb=pr[n]
    for k in range(g0,g0+gc):
        _,v0,vc,i0,ic=gs[k];v=vs[v0:v0+vc];i=ix[i0:i0+ic].reshape(-1,3);me=bpy.data.meshes.new(n);p=np.c_[v['p'][:,0],-v['p'][:,2],v['p'][:,1]]
        me.vertices.add(vc);me.vertices.foreach_set('co',p.ravel().astype(np.float32));me.loops.add(ic);me.loops.foreach_set('vertex_index',i.ravel().astype(np.int32));me.polygons.add(ic//3);me.polygons.foreach_set('loop_start',np.arange(0,ic,3,dtype=np.int32));me.update(calc_edges=True);me.shade_smooth()
        ca=me.color_attributes.new('c','FLOAT_COLOR','POINT');q=v['c']/255.;ca.data.foreach_set('color',np.c_[q[:,:3],np.ones(vc)].astype(np.float32).ravel());me.materials.append(m);ob=bpy.data.objects.new(n,me);sc.collection.objects.link(ob);ob.location.x=x;ob.rotation_euler.z=math.radians(float(r or 0))
    x+=sp*.8
cx=(x-sp*.8)/2;cam=bpy.data.cameras.new('c');cam.lens=50;co=bpy.data.objects.new('c',cam);sc.collection.objects.link(co);co.location=(cx,-sp*max(1.6,.8*len(a[4:])*1.3),float(a[3])+sp*.12);sc.camera=co;co.rotation_euler=(math.radians(86),0,0)
for loc,e,s in(((cx-3,-3,4),350,.7),((cx+4,1,3),200,1.)): l=bpy.data.lights.new('l','AREA');l.energy=e;l.size=s;lo=bpy.data.objects.new('l',l);sc.collection.objects.link(lo);lo.location=loc;import mathutils;lo.rotation_euler=(mathutils.Vector((cx,0,float(a[3])))-lo.location).to_track_quat('-Z','Y').to_euler()
sc.render.engine='CYCLES';sc.cycles.samples=24;sc.cycles.use_denoising=True;sc.render.resolution_x=1200;sc.render.resolution_y=750;sc.world=bpy.data.worlds.new('w');sc.world.color=(.03,.03,.035);sc.render.filepath=a[1];bpy.ops.render.render(write_still=True)
