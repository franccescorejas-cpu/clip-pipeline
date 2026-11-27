# Original score + sound design for EP003 (100 BPM, A minor). Output: mono 48k wav.
import numpy as np, wave, sys
SR=48000; DUR=52.0; N=int(SR*DUR); T=np.arange(N)/SR; rng=np.random.default_rng(3)
out=np.zeros(N); BEAT=0.6
def env(n,a,d): t=np.arange(n)/SR; return np.clip(t/a,0,1)*np.exp(-t/d)
def put(sig,at,g=1.):
    s=int(at*SR); e=min(N,s+len(sig)); 
    if s<N and e>s: out[s:e]+=sig[:e-s]*g
def tone(f,dur,a=.005,d=.3,kind="sine",det=0):
    t=np.arange(int(dur*SR))/SR; ph=2*np.pi*f*t
    w=np.sin(ph) if kind=="sine" else (2*((f*t)%1)-1) if kind=="saw" else np.sign(np.sin(ph))*.6
    if det: w=w*.5+.5*(2*((f*(1+det)*t)%1)-1)
    return w*env(len(t),a,d)
def lp(x,fc):
    k=np.exp(-2*np.pi*fc/SR); y=np.empty_like(x); acc=0.
    for i in range(len(x)): acc=acc*k+(1-k)*x[i]; y[i]=acc
    return y
def noise(dur): return rng.standard_normal(int(dur*SR))
def whoosh(dur,f0=300,f1=3000,g=.5):
    n=noise(dur); t=np.arange(len(n))/SR; fc=np.geomspace(f0,f1,len(n)); y=np.zeros_like(n); acc=0.
    for i in range(len(n)): k=np.exp(-2*np.pi*fc[i]/SR); acc=acc*k+(1-k)*n[i]; y[i]=acc
    return y*np.sin(np.pi*t/dur)**2*g*3
def boom(f0=55,dur=1.6,g=1.):
    t=np.arange(int(dur*SR))/SR; f=f0+90*np.exp(-t/.07); return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/.5)*g
A=[220.0,261.63,329.63]; F=[174.61,220.0,261.63]; C=[261.63,329.63,392.0]; G=[196.0,246.94,293.66]
PROG=[A,F,C,G]
# ---- ambience ----
wind=lp(noise(DUR),400)*.9; wenv=np.interp(T,[0,3.6,4,8,8.2,37.2,37.6,42,44,52],[1,1,.5,.5,0,0,1,1,0,0]); out+=wind*wenv*.5
rum=lp(noise(DUR),90)*3; renv=np.interp(T,[0,15,17,22,26,29,33,37,52],[0,0,.6,.8,.5,.3,.5,0,0]); out+=rum*renv*.5
hum=np.sin(2*np.pi*55*T)*np.sin(2*np.pi*.5*T)**2; out+=hum*np.interp(T,[0,22,23,26,27,52],[0,0,.25,.25,0,0])
# ---- music ----
def pad_section(t0,t1,g,oct=1.,step=4*BEAT*2):
    t=t0; i=0
    while t<t1:
        ch=PROG[i%4]; d=min(step,t1-t)
        for f in ch: put(lp(tone(f*oct/2,d+.4,a=.4,d=9,kind="saw",det=.004),1200),t,g*.08)
        t+=step; i+=1
pad_section(0,3.6,.6); pad_section(5.4,52,1.)
# bass + kick + arp build 12-33
def beat_section(t0,t1,gk,gb,ga):
    b=0; t=t0
    while t<t1-.01:
        i=int((t-t0)/(BEAT*8))%4; root=PROG[i][0]/4
        if gk: put(boom(48,.35,1.),t,gk)
        if gb: put(lp(tone(root,BEAT*.9,a=.01,d=.25,kind="saw"),500),t,gb)
        if ga:
            for k,f in enumerate([PROG[i][0],PROG[i][1],PROG[i][2],PROG[i][1]*2]): put(tone(f*2,.18,a=.003,d=.09,kind="sq"),t+k*BEAT/4,ga)
        t+=BEAT; b+=1
beat_section(5.4,12,0,.18,0)
beat_section(12,22,.35,.25,.04); beat_section(22,26.4,.4,.28,.06); beat_section(26.4,33.4,.5,.32,.08)
beat_section(33.4,37.2,0,.22,0)
# comic loop 42-44, calm resolve 44-52
for at in (42.0,42.7,43.4):
    t=np.arange(int(.35*SR))/SR; f=180+400*(t/.35); put(np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/.25),at,.35)
for k,f in enumerate([440,523.25,659.25,880]): put(tone(f,3.5,a=.02,d=1.4),44.4+k*.45,.08)
# ---- cue SFX ----
put(boom(40,3.6,.6)*np.linspace(0,1,int(3.6*SR))**2,0)          # sub swell under the hook
t=np.arange(int(.5*SR))/SR; put(np.sin(2*np.pi*np.cumsum(400*np.exp(-t*6))/SR)*np.exp(-t/.25),4.95,.35)   # tape-stop on "never"
put(whoosh(.9,200,4000),7.6,.6); put(boom(50,1.2,.5),8.0)       # cut into the cutaway
for k in range(6): put(tone(1200+k*150,.06,d=.03),9.0+k*.08,.12)  # tunnel line draw
put(lp(tone(110,.7,a=.005,d=.6,kind="sq"),900),9.9,.25)          # error buzz (wrong tunnel)
put(whoosh(1.6,150,2500,.6),11.6); put(boom(45,1.,.5),12.0)       # jump
put(whoosh(3.,100,6000,.5),26.6); put(boom(36,2.5,1.1),29.0)       # core pass
t=np.arange(int(1.4*SR))/SR; put(np.flip(lp(noise(1.4),3000)*np.exp(-t/.4)),33.4-1.4+.05,.4)   # reverse swell into the flip
put(whoosh(1.2,300,2000,.5),36.4)
put(boom(60,.4,.7),39.55); put(boom(60,.4,.5),39.85)              # heartbeat
put(whoosh(.6,400,3000,.4),41.9)
# silence for the heartbeat hang: duck everything except heartbeat
out*=np.interp(T,[0,39.4,39.55,40.3,40.6,52],[1,1,.25,.25,1,1])
out=np.tanh(out*1.2); out*=.89/np.max(np.abs(out))
w=wave.open(sys.argv[1],'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out*32767).astype('<i2').tobytes()); w.close()
