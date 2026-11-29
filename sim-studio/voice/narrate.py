# Voiceover for a sim from a JSON script; lowers the music under speech.
# usage: python3 voice/narrate.py sims/simXXX.voice.json out/music.wav out/mix.wav
import sys, json, os, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
here=os.path.dirname(os.path.abspath(__file__))
k=Kokoro(f"{here}/models/kokoro-v1.0.onnx",f"{here}/models/voices-v1.0.bin"); SR=48000
VOICES={"energetic":[("am_puck",.5),("am_michael",.5)],"deep":[("am_fenrir",.55),("bm_george",.45)]}
cfg=json.load(open(sys.argv[1]))
PROVIDER=cfg.get("provider","kokoro")   # "kokoro" (free, local) or "elevenlabs" (needs voice_id + key)
if PROVIDER=="elevenlabs":
    sys.path.insert(0,here); import elevenlabs as XI
else:
    V=sum(k.get_voice_style(n)*w for n,w in VOICES[cfg.get("voice","energetic")])
m,_=sf.read(sys.argv[2]); m=m if m.ndim==1 else m.mean(1); N=len(m); vo=np.zeros(N); cur=0
for t,txt,sp in cfg["lines"]:
    if PROVIDER=="elevenlabs": a,sr=XI.synth(txt,cfg["voice_id"],model=cfg.get("model","eleven_v3"),speed=min(max(sp,.7),1.2))
    else: a,sr=k.create(txt,voice=V,speed=sp,lang="en-us")
    a=np.interp(np.arange(int(len(a)*SR/sr))*(sr/SR),np.arange(len(a)),a)
    nz=np.where(np.abs(a)>0.01)[0]; a=a[max(nz[0]-240,0):nz[-1]+960]
    s=max(int(t*SR),cur); e=min(s+len(a),N); vo[s:e]+=a[:e-s]; cur=e+int(.1*SR)
    print(f"{t:5.2f}: {s/SR:5.2f}-{e/SR:5.2f}{'  CUT!' if e-s<len(a) else ''}  {txt}")
env=np.convolve(np.abs(vo),np.ones(4800)/4800,'same'); env=np.clip(env/(env.max()*.25),0,1); env=np.convolve(env,np.ones(9600)/9600,'same')
mix=m*(1-.65*env)+vo*1.7; mix*=.95/np.abs(mix).max(); sf.write(sys.argv[3],mix,SR)
sf.write(sys.argv[3].replace('.wav','_vo.wav'),vo/max(np.abs(vo).max(),1e-6)*.9,SR)
