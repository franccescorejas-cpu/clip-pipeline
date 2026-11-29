import sys, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
k=Kokoro("models/kokoro-v1.0.onnx","models/voices-v1.0.bin"); SR=48000
VOICES={"energetic":[("am_puck",.5),("am_michael",.5)],"deep":[("am_fenrir",.55),("bm_george",.45)]}
V=sum(k.get_voice_style(n)*w for n,w in VOICES[sys.argv[1]])
# whole sentences, natural punctuation only, one speed per line
LINES=[(0.1,"Okay, you double in size every single second. How long until you're bigger than Earth?",1.15),
 (5.6,"Lady Liberty? She's at your knee.",1.12),
 (8.6,"The tallest building on the planet is ankle high!",1.12),
 (12.2,"Wait, you're taller than Mount Everest?",1.12),
 (15.0,"Planes are flying past your legs.",1.12),
 (17.8,"And now your head is literally in space.",1.1),
 (20.4,"Earth is starting to look small.",1.0),
 (22.75,"There it is! You're bigger than the entire Earth!",1.08),
 (27.6,"You could pick up the Moon!",1.1),
 (29.5,"Thirty seconds, and you're bigger than the Sun.",1.08),
 (31.7,"Keep going, and at fifty two seconds you'd be a light year tall. Follow for sim two!",1.18)]
N=int(36*SR); vo=np.zeros(N); cur=0
for t,txt,sp in LINES:
    a,sr=k.create(txt,voice=V,speed=sp,lang="en-us")
    a=np.interp(np.arange(int(len(a)*SR/sr))*(sr/SR),np.arange(len(a)),a)
    nz=np.where(np.abs(a)>0.01)[0]; a=a[max(nz[0]-240,0):nz[-1]+960]
    s=max(int(t*SR),cur); e=min(s+len(a),N); vo[s:e]+=a[:e-s]; cur=e+int(.1*SR)
    print(f"{t:5.2f}: {s/SR:5.2f}-{e/SR:5.2f} {txt}")
m,_=sf.read(sys.argv[2]); m=m if m.ndim==1 else m.mean(1)
env=np.convolve(np.abs(vo),np.ones(4800)/4800,'same'); env=np.clip(env/(env.max()*.25),0,1); env=np.convolve(env,np.ones(9600)/9600,'same')
mix=m[:N]*(1-.65*env)+vo*1.7; mix*=.95/np.abs(mix).max(); sf.write(sys.argv[3],mix,SR)
