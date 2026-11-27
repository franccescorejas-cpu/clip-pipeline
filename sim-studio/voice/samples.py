import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
k=Kokoro("models/kokoro-v1.0.onnx","models/voices-v1.0.bin")
print(sorted(k.get_voices()))
line="You double in size every second. How long until you're bigger than Earth? ... Twenty-three seconds. You're bigger than Earth."
blend=lambda a,b,w: k.get_voice_style(a)*w+k.get_voice_style(b)*(1-w)
V={"A_michael":"am_michael","B_fenrir":"am_fenrir","C_george_british":"bm_george","D_heart":"af_heart",
   "E_custom_deep_narrator":blend("am_fenrir","bm_george",.55),"F_custom_bright_narrator":blend("am_puck","am_michael",.5)}
for name,v in V.items():
    a,sr=k.create(line,voice=v,speed=1.08,lang="en-us")
    sf.write(f"sample_{name}.wav",a,sr); print(name,len(a)/sr)
