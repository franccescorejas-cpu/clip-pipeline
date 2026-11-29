import torch, torchaudio as ta, json, sys
from chatterbox.tts import ChatterboxTTS
m=ChatterboxTTS.from_pretrained(device="cpu")
L=json.load(open("/home/user/ep007/vo/lines.json"))
for sd in (7,11):
    for i,(txt,ex) in enumerate(L):
        torch.manual_seed(sd); w=m.generate(txt,exaggeration=ex,cfg_weight=0.45)
        ta.save(f"/home/user/ep007/vo/l{i:02d}_s{sd}.wav",w,m.sr); print("ok",i,sd,flush=True)
