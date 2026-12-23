"""Score a reel from data/music.json: each line of the script has a mood, consecutive equal moods form one section. usage: score.py slug
Moods: calm (one voice, sparse) | wonder (opens out, arpeggio) | tension (held breath) | triumph (the peak) | danger (drums approach) | clash (impact, fire) | loss (wind, empty) | hope (warm, resolved)
Real instruments: VSCO 2 Community Edition (CC0). Effects are synthesised."""
import sys, warnings; warnings.filterwarnings('ignore')
from common import *
import numpy as np
from scipy.signal import butter,sosfilt,fftconvolve
from scipy.io import wavfile
from scipy.ndimage import uniform_filter1d
slug=sys.argv[1];P=proj(slug);M=load(P/'data'/'music.json');TOT=M['total'];END=M['end'];SR=48000;N=int(round(TOT*SR));rg=np.random.default_rng(11);BK=load(STUDIO/'smp'/'bank.json')
for q in BK:q['f']=str(STUDIO/q['f'])
sos=lambda a,t:butter(2,a,t,fs=SR,output='sos')
lp=lambda x,f:sosfilt(sos(f,'low'),x,axis=0);hp=lambda x,f:sosfilt(sos(f,'high'),x,axis=0);bp=lambda x,a,b:sosfilt(sos([a,b],'band'),x,axis=0)
_c={}
def raw(q):
    if q['f'] not in _c:
        sr,x=wavfile.read(q['f']);x=x.astype(float)/(2**31 if x.dtype==np.int32 else 32768);x=x if x.ndim>1 else np.stack([x,x],1);x=x[max(0,int((q['on']-.004)*sr)):,:2];_c[q['f']]=(sr,x/np.abs(x).max())
    return _c[q['f']]
def play(key,midi,dur,vel=.7,att=.0,rel=.35,want=None,off=0.):
    c=[q for q in BK if key in q['f'] and (want is None or want in q['f']) and q['midi']];q=min(c,key=lambda q:abs(q['midi']-midi)+(.0 if q['dur']>dur else .8));sr,x=raw(q);st=2**((midi-q['midi'])/12)*sr/SR;n=int(min(dur+rel,(len(x)/sr-off)/(st*SR/sr))*SR);i=off*sr+np.arange(n)*st;i=i[i<len(x)-1];k=i.astype(int);f=(i-k)[:,None];y=x[k]*(1-f)+x[k+1]*f
    e=np.ones(len(y));a=int(att*SR);r=min(int(rel*SR),len(y))
    if a:e[:min(a,len(y))]=np.sin(np.linspace(0,np.pi/2,min(a,len(y))))**1.5
    e[-r:]*=np.cos(np.linspace(0,np.pi/2,r))**1.3
    return y*e[:,None]*vel
def one(name,vel=.7,st=0,dur=None,rel=.5,rev=False):
    q=[q for q in BK if name in q['f']][0];sr,x=raw(q);r=2**(st/12)*sr/SR;i=np.arange(int(len(x)/r)-1)*r;k=i.astype(int);f=(i-k)[:,None];y=x[k]*(1-f)+x[np.minimum(k+1,len(x)-1)]*f
    if dur:y=y[:int((dur+rel)*SR)];m=min(int(rel*SR),len(y));y[-m:]*=np.linspace(1,0,m)[:,None]
    return (y[::-1] if rev else y)*vel
class B:
    def __init__(s):s.x=np.zeros((N+SR*6,2))
    def add(s,y,t,g=1,pan=0):
        i=int(round(t*SR));y=np.asarray(y);y=np.stack([y,y],1) if y.ndim==1 else y
        if i<0:y=y[-i:];i=0
        y=y[:max(0,len(s.x)-i)];s.x[i:i+len(y)]+=y*g*np.array([1-max(0,pan),1+min(0,pan)])
