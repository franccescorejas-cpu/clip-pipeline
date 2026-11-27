# Original sound design for SIM #001: rising drone, a tick per doubling, whoosh+boom on each landmark, end sting.
import numpy as np, wave, json, sys
SR=48000; DUR=36.0; N=int(SR*DUR); t=np.arange(N)/SR
rng=np.random.default_rng(1)
CHECK=[2.23,5.77,7.6,8.93,12.35,17.84,22.84,27.75,29.6]
GROW_END=31.2
def env(x,a,d): return np.clip(x/a,0,1)*np.exp(-np.maximum(x,0)/d)
out=np.zeros(N)
# drone: two detuned saws through a soft lowpass, pitch climbs one octave over the growth
tg=np.minimum(t,GROW_END); f0=55*2**(tg/GROW_END*1.0)
ph=np.cumsum(f0)/SR
saw=lambda p:2*(p%1)-1
dr=saw(ph)+saw(ph*1.005)+.5*saw(ph*2.002)
k=np.exp(-2*np.pi*500/SR); y=np.zeros(N); acc=0.0
for i in range(N): acc=acc*k+(1-k)*dr[i]; y[i]=acc
drone_gain=np.interp(t,[0,1,GROW_END,31.6,34,DUR],[.0,.16,.30,.05,.12,0])
out+=y*drone_gain
# pad chord in space section
for f in (220,277.2,329.6,440):
    out+=.025*np.sin(2*np.pi*f*t)*np.interp(t,[0,16,19,31,33,DUR],[0,0,1,1,.6,0])
# ticks every second (each doubling), pitch rising
for n in range(int(GROW_END)+1):
    s=int(n*SR); L=int(.06*SR); tt=np.arange(L)/SR
    out[s:s+L]+=.22*np.sin(2*np.pi*(900+n*45)*tt)*np.exp(-tt/.012)
# whoosh + boom per landmark
for c in CHECK:
    L=int(.9*SR); s=int((c-.55)*SR); tt=np.arange(L)/SR
    noise=rng.standard_normal(L); sh=np.convolve(noise,np.ones(40)/40,'same')
    out[s:s+L]+=.35*sh*np.sin(np.pi*tt/.9)**2
    L=int(1.2*SR); s=int(c*SR); tt=np.arange(L)/SR
    fb=45+60*np.exp(-tt/.08); out[s:s+L]+=.6*np.sin(2*np.pi*np.cumsum(fb)/SR)*np.exp(-tt/.35)
    out[s:s+int(.03*SR)]+=.2*rng.standard_normal(int(.03*SR))
# end sting
for f,d in ((392,0),(523.3,.08),(659.3,.16),(784,.24)):
    s=int((31.7+d)*SR); L=int(3*SR); tt=np.arange(L)/SR
    out[s:s+L]+=.12*(np.sin(2*np.pi*f*tt)+.3*np.sin(4*np.pi*f*tt))*np.exp(-tt/1.1)
out=np.tanh(out*1.4); out*=.89/np.max(np.abs(out))
w=wave.open(sys.argv[1],'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out*32767).astype('<i2').tobytes()); w.close()
