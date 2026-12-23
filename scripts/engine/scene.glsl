#pragma defs
//@seq @DIR@ @A@ @N@ @RATE@
#define FARZ 50.
const float DUR=@DUR@;
#pragma scene
uniform sampler2D IMG,IMG2;uniform float FR;
//<cam>
void camera(float t,out vec3 ro,out mat3 C,out float fl){fl=2.;ro=vec3((t/DUR-.5)*.35,0.,0.);C=mat3(1.);}
//</cam>
vec3 render(vec2 px,out float z){z=49.;vec2 uv=px/R;float k=T/DUR;float s=1./mix(@Z0@,@Z1@,k);vec2 f=vec2(@FX@,@FY@);vec2 q=f+(uv-f)*s;vec3 c=pow(mix(textureLod(IMG,q,0.).rgb,textureLod(IMG2,q,0.).rgb,FR),vec3(2.05));c*=@GAIN@;c=c/(1.+max(c-.70,0.)*.45);return c;}
vec2 map(vec3 p){return vec2(1e3);}
#pragma parts n=420 add=1
void part(int i,out vec3 p,out vec3 s,out mat3 M,out vec4 a){float f=float(i);vec3 r=vec3(h11(f+.4),h11(f*3.1+2.),h11(f*7.7+5.));bool em=i<260;M=mat3(1.);
 if(em){float per=mix(1.6,4.2,r.z);float ph=fract(T/per+r.x);float id=floor(T/per+r.x);vec3 q=vec3(h11(f+id*7.),h11(f*2.+id*3.),h11(f*3.+id*9.));float zz=mix(2.2,7.,q.z);p=vec3((q.x-.5)*zz*.62,(-.62+ph*mix(.7,1.5,q.y))*zz*.52,zz);p.x+=.22*sin(ph*7.+f)+(noise(vec3(p.xy*.8,T*.8))-.5)*.7*ph;float z=mix(.004,.012,r.y*r.y);s=vec3(z,z,-1.);a=vec4(sin(ph*PI)*(.4+.6*abs(sin(T*11.*r.z+f)))*@EM@,0.,0.,0.);if(@EM@<.01)s=vec3(0.);}
 else{float zz=mix(1.4,6.,r.z);p=vec3((r.x-.5)*zz*.62+.10*sin(T*.35+f),(fract(r.y+T*.010*(h11(f*9.)-.35))-.5)*zz*1.05+.05*sin(T*.5+f*2.),zz);float z=mix(.004,.016,h11(f*5.))*(zz<2.4?1.5:1.);s=vec3(z,z,-1.);a=vec4((.4+.6*sin(T*.7+f*3.))*@DU@*.08,1.,0.,0.);if(@DU@<.01)s=vec3(0.);}}
vec4 pshade(vec2 u,vec4 a,vec3 n,vec3 p,int i){float d=length(u);float k=a.y>.5?ss(1.,.35,d)*max(a.x,0.):exp(-d*d*3.5)*a.x;return vec4((a.y>.5?vec3(1.,.72,.42):vec3(7.,2.3,.40))*k,k);}
#pragma post
vec3 grade(vec3 c,vec3 b,vec2 u){c+=b*.10;c=c*1.04;c=c/(1.+max(c-.75,0.)*.55);vec2 v=u-.5;c*=1.-.55*dot(v,v);return c;}
