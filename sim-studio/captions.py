# Word timings for captions from a voice-only track (local Parakeet). usage: python3 captions.py vo.wav out.json
import sys, json, subprocess, numpy as np, wave
sys.path.insert(0, "/home/user/clipper"); import clipper
subprocess.run(["ffmpeg","-v","error","-y","-i",sys.argv[1],"-ac","1","-ar","16000","/tmp/_cap16k.wav"],check=True)
with wave.open("/tmp/_cap16k.wav") as w: a=np.frombuffer(w.readframes(w.getnframes()),dtype="<i2").astype(np.float32)/32768
words=clipper.transcribe(a)
json.dump([{"w":x["w"],"s":round(x["s"],3),"e":round(x["e"],3)} for x in words],open(sys.argv[2],"w"))
print(len(words),"words;", " ".join(x["w"] for x in words[:20]))
