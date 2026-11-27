# Sound design for a sim: rising drone, tick per step, whoosh+boom on each checkpoint, end sting.
# usage: python3 audio.py config.json out.wav
import numpy as np, wave, json, sys
c=json.load(open(sys.argv[1])); SR=48000; DUR=c["duration"]; GE=c["grow_end"]; CHECK=c["checks"]; END=c["end_at"]
N=int(SR*DUR); t=np.arange(N)/SR; rng=np.random.default_rng(c.get("seed",1)); out=np.zeros(N)
tg=np.minimum(t,GE); f0=c.get("base_hz",55)*2**(tg/GE*c.get("octaves",1.0)); ph=np.cumsum(f0)/SR; saw=lambda p:2*(p%1)-1
dr=saw(ph)+saw(ph*1.005)+.5*saw(ph*2.002)
from numpy.lib.stride_tricks import sliding_window_view
k=np.exp(-2*np.pi*500/SR); y=np.zeros(N); acc=0.0
for i in range(N): acc=acc*k+(1-k)*dr[i]; y[i]=acc
out+=y*np.interp(t,[0,1,GE,GE+.4,GE+2.8,DUR],[.0,.16,.30,.05,.12,0])
for f in c.get("pad",(220,277.2,329.6,440)):
    a,b=c.get("pad_window",[GE*.5,GE]); out+=.025*np.sin(2*np.pi*f*t)*np.interp(t,[0,a,a+3,b,b+2,DUR],[0,0,1,1,.6,0])
for n in range(int(GE)+1):
    s=int(n*SR); L=int(.06*SR); tt=np.arange(L)/SR; out[s:s+L]+=.22*np.sin(2*np.pi*(900+n*45)*tt)*np.exp(-tt/.012)
for ch in CHECK:
    L=int(.9*SR); s=int((ch-.55)*SR); tt=np.arange(L)/SR; sh=np.convolve(rng.standard_normal(L),np.ones(40)/40,'same'); out[s:s+L]+=.35*sh*np.sin(np.pi*tt/.9)**2
    L=int(1.2*SR); s=int(ch*SR); tt=np.arange(L)/SR; fb=45+60*np.exp(-tt/.08); out[s:s+L]+=.6*np.sin(2*np.pi*np.cumsum(fb)/SR)*np.exp(-tt/.35)
    out[s:s+int(.03*SR)]+=.2*rng.standard_normal(int(.03*SR))
for f,d in ((392,0),(523.3,.08),(659.3,.16),(784,.24)):
    s=int((END+d)*SR); L=min(int(3*SR),N-s); tt=np.arange(L)/SR; out[s:s+L]+=.12*(np.sin(2*np.pi*f*tt)+.3*np.sin(4*np.pi*f*tt))*np.exp(-tt/1.1)
out=np.tanh(out*1.4); out*=.89/np.max(np.abs(out))
w=wave.open(sys.argv[2],'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out*32767).astype('<i2').tobytes()); w.close()
