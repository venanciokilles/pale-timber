"""Mapas alpha das folhagens (o glTF do Poly Haven os omite)."""
import json,os,sys,urllib.request
root=sys.argv[1];UA={'User-Agent':'asset-fetch/1.0'}
o=lambda u:urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60).read()
for a,k,r in [('pine_tree_01','twig_alpha','1k'),('fir_tree_01','twig_alpha','1k'),('pine_sapling_small','twig_alpha','2k'),('fir_sapling','twigs_alpha','2k'),('fern_02','Alpha','2k'),('grass_medium_01','Alpha','2k'),('moss_01','Alpha','2k'),('nettle_plant','Alpha','2k'),('shrub_04','Alpha','2k')]:
    f=json.loads(o('https://api.polyhaven.com/files/'+a))[k][r];e='jpg' if 'jpg' in f else 'png'
    d=o(f[e]['url']);open(f'{root}/{a}/alpha.{e}','wb').write(d);print(a,e,len(d)//1024,'KB')
