# Build a ~3 minute fake "stream" with calm chatter and a few loud hype moments, to test the clipper.
import numpy as np, soundfile as sf, sys
sys.path.insert(0,"/home/user/sim-studio/voice")
from kokoro_onnx import Kokoro
k=Kokoro("/home/user/sim-studio/voice/models/kokoro-v1.0.onnx","/home/user/sim-studio/voice/models/voices-v1.0.bin")
V=k.get_voice_style("am_puck")*.5+k.get_voice_style("am_michael")*.5; SR=24000
calm=["Alright chat, so we're going to try this level one more time.","I think the trick is to go left first and grab the key.","Thanks for the follow, I appreciate you being here.",
 "Okay, so this part is pretty easy, just keep moving.","Somebody in chat said to use the shield, which honestly makes sense.","Let me check the map real quick.",
 "We've been stuck here for like twenty minutes, it's fine.","Okay, the boss is coming up, everybody stay calm."]
hype=[("No way! No way! Did you see that? Let's go!",3.0),("Wait, wait, what just happened? Bro, that was insane!",3.0),("Oh my god, chat, we actually did it! Let's go!",3.2)]
seq=[]; 
for i in range(3):
    seq+= [(c,1.0) for c in calm[i*2:(i*2)+3]]+[ (" ".join(calm[(i+3)%8:(i+3)%8+1]),1.0), hype[i] ]
out=[]; 
for txt,g in seq:
    a,_=k.create(txt,voice=V,speed=1.25 if g>1 else 1.0,lang="en-us"); out.append(a*min(g,1)*(1.0 if g>1 else .35)); out.append(np.zeros(int(SR*(2.5 if g>1 else 1.2))))
a=np.concatenate(out); n=np.random.default_rng(0).standard_normal(len(a))*.004; sf.write("fake_stream.wav",a+n,SR); print(len(a)/SR)