mu,dr,fx=B(),B(),B();T=np.arange(N)/SR
CE,VN,VS,CB,PN,TR='Cello_Section__susvib','Violin_Section','Solo_Violin','Contrabass','Upright','Cello_Section__trem'
def chord(t,d,ce,vn,cb=None,g=1.,att=.35,rel=.8,vel='_v1'):
    for m in ce:mu.add(play(CE,m,d,.5,att,rel,vel),t,.34*g,.25)
    for k,m in enumerate(vn):mu.add(play(VN,m,d,.5,att*1.2,rel),t,.27*g,-.35+.2*k)
    if cb:mu.add(play(CB,cb,d,.6,att*.6,rel),t,.36*g)
def pno(t,m,v=.6,d=3.,pp=True,pan=0):mu.add(play(PN,m,d,v,0,1.0,'_pp_' if pp else '_mf_'),t,.62,pan)
def noise(n):return rg.standard_normal((n,2))
def roar(t0,t1,g,a=.08,r=.3):
    n=int((t1-t0)*SR);x=noise(n);u=np.arange(n)/SR;br=np.cumsum(rg.standard_normal(n));br=hp(br,30);br/=np.abs(br).max()+1e-9;fl=.6+.4*np.clip(lp(noise(n),6)*20,-1,1);y=bp(x,110,1000)*.12*fl+br[:,None]*.42
    im=np.zeros((n,2));m=int((t1-t0)*110);im[rg.integers(0,n,m),rg.integers(0,2,m)]=rg.pareto(2.3,m).clip(0,9)*rg.choice([-1,1],m);y+=bp(im,900,9500)*.42+bp(im,280,1300)*.3
    e=np.clip(u/a,0,1)*np.clip((t1-t0-u)/r,0,1);fx.add(y*e[:,None],t0,g)
def whoosh(t,d,g,lo=250,hi=4200,pk=.6):
    n=int(d*SR);u=np.linspace(0,1,n);x=noise(n);o=0
    for k in range(6):c=lo*(hi/lo)**(k/5);o=o+bp(x,c*.7,min(c*1.4,20000))*np.exp(-((u-(pk-.28+.09*k))/.17)**2)[:,None]
    fx.add(o*.34,t-d*pk,g)
def sub(t,g,f0=92,f1=33,d=1.9):n=int(d*SR);u=np.arange(n)/SR;dr.add(np.sin(2*np.pi*np.cumsum(f1+(f0-f1)*np.exp(-u*11))/SR)*np.exp(-u*2.3),t,g)
def hit(t,g=1.,gong=True):
    dr.add(one('bdrum_fff_1',.9),t,.62*g);dr.add(one('Timpani2_Hit_v4',.8,st=38-34.19),t,.50*g);sub(t,.62*g)
    if gong:dr.add(one('gong_hit_mf',.5,dur=5,rel=3),t,.30*g)
def tick(t,g=.3,f=1750):n=int(.09*SR);u=np.arange(n)/SR;dr.add((np.sin(2*np.pi*f*u)*np.exp(-u*150)+.6*np.sin(2*np.pi*f*.5*u)*np.exp(-u*75)+.25*rg.standard_normal(n)*np.exp(-u*520))*.8,t,g)
bell=lambda t,m,g=.3,d=4.:mu.add(one('fx_med_main',.7,st=m-75.64,dur=d,rel=2.),t,g)

def heart(t0,t1,g=.4,p=.72):
    t=t0
    while t<t1-.3:dr.add(one('bdrum2_pp_1',.8,dur=.8),t,g);dr.add(one('bdrum2_pp_1',.8,dur=.6),t+.24,g*.6);t+=p
def prog(t0,t1,ch,g0,g1,att=.35):
    n=max(1,min(len(ch),int(round((t1-t0)/1.1))));d=(t1-t0)/n
    for i,(ce,vn,cb) in enumerate(ch[:n]):chord(t0+i*d,d+.35,ce,vn,cb,g0+(g1-g0)*i/max(1,n-1),att,.7)
