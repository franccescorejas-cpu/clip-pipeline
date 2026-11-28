import torch, torchaudio as ta, time, json, sys
from chatterbox.tts import ChatterboxTTS
torch.manual_seed(7)
m=ChatterboxTTS.from_pretrained(device="cpu")
L=json.load(open("/home/user/ep004/vo/lines.json"))
for i,(txt,ex) in enumerate(L):
    t=time.time(); w=m.generate(txt,exaggeration=ex,cfg_weight=0.45)
    ta.save(f"/home/user/ep004/vo/l{i:02d}.wav",w,m.sr); print(i,round(time.time()-t,1),"s",txt,flush=True)
