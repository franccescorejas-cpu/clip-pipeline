import os, sys, json, time, torch, torchaudio as ta
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from studio_config import ep, DEVICE
from chatterbox.tts import ChatterboxTTS
D = ep("ep004"); os.makedirs(f"{D}/vo", exist_ok=True)
torch.manual_seed(7)
m=ChatterboxTTS.from_pretrained(device=DEVICE)
L=json.load(open(f"{HERE}/lines.json", encoding="utf-8"))
for i,(txt,ex) in enumerate(L):
    t=time.time(); w=m.generate(txt,exaggeration=ex,cfg_weight=0.45)
    ta.save(f"{D}/vo/l{i:02d}.wav",w,m.sr); print(i,round(time.time()-t,1),"s",txt,flush=True)
