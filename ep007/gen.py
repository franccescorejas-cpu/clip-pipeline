import os, sys, json, torch, torchaudio as ta
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from studio_config import ep, DEVICE
from chatterbox.tts import ChatterboxTTS
D = ep("ep007"); os.makedirs(f"{D}/vo", exist_ok=True)
m=ChatterboxTTS.from_pretrained(device=DEVICE)
L=json.load(open(f"{HERE}/lines.json", encoding="utf-8"))
for sd in (7,11):
    for i,(txt,ex) in enumerate(L):
        torch.manual_seed(sd); w=m.generate(txt,exaggeration=ex,cfg_weight=0.45)
        ta.save(f"{D}/vo/l{i:02d}_s{sd}.wav",w,m.sr); print("ok",i,sd,flush=True)
