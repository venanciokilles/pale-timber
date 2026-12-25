"""Baixa os assets CC0 do Poly Haven para assets/raw (retoma e confere MD5)."""
import json,os,sys,urllib.request,hashlib,concurrent.futures as c
root=sys.argv[1]
M={'fern_02':'2k','dead_tree_trunk':'2k','dead_tree_trunk_02':'2k','tree_stump_01':'2k','tree_stump_02':'2k','pine_roots':'2k','root_cluster_01':'2k','bark_debris_01':'2k','dry_branches_medium_01':'2k','rock_moss_set_01':'2k','rock_moss_set_02':'2k','boulder_01':'2k','grass_medium_01':'2k','moss_01':'2k','nettle_plant':'2k','vintage_radio_transceiver':'2k','vintage_flashlight':'2k','shrub_04':'2k','pine_sapling_small':'2k','fir_sapling':'2k','pine_sapling_medium':'1k','fir_tree_01':'1k','pine_tree_01':'1k'}
T=['forest_ground_04','forrest_ground_01','forest_leaves_03','brown_mud_leaves_01','pine_bark']
UA={'User-Agent':'asset-fetch/1.0'}
def api(a): return json.load(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/'+a,headers=UA),timeout=60))
jobs=[]
for a,r in M.items():
    g=api(a)['gltf'][r]['gltf']; jobs.append((g['url'],f'{a}/{a}.gltf',g['md5']))
    for p,i in g['include'].items():
        assert '..' not in p and not p.startswith('/'); jobs.append((i['url'],f'{a}/{p}',i['md5']))
for a in T:
    f=api(a)
    for k in('Diffuse','nor_gl','Rough','Displacement'): x=f[k]['2k']['jpg']; jobs.append((x['url'],f'textures/{a}_{k}.jpg',x['md5']))
x=api('rogland_clear_night')['hdri']['2k']['hdr']; jobs.append((x['url'],'sky.hdr',x['md5']))
def get(j):
    u,p,m=j; p=os.path.join(root,p); os.makedirs(os.path.dirname(p),exist_ok=True)
    for t in range(4):
        if os.path.exists(p):
            h=hashlib.md5()
            with open(p,'rb') as f:
                while b:=f.read(1<<20): h.update(b)
            if h.hexdigest()==m: return None
        try:
            with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=120) as r,open(p,'wb') as f:
                while b:=r.read(1<<20): f.write(b)
        except Exception as e: err=e
    return 'FALHOU '+p
bad=[b for b in c.ThreadPoolExecutor(6).map(get,jobs) if b]
print(len(jobs),'arquivos;',bad or 'todos conferidos')