def arp(t0,t1,notes,step,g,soft=True):
    for i in range(int((t1-t0-.15)/step)):
        m=notes[i%len(notes)]
        if soft:pno(t0+.08+i*step,m,g,1.8,True,.35*np.sin(i))
        else:mu.add(play(PN,m,.5,.5,0,.25,'_mf_'),t0+.05+i*step,g*.7,.35*(-1)**i)
def calm(a,b):pno(a,50,.5,4.);pno(a,62,.40,3.);chord(a,b-a+.2,[50,57],[],38,.42,.05 if a<.1 else .5,.8);mu.add(play(VS,74,max(1.2,b-a-.4),.45,.5,.8),a+.25,.12,.2)
def wonder(a,b):
    if a>.1:hit(a,.12,False);bell(a,81,.16)
    prog(a,b,[([46,53],[62,65],34),([41,53],[65,69],41),([48,55],[64,67],36),([50,57],[65,69],38),([46,58],[65,70],34),([48,55],[67,72],36)],.55,.78);arp(a,b,[62,65,69,74,72,69,65,69],.36,.25)
def tension(a,b):
    chord(a,b-a+.2,[45,52],[],33,.42,.4,.5);t=a+.1
    while t<b-.3:tick(t,.10,900);t+=.52
    for i,m in enumerate([69,72,76]):pno((a+b)/2+.30*i,m,.40,2.2)
def triumph(a,b):bell(a,86,.20);hit(a,.12,False);prog(a,b,[([46,53,58],[62,65,70],34),([48,55,60],[64,67,72],36),([50,57,62],[66,69,74],38),([43,55,59],[67,71,74],43),([50,57],[66,69,78],38)],.72,.84,.30);arp(a,b,[62,65,70,74,77,74,70,65],.24,.22,False);mu.add(play(VS,81,max(1.,b-a-.8),.5,.4,.8),a+.4,.15,.2)
def danger(a,b):heart(a+.02,b,.46,.70);mu.add(play(CB,38,b-a,.6,.4,.3),a,.46);mu.add(play(TR,39,b-a+.2,.6,.7,.3),a,.32)
def clash(a,b):
    hit(a,.80)
    for i,(ce,cb) in enumerate([((38,50),38),((39,51),39),((36,48),36)]):
        d=(b-a)/3;[mu.add(play(TR,m,d+.2,.7,.12,.3),a+i*d,.32+.07*i,.2) for m in ce];mu.add(play(CB,cb,d+.1,.7,.05,.3),a+i*d,.42)
    for i,m in enumerate([74,75,77]):mu.add(play(VN,m,(b-a)/3+.2,.5,.2,.3),a+i*(b-a)/3,.13+.05*i,-.3)
    if b-a>1.6:dr.add(one('gong_hit_ff',.6,rev=True)[-int(1.1*SR):]*np.linspace(0,1,int(1.1*SR))[:,None]**2,b-1.0,.34)
def loss(a,b):mu.add(play(VS,74,max(1.5,min(b-a,2.6)),.42,.8,1.2),a+.25,.13,.2);pno(a+.15,50,.42,4.);pno(a+min(1.6,(b-a)*.45),62,.44,4.);chord(a,b-a+.3,[50],[],38,.32,.8,1.)
def hope(a,b):bell(a,81,.14);prog(a,b,[([46,53,58],[62,70],34),([48,55],[64,72],36),([53,57],[65,72,77],41)],.66,.84,.5);arp(a,b,[62,69,65,64,65,69,72,74],.40,.36)
MOOD=dict(calm=calm,wonder=wonder,tension=tension,triumph=triumph,danger=danger,clash=clash,loss=loss,hope=hope)
for q in M['sections']:MOOD[q['mood']](q['t0'],q['t1'])
sh=M['shots']
for i,q in enumerate(sh): # sound that belongs to the picture
    a=q['t'];b=sh[i+1]['t'] if i+1<len(sh) else TOT
    if q['sfx']=='fire':roar(a,b+.2,.80,.2,.5);sub(a,.24,70,34,1.2)
    if q['sfx']=='wind':
        n=int((b-a+.4)*SR);fx.add(bp(noise(n),180,900)*np.clip(lp(rg.standard_normal(n),.7)*30+.5,.1,1)[:,None]*np.hanning(n)[:,None]**.35,a-.1,.085)
    if q['sfx']=='impact':hit(a,.5)
    if q['sfx']=='whoosh':whoosh(a,1.2,.45)
