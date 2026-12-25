// lanterna de mão velha: refletor torto, lente suja, borda que se desfaz
float coneOf(vec3 d){float c=dot(d,F.flDir);if(c<=.2)return 0.;float m=sqrt(max(1.-F.flCos*F.flCos,0.))/F.flCos;vec3 R=normalize(F.right-F.flDir*dot(F.right,F.flDir)),U=cross(R,F.flDir);vec2 q=vec2(dot(d,R),dot(d,U))/(c*m);
 q=mat2(.94,.34,-.34,.94)*q*vec2(.86,1.12);float r=length(q);if(r>2.3)return 0.;vec2 a=q/max(r,1e-3);
 float w=vnA(vec3(a*1.7+4.,.5))*.55+vnA(vec3(a*4.3+9.,2.5))*.30;float x=r/(.62+w*.75);
 vec2 h=q-vec2(.17,-.12);float hot=exp(-dot(h,h)*5.5)+.35*exp(-dot(q+vec2(.30,-.22),q+vec2(.30,-.22))*4.);
 float dirt=.45+1.1*vnA(vec3(q*3.1+2.,7.))*(.6+.8*vnA(vec3(q*8.3,3.)));
 return (.95*hot+.30*exp(-x*x*1.5)*dirt+.085*exp(-r*1.1))*smoothstep(2.3,1.2,r)*mix(1.,dirt,.35);}
const vec3 FLC=vec3(1.,.90,.74);
vec3 flash(vec3 p,out vec3 l,out float dist){vec3 d=F.flPos-p;dist=length(d);l=d/dist;return FLC*F.flPow*coneOf(-l)/(dist*dist*.30+dist*.95+2.3);}
