import json, subprocess, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
T=json.load(open("marks.json")); starts=[t for t,_ in T["marks"]]+[T["end"]]
lines=[
"Forest fire spreading. An agent based model.",
"This is Fire Lab, our simulation workbench.",
"First, the baseline. The fire spreads from tree to tree.",
"With fewer trees, the fire dies quickly.",
"With ninety percent trees, almost everything burns.",
"On a humid day, the fire soon stops.",
"A dry storm. Wind and embers push the fire east.",
"Now we turn the wind toward the north.",
"Embers jump ahead of the fire, even where we draw a firebreak.",
"A mixed forest. Pine burns more easily than oak.",
"We can inspect any tree.",
"With the ignite tool, we can start new fires by hand.",
"Now twelve firefighter agents respond to the fire.",
"Each firefighter has its own status.",
"Blue trees were saved.",
"We can also add firefighters ourselves.",
"A second strategy attacks the front of the fire.",
"We can step through the model, change speed, and make a new forest.",
"Experiments repeat many runs.",
"The curve rises sharply.",
"Then we compare it with a more humid forest.",
"Results export to a file.",
"Finally, the model description.",
"Thank you."]
assert len(lines)==len(starts)-1
k=Kokoro("kokoro.onnx","voices.bin"); SR=24000
out=np.zeros(int(T["end"]*SR),np.float32)
for i,t in enumerate(lines):
    slot=starts[i+1]-starts[i]-0.3; speed=1.0
    a,sr=k.create(t,voice="am_michael",speed=speed,lang="en-us")
    if len(a)/sr>slot:
        speed=min(1.3,len(a)/sr/slot*1.03); a,sr=k.create(t,voice="am_michael",speed=speed,lang="en-us")
    assert sr==SR
    print(i,round(len(a)/sr,1),"of",round(slot,1),"speed",round(speed,2),"OVER" if len(a)/sr>slot+0.3 else "")
    p=int((starts[i]+0.15)*SR); a=a[:len(out)-p]; out[p:p+len(a)]+=a
sf.write("voice.wav",out,SR)
subprocess.run(["ffmpeg","-y","-loglevel","error","-i","FireLab_Demo.mp4","-i","voice.wav","-map","0:v","-map","1:a","-c:v","copy","-af","loudnorm=I=-16:TP=-1.5","-ar","48000","-c:a","aac","-b:a","160k","-movflags","+faststart","voiced.mp4"],check=True)