last=M['sections'][-1]['mood']
pno(END+.04,69,.42,4.);pno(END+.42,74 if last!='loss' else 65,.34,4.);bell(END+.04,81,.10) # answers the last word, never covers it
# room, voice, master
def ir(d,c):n=int(d*SR);u=np.arange(n)/SR;x=lp(noise(n)*np.exp(-u*6.9/d)[:,None],c);x[:int(.014*SR)]=0;return x/np.sqrt((x**2).sum(0))
I,J=ir(3.0,5200),ir(.6,4600);rv=lambda x,h:np.stack([fftconvolve(x[:,i],h[:,i])[:len(x)] for i in(0,1)],1);Z=N+SR*6
sr,v=wavfile.read(P/'data'/'voice.wav');v=v.astype(float)/32768;v=np.pad(v[:Z],(0,max(0,Z-len(v))))
v=sosfilt(butter(2,80,'high',fs=SR,output='sos'),v);v=v+.16*bp(v,140,300)+.10*bp(v,2800,5200) # light touch: heavy processing made an earlier voice sound harsh
en=np.sqrt(np.maximum(lp(v**2,14),0));th=.10;v*=lp(np.where(en>th,(np.maximum(en,1e-6)/th)**-.25,1),12);v*=.155/np.sqrt((v[np.abs(v)>.02]**2).mean());V=np.stack([v,v],1)
X=(mu.x*.95+rv(mu.x,I)*.62)*.50+(fx.x+rv(fx.x,I)*.20)*.62+(dr.x*.85+rv(dr.x,I)*.28)*.70
# the music steps back exactly as far as it must to stay about 9 dB under the voice, wherever the voice is
box=lambda y,s:np.sqrt(np.maximum(uniform_filter1d(y**2,int(s*SR)),0));q=48;ve=box(v,.30)[::q];xe=box(X.mean(1),.20)[::q];on=ve>.02
hold=np.array([ve[max(0,i-200):i+260].max() for i in range(0,len(ve),20)]).repeat(20)[:len(ve)];g=np.where(hold>.02,np.clip(hold*.23/(xe+1e-6),.12,1.),1.);k=np.hanning(301);k/=k.sum();g=np.convolve(np.pad(g,150,'edge'),k,'valid');g=np.interp(np.arange(Z),np.arange(len(g))*q,g);X=X*g[:,None]
wet=np.full(Z,.07);tt=np.arange(Z)/SR
for s in M['sections']:
    if s['mood']=='loss':wet[(tt>s['t0'])&(tt<s['t1'])]=.15
mix=X+V+rv(V,J)*.07+rv(V,I)*lp(wet,3)[:,None]
tail=mix[N:N+SR*2].copy();mix=mix[:N];mix[:len(tail)]+=tail*np.linspace(1,0,len(tail))[:,None]**2*.6 # the ring-out wraps round, so the loop has no hole
mix*=.132/np.sqrt((mix**2).mean());mix=np.tanh(mix*1.08);mix*=min(1,.90/np.abs(mix).max());wavfile.write(P/'data'/'mix.wav',SR,(mix*32767).astype('<i2'))
dB=lambda x:20*np.log10(np.sqrt((x**2).mean())+1e-9);r=[(i,dB(V[i*SR:(i+1)*SR])-dB(X[i*SR:(i+1)*SR])) for i in range(int(TOT)) if dB(V[i*SR:(i+1)*SR])>-26];print('voice above music: typical',round(float(np.median([d for _,d in r])),1),'dB; closest',round(min(d for _,d in r),1),'dB at',min(r,key=lambda q:q[1])[0],'s')
