
 // ==== construções ====
 int mt[MT_N]={0},water=0;if(g){int G0=g->ground+5;mt[MT_WOOD]=G0+7;mt[MT_METAL]=G0+6;mt[MT_CLOTH]=G0+2;mt[MT_STRAW]=G0+5;auto nm=[&](int ty,float ro){return g->addMat(G0+7,4u|(uint32_t)ty<<8,ro);};mt[MT_STONE]=nm(13,.9f);water=nm(14,.04f);}
 auto up=[&](const std::string&n,Kit&k){for(int i=0;i<MT_N;i++)if(g&&!k.m[i].i.empty())g->addMesh((n+"#"+std::to_string(i)).c_str(),k.m[i].v,k.m[i].i,mt[i],0);};
 std::map<std::string,int> kitMask;
 auto kit=[&](const char*n,vec2 p,float yaw,float s,float rad=0,float upy=0,float al=.3f,bool rest=false){if(!kitMask.count(n)){Kit k;makeProp(n,k);int q=0;for(int i=0;i<MT_N;i++)if(!k.m[i].i.empty())q|=1<<i;kitMask[n]=q;up(n,k);}vec3 nn=normalize(mix(vec3(0,1,0),normal(p),al));mat4 m=place(at(p,upy),yaw,s,nn);for(int i=0;i<MT_N;i++)if(kitMask[n]>>i&1){int id=add(g?g->proto(std::string(n)+"#"+std::to_string(i)):0,m,1);if(rest)restless.push_back({id,p,yaw,s,upy});}if(rad>0){addCol(p,rad);if(rad>.4f)addOcc(p,rad,1.9f);}};
 for(size_t i=0;i<houses.size();i++){House&h=houses[i];HouseOut o;makeHouse(h,i+1,o);std::string n="casa"+std::to_string(i);up(n,o.k);mat4 m=place({h.p.x,h.y,h.p.y},h.yaw,1);for(int k=0;k<MT_N;k++)if(!o.k.m[k].i.empty())add(g?g->proto(n+"#"+std::to_string(k)):0,m,0);for(auto&c:o.cols)addCol(toWorld(h,{c.x,c.y}),c.z);for(auto&q:o.walls)walls.push_back({toWorld(h,q.a),toWorld(h,q.b),h.y+q.top});for(auto&q:o.op){vec2 c=toWorld(h,{q.c.x,q.c.z}),e=toWorld(h,{q.c.x+q.n.x,q.c.z+q.n.y});ops.push_back({{c.x,h.y,c.y},e-c,q.w,q.y0,q.y1,(int)i,q.door});}}
 auto H=[&](int i,float x,float z){return toWorld(houses[i],{x,z});};auto hl=[&](int i,float x,float z,float y,float k){vec2 q=H(i,x,z);lit(vec3(q.x,houses[i].y+y,q.y),vec3(1.f,.46f,.13f)*.55f*k,.03f);if(g)add(g->proto("lantern"),place({q.x,houses[i].y+y-.13f,q.y},i,1),1);};
 // água do charco
 if(g){MB b;const int N=40;for(int j=0;j<N;j++)for(int i=0;i<N;i++){vec2 a=vec2(i,j)/float(N)*36.f-18.f;float e=36.f/N;b.quad({a.x,0,a.y},{a.x,0,a.y+e},{a.x+e,0,a.y+e},{a.x+e,0,a.y},0,0);}g->addMesh("agua",b.v,b.i,water,0);add(g->proto("agua"),place({-84,pondY,-52},0,1),0);}
 kit("boat",{-79,-47},.7f,1.1f,.6f,.22f,0);kit("bridge",{-91,-58},.9f,1.15f,0,-.05f,0);put("skull",{-79.2f,-46.6f},1,1,1,0,.35f);
 // fazenda
 {vec2 f(34,-214);for(int i=0;i<4;i++){vec2 q=f+vec2(-14.f+i*9.f,8.f-(i%2)*13.f);kit("scare",q,i*1.7f,1.05f,.12f,0,0,true);}kit("line",f+vec2(-6,24),.3f,1);kit("cart",f+vec2(22,3),2.2f,1,.8f);kit("well",f+vec2(-19,3),0,1,.95f);kit("tank",f+vec2(30,-20),.4f,1,0);for(int i=0;i<4;i++){float a=.785f+i*1.571f+.4f;addCol(f+vec2(30,-20)+1.9f*vec2(cosf(a),-sinf(a)),.2f);}
  for(int i=0;i<9;i++)put("fence",f+vec2(-30.f+i*3.3f,-22.f+1.3f*sinf(i)),.06f*i,1,1,.9f);}
 // vilarejo
 kit("well",{141,4},0,1,.95f);kit("swing",{133,-12},.5f,1,.0f,0,0);kit("line",{150,8},1.2f,1);kit("cart",{126,8},.4f,1,.8f);for(int i=0;i<6;i++)kit("pole",{104.f+i*17.f,-22.f+i*2.5f+2*sinf(i*2.f)},.15f*sinf(i*3.f),1,.2f,0,0);
 // capela, com lápides mais antigas que as cruzes
 for(int i=0;i<11;i++){vec2 q=H(3,-5.2f-(i%2)*1.5f,-4.f+i*.85f);kit("grave",q,houses[3].yaw+R.r(-.15f,.15f),R.r(.8f,1.15f),.28f,0,.6f);}
 // campo sul
 kit("scare",{52,170},2.f,1.1f,.12f,0,0,true);kit("line",{70,150},2.f,1);kit("cart",{74,158},1.f,1,.8f);kit("well",{48,158},0,1,.95f);
 // ==== o que só aparece para quem demora ====
 {vec2 q(-46,36);for(int i=0;i<13;i++){float a=i*.4833f;vec2 c=q+2.1f*vec2(cosf(a),sinf(a));kit("chair",c,atan2f(-cosf(a),-sinf(a)),1,0,0,.4f,i==4);}put("effigy",q,1,.6f,1);scene("casa",q,4);} // treze cadeiras na moita
 {vec2 q(250,-236);kit("dinner",q,.4f,1,.8f);for(int i=0;i<6;i++){float x=-.75f+(i%3)*.75f;vec2 o(x,i<3?.95f:-.95f);vec2 c=q+vec2(o.x*cosf(.4f)+o.y*sinf(.4f),-o.x*sinf(.4f)+o.y*cosf(.4f));kit("chair",c,.4f+(i<3?3.14f:0.f),1,.18f);}put("skull",q+vec2(.1f,.25f),2,1,1,0,.87f);lantern(q+vec2(1.9f,.4f),.8f);scene("casa",q,6);} // jantar posto sob as árvores velhas
 {vec2 q(-120,-296);kit("bedout",q,.9f,1,.5f);kit("shoes",q+vec2(.8f,.3f),1.2f,1);kit("cradle",q+vec2(-1.5f,.4f),.5f,1,.35f);scene("casa",q,5);}
 {vec2 q(-196,-166);kit("door",q,.6f,1,0);addCol(q+vec2(cosf(.6f),-sinf(.6f))*.55f,.09f);addCol(q-vec2(cosf(.6f),-sinf(.6f))*.55f,.09f);scene("casa",q,5);}
 {vec2 q(204,-128);kit("stairs",q,2.1f,1,.5f);kit("shoes",q+vec2(sinf(2.1f),cosf(2.1f))*.9f,2.1f+3.14f,1);scene("casa",q,6);}
 {vec2 q(308,60);kit("mirror",q,-1.6f,1,.3f);kit("chair",q+vec2(-1.8f,.1f),1.57f,1,.2f,0,.3f);scene("casa",q,5);} // espelho e cadeira
 {vec2 q(-172,4);for(int i=0;i<8;i++){float a=i*.785f;put("cross",q+vec2(cosf(a),sinf(a))*(3.f+i*.45f),a,R.r(.7f,1.9f),1,.1f,0,.1f);}kit("cradle",q,.3f,1,.35f);scene("casa",q,5);} // berço intacto na mata queimada
 {vec2 q(-6,232);for(int i=0;i<9;i++)kit("shoes",q+vec2(-1.6f+i*.4f,.15f*sinf(i*2.f)),R.r(-.15f,.15f),i==8?.6f:R.r(.85f,1.05f));scene("casa",q,4);} // sapatos em fila
 {vec2 q(-312,-40);put("deer",q,.4f,1,1,.5f);for(int i=0;i<5;i++)put("ribcage",q+vec2(1.5f+i*.8f,.2f),1.5f,1.3f-.2f*i,1);scene("animal",q,5);}
 {vec2 q(-250,268);for(int i=0;i<17;i++){float a=i*2.4f,rr=.7f*sqrtf(i);put("effigy",q+rr*vec2(cosf(a),sinf(a)),a,R.r(.25f,.7f),1);}put("lantern",q,0,1,1);lit(at(q,.13f),vec3(1.f,.46f,.13f)*.25f);scene("casa",q,5);}
 {vec2 q(98,284);kit("swing",q,1.2f,1);kit("shoes",q+vec2(.6f,.9f),1.f,.6f);scene("casa",q,6);}
 for(int k=0;k<5;k++){static const vec2 c[]={{-190,-250},{330,140},{-20,-90},{-330,230},{216,266}};vec2 q=c[k];float a=k*1.3f;for(int i=0;i<14;i++){vec2 f=q+vec2(cosf(a),sinf(a))*(i*1.55f)+vec2(-sinf(a),cosf(a))*(i&1?.16f:-.16f);splats.push_back(vec4(at(f),.13f));splats.push_back(vec4(at(f+vec2(cosf(a),sinf(a))*.17f),.08f));}} // pegadas compridas
 // dentro das casas
 {static const int hs[]={0,5,8,11,16,17,18,20,21};int i=0;for(int k:hs)scenes.push_back({"casa",at(houses[k].p),3.2f}),(void)i;}
 put("corpse_sit",H(5,-1.6f,-1.7f),houses[5].yaw+.6f,1,1,.35f,.085f,0);splat(H(5,-1.5f,-1.4f),.5f);put("corpse_lay",H(17,.3f,1.2f),houses[17].yaw+1.2f,1,1,0,.06f,0);put("arm_loose",H(20,.2f,1.4f),2,1,1,0,.1f,0);put("corpse_hang",H(12,.4f,1.f),houses[12].yaw,1,1,.25f,1.15f,0);for(int i=0;i<4;i++)put("crow",H(12,-2.f+i*1.2f,3.f),i*2.f,1.1f,1,0,.08f,0);for(int i=0;i<5;i++)put("effigy",H(8,-1.f+i*.5f,1.4f),houses[8].yaw+3.14f,.35f+.1f*i,1,0,.085f,0);
 hl(4,1.45f,-.1f,.99f,.8f);hl(18,1.5f,-.1f,.99f,.7f);hl(3,.4f,-3.9f,1.f,.7f);hl(11,2.2f,-.1f,.99f,.8f);for(int i:{4,18,11}){int li=lights.size();for(size_t k=0;k<lights.size();k++)if(length(vec2(lights[k].p.x,lights[k].p.z)-houses[i].p)<4)li=k;if(li<(int)lights.size())shy.push_back({li,lights[li].p});} // a luz se apaga quando alguém chega
 {static const int hc[]={0,4,6,12,16,18,21,22};int n=12;for(int k:hc){vec2 q=H(k,houses[k].w*.25f-.2f,houses[k].kind==H_SHED?.6f:houses[k].kind==H_BARN?4.f:1.2f);vec3 pp(q.x,houses[k].y+.09f,q.y);items.push_back({I_CELL,n++,pp,false,place(pp,k,.8f),P("battery")});}}
 for(auto&x:scenes)if(length(vec2(x.p.x,x.p.z))<1e-3f)x.r=0;
