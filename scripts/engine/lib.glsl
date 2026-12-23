#define PI 3.14159265
#ifndef STEPS
#define STEPS 150
#endif
#ifndef STEPK
#define STEPK 0.85
#endif
#ifndef SHK
#define SHK 12.
#endif
uniform float T; uniform vec2 R; uniform vec2 J; uniform float SEED; uniform sampler3D N3;
vec2 map(vec3 p);
void camera(float t,out vec3 ro,out mat3 C,out float fl);
float h11(float n){uint x=floatBitsToUint(n+.371)*1597334673U;x^=x>>15;x*=2246822519U;x^=x>>13;x*=3266489917U;x^=x>>16;return float(x)/4294967295.;}
float h21(vec2 p){uvec2 q=uvec2(ivec2(floor(p)))*uvec2(1597334673U,3812015801U);uint n=(q.x^q.y)*1597334673U;n^=n>>15;n*=2246822519U;n^=n>>13;return float(n)/4294967295.;}
float h31(vec3 p){return h21(vec2(h21(p.xy)*8191.,p.z));}
vec3 h33(vec3 p){float a=h31(p);return vec3(a,h11(a*917.+1.3),h11(a*531.+7.7));}
vec2 h22(vec2 p){float a=h21(p);return vec2(a,h11(a*917.+1.3));}
vec4 n4(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return textureLod(N3,(i+f+.5)/64.,0.);}
float noise(vec3 p){return n4(p).r;}
float fbm(vec3 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*noise(p);p=p*2.03+1.71;a*=.5;}return s;}
float fbm3(vec3 p){float a=.55,s=0.;for(int i=0;i<3;i++){s+=a*noise(p);p=p*2.07+1.71;a*=.48;}return s;}
mat2 rot(float a){float c=cos(a),s=sin(a);return mat2(c,-s,s,c);}
float sat(float x){return clamp(x,0.,1.);}
float ss(float a,float b,float x){return smoothstep(a,b,x);}
float smin(float a,float b,float k){float h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*k*.25;}
float smax(float a,float b,float k){return -smin(-a,-b,k);}
vec2 un(vec2 a,vec2 b){return a.x<b.x?a:b;}
float box(vec3 p,vec3 b){vec3 q=abs(p)-b;return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.);}
float rbox(vec3 p,vec3 b,float r){return box(p,b-r)-r;}
float box2(vec2 p,vec2 b){vec2 q=abs(p)-b;return length(max(q,0.))+min(max(q.x,q.y),0.);}
float cyl(vec3 p,float r,float h){vec2 d=vec2(length(p.xz)-r,abs(p.y)-h);return min(max(d.x,d.y),0.)+length(max(d,0.));}
float cap(vec3 p,vec3 a,vec3 b,float r){vec3 pa=p-a,ba=b-a;return length(pa-ba*sat(dot(pa,ba)/dot(ba,ba)))-r;}
float cap2(vec3 p,vec3 a,vec3 b,float r1,float r2){vec3 pa=p-a,ba=b-a;float h=sat(dot(pa,ba)/dot(ba,ba));return length(pa-ba*h)-mix(r1,r2,h);}
float ell(vec3 p,vec3 r){float a=length(p/r),b=length(p/(r*r));return a*(a-1.)/max(b,1e-5);}
float tor(vec3 p,float R0,float r){return length(vec2(length(p.xz)-R0,p.y))-r;}
float ccone(vec3 p,float h,float r1,float r2){vec2 q=vec2(length(p.xz),p.y);vec2 k1=vec2(r2,h),k2=vec2(r2-r1,2.*h);vec2 ca=vec2(q.x-min(q.x,q.y<0.?r1:r2),abs(q.y)-h);vec2 cb=q-k1+k2*sat(dot(k1-q,k2)/dot(k2,k2));float s=(cb.x<0.&&ca.y<0.)?-1.:1.;return s*sqrt(min(dot(ca,ca),dot(cb,cb)));}
mat3 lookm(vec3 ro,vec3 ta,float r){vec3 f=normalize(ta-ro),u=vec3(sin(r),cos(r),0.),s=normalize(cross(f,u));return mat3(s,cross(s,f),f);}
vec2 march(vec3 ro,vec3 rd,float tn,float tx){float t=tn;for(int i=0;i<STEPS;i++){vec2 h=map(ro+rd*t);if(abs(h.x)<.00045*t)return vec2(t,h.y);t+=h.x*STEPK;if(t>tx)break;}return vec2(tx,-1.);}
vec3 nrm(vec3 p,float e){vec3 n=vec3(0.);for(int i=0;i<4;i++){vec3 k=.5773*(2.*vec3(float(((i+3)>>1)&1),float((i>>1)&1),float(i&1))-1.);n+=k*map(p+k*e).x;}return normalize(n);}
float shadow(vec3 ro,vec3 rd,float tn,float tx){float r=1.,t=tn;for(int i=0;i<56;i++){float h=map(ro+rd*t).x;r=min(r,SHK*h/t);t+=clamp(h,.015,.6);if(r<.004||t>tx)break;}r=sat(r);return r*r*(3.-2.*r);}
float ao(vec3 p,vec3 n,float s){float o=0.,w=1.;for(int i=1;i<=5;i++){float h=s*float(i)*.2;o+=(h-map(p+n*h).x)*w;w*=.72;}return sat(1.-1.1*o/s);}
vec2 tuv(vec3 p,vec3 n){vec3 a=abs(n);return a.y>a.x&&a.y>a.z?p.xz:(a.x>a.z?p.zy:p.xy);}
// brick: x = mortar mask(0 mortar..1 brick), y = id hash, z = edge height
vec3 brick(vec2 u,vec2 s){float r=floor(u.y/s.y);u.x+=s.x*(.5*mod(r,2.)+.15*h11(r));vec2 c=vec2(floor(u.x/s.x),r);vec2 f=(fract(u/s)-.5)*s;vec2 q=.5*s-abs(f);float d=min(q.x,q.y);float w=s.y*.13;return vec3(ss(w*.35,w,d),h21(c+17.),ss(0.,w*2.6,d));}
float voro(vec2 p,out float id){vec2 i=floor(p),f=fract(p);float a=9.,b=9.;id=0.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=vec2(x,y);vec2 o=h22(i+g)*.8+.1;float d=length(g+o-f);if(d<a){b=a;a=d;id=h21(i+g+3.);}else if(d<b)b=d;}return b-a;}
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
float ggx(vec3 n,vec3 v,vec3 l,float a){vec3 h=normalize(v+l);float nh=sat(dot(n,h)),d=nh*nh*(a*a-1.)+1.;float f=.04+.96*pow(1.-sat(dot(v,h)),5.);return a*a/(PI*d*d)*f*.25/max(.1,mix(sat(dot(n,v)),1.,.4))*sat(dot(n,l));}
vec3 fireRamp(float d){return vec3(1.7,.42,.055)*d+vec3(1.5,1.0,.38)*d*d*1.6+vec3(.6,.6,.5)*d*d*d*d*2.;}
// curved temple tower, origin at base centre
float shikhara(vec3 p,float H,float W){
 float y=p.y/H,yc=clamp(y,0.,1.);float r=W*(1.-.76*pow(yc,1.75));
 vec2 q=abs(p.xz);if(q.y>q.x)q=q.yx;float u=q.y/r;
 float off=.10*(1.-ss(.30,.335,u))+.055*(1.-ss(.60,.64,u));
 float nt=17.,ty=fract(yc*nt);float tier=.032*W*(ss(0.,.18,ty)*(1.-ss(.72,.98,ty)))*(1.-.4*yc);
 float big=.03*W*ss(.78,.9,fract(yc*nt/4.))*ss(.64,.7,u);
 float d=q.x-r*(1.+off)-tier-big;float dc=q.y-r;d=max(d,dc);
 d=max(d,max(-p.y,p.y-H))*.62;
 vec3 t=p-vec3(0.,H,0.);float a=atan(t.z,t.x);
 d=min(d,cyl(t-vec3(0.,.02*W,0.),.17*W,.07*W));
 d=min(d,(ell(t-vec3(0.,.17*W,0.),vec3(.36,.13,.36)*W*(1.+.05*cos(a*20.))))*.7);
 d=min(d,ell(t-vec3(0.,.33*W,0.),vec3(.16,.1,.16)*W));d=min(d,ccone(t-vec3(0.,.5*W,0.),.12*W,.075*W,.008*W));
 return d;}
// standing figure 1.7 tall facing +z. returns d, m: 0 skin,1 lower cloth,2 upper cloth,3 hair
vec2 person(vec3 p,float ph,float sari){
 float bb=box(p-vec3(0.,.87,0.),vec3(.42,.95,.42));if(bb>.35)return vec2(bb,1.);
 float sw=sin(ph);float ang=atan(p.x,p.z);
 float fold=.010*sin(ang*13.+p.y*5.)+.006*sin(ang*23.-p.y*9.);
 vec3 q=p;q.z-=.05*sw*(1.-sat(p.y/.9))*sign(p.x+.0001)*.8;
 float low=ccone(q-vec3(0.,.52,0.),.46,.205+.02*abs(sw),.15)-.02+fold;
 vec3 tp=p-vec3(0.,1.17,0.);float tors=ell(tp,vec3(.205,.31,.135));tors=smin(tors,cap(p,vec3(-.17,1.36,0.),vec3(.17,1.36,0.),.065),.09);
 float neck=cap(p,vec3(0.,1.4,0.),vec3(0.,1.52,.01),.05);
 vec3 hp=p-vec3(0.,1.615,.012);float head=smin(ell(hp,vec3(.083,.108,.098)),ell(hp-vec3(0.,-.05,.03),vec3(.055,.06,.06)),.04);
 float ar=.35*sw;float al=min(cap2(p,vec3(-.225,1.35,0.),vec3(-.27,1.08,.10*sw),.05,.042),cap2(p,vec3(-.27,1.08,.10*sw),vec3(-.235,.86,.09+.2*sw),.04,.03));
 float a2=min(cap2(p,vec3(.225,1.35,0.),vec3(.27,1.08,-.10*sw),.05,.042),cap2(p,vec3(.27,1.08,-.10*sw),vec3(.235,.86,.09-.2*sw),.04,.03));
 float skin=min(min(neck,head),min(al,a2));
 float sash=max(tors-.018-fold,-(p.x*.8+p.y-1.12-.25));sash=max(tors-.02-fold,(dot(p-vec3(.0,1.2,0.),normalize(vec3(.75,.62,0.)))-.10));
 vec2 r=vec2(low,1.);r=un(r,vec2(tors,sari>.5?2.:0.));r=un(r,vec2(sash,2.));r=un(r,vec2(skin,0.));
 if(sari>.5){float hair=max(ell(hp-vec3(0.,.018,-.012),vec3(.092,.112,.105)),-(hp.y+hp.z*-1.05+.03));hair=min(hair,length(hp-vec3(0.,-.02,-.12))-.055);r=un(r,vec2(hair,3.));}
 return vec2(r.x*.8,r.y);}
