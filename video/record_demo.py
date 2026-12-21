import subprocess, sys, time, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

W,H,SW,SH,SX,SY,FPS=1920,1080,1536,864,192,58,30
def font(s,b=False): return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSans{'-Bold' if b else ''}.ttf",s)
def arr(im): return cv2.cvtColor(np.array(im),cv2.COLOR_RGB2BGR)
BG={}
def background(cap,sub):
    if (cap,sub) not in BG:
        im=Image.new("RGB",(W,H),(17,21,30)); d=ImageDraw.Draw(im)
        d.rounded_rectangle((SX-22,SY-26,SX+SW+22,SY+SH+22),22,fill=(5,6,9),outline=(84,92,110),width=2)
        d.ellipse((W//2-5,SY-18,W//2+5,SY-8),fill=(34,42,58))
        y=SY+SH+22
        d.polygon([(SX-110,y),(SX+SW+110,y),(SX+SW+70,y+24),(SX-70,y+24)],fill=(150,156,168))
        d.rounded_rectangle((W//2-110,y,W//2+110,y+9),6,fill=(105,111,124))
        d.text((W//2,1000),cap,font=font(34,True),fill=(255,255,255),anchor="mm")
        d.text((W//2,1046),sub,font=font(23),fill=(160,172,194),anchor="mm")
        BG[(cap,sub)]=arr(im)
    return BG[(cap,sub)]

def card(title,lines):
    im=Image.new("RGB",(W,H),(12,15,22)); d=ImageDraw.Draw(im)
    d.text((W//2,380),title,font=font(74,True),fill=(255,255,255),anchor="mm")
    d.rounded_rectangle((W//2-70,455,W//2+70,463),4,fill=(255,107,44))
    for i,t in enumerate(lines): d.text((W//2,540+i*62),t,font=font(34),fill=(186,197,217),anchor="mm")
    return arr(im)

ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
    "-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p","-movflags","+faststart","part.mp4"],stdin=subprocess.PIPE)
n=0; cap=sub=""; marks=[]
def write(frame,k=1):
    global n
    b=frame.tobytes()
    for _ in range(k): ff.stdin.write(b)
    n+=k
def shot(k=1):
    img=cv2.imdecode(np.frombuffer(pg.screenshot(type="jpeg",quality=92),np.uint8),1)
    f=background(cap,sub).copy(); f[SY:SY+SH,SX:SX+SW]=img; write(f,max(1,k))
def hold(s): shot(int(s*FPS))
def say(c,s=""):
    global cap,sub
    cap,sub=c,s; marks.append((round(n/FPS,1),c))

pos=[700,500]
def move(x,y,frames=12):
    x0,y0=pos
    for i in range(1,frames+1):
        t=i/frames; t=t*t*(3-2*t)
        pg.evaluate("([x,y])=>{cur.style.left=x+'px';cur.style.top=y+'px'}",[x0+(x-x0)*t,y0+(y-y0)*t]); shot()
    pos[:]=[x,y]
def centre(sel):
    pg.locator(sel).scroll_into_view_if_needed(); b=pg.locator(sel).bounding_box()
    return b["x"]+b["width"]/2,b["y"]+b["height"]/2
def ripple():
    pg.evaluate("()=>{ring.style.left=cur.style.left;ring.style.top=cur.style.top;ring.style.display='block'}"); shot(5)
    pg.evaluate("()=>ring.style.display='none'")
def click(sel,wait=350):
    x,y=centre(sel); move(x,y); ripple(); pg.mouse.click(x,y); pg.wait_for_timeout(wait); shot(6)
def slider(id,val):
    sel="#"+id; x,y=centre(sel); b=pg.locator(sel).bounding_box()
    v0,lo,hi=pg.evaluate(f"[+{id}.value,+{id}.min,+{id}.max]")
    at=lambda v:b["x"]+8+(b["width"]-16)*(v-lo)/(hi-lo)
    move(at(v0),y,9)
    for i in range(1,11):
        v=v0+(val-v0)*i/10
        pg.evaluate(f"v=>{{{id}.value=v;{id}.oninput();cur.style.left=({at(v0)}+({at(val)}-{at(v0)})*{i/10})+'px'}}",v); shot()
    pos[0]=at(val)
    pg.evaluate(f"()=>{id}.onchange&&{id}.onchange()"); pg.wait_for_timeout(350); shot(10)
def run(seconds,maxsteps=400,stride=1):
    """Advance the model the same way the Go loop does, filming each step."""
    total=int(seconds*FPS); used=0; done=0; per=max(1,total//max(1,maxsteps//stride))
    while done<maxsteps and pg.evaluate("state.running"):
        for _ in range(stride):
            pg.evaluate("step()"); done+=1
            if not pg.evaluate("state.running"): break
        shot(per); used+=per
        if used>=total: break
def go(seconds,maxsteps=400,stride=1):
    click("#go",150); run(seconds,maxsteps,stride)
    if pg.evaluate("playing"): click("#go",150)
def result(s=1.6):
    global sub
    sub=f"Result at step {pg.evaluate('state.step')}: {pg.evaluate('state.burnt_pct'):.1f}% of the trees burnt"; hold(s)
def cell(x,y):
    b=pg.locator("#forest").bounding_box()
    return b["x"]+(x+.5)/80*b["width"], b["y"]+(79.5-y)/80*b["height"]

with sync_playwright() as p:
    br=p.chromium.launch(); pg=br.new_page(viewport={"width":SW,"height":SH},accept_downloads=True)
    errs=[]; pg.on("pageerror",lambda e:errs.append(str(e)))
    pg.goto("http://127.0.0.1:8765"); pg.wait_for_function("state!==null")
    pg.evaluate("""()=>{window.loop=()=>{};
      for(const [id,css,html] of [['ring','width:44px;height:44px;margin:-22px;border:3px solid #ffc24b;border-radius:50%;display:none',''],
        ['cur','width:26px;height:30px','<svg width="26" height="30" viewBox="0 0 13 15"><path d="M1 1v11l3-2.6 2 4.6 2.4-1-2-4.4h4z" fill="#fff" stroke="#000" stroke-width="1"/></svg>']]){
        const e=document.createElement('div');e.id=id;e.innerHTML=html;e.style.cssText='position:fixed;left:700px;top:500px;z-index:99;pointer-events:none;'+css;document.body.appendChild(e);}}""")
    pg.wait_for_timeout(500)

    marks.append((0,"Title"))
    write(card("Forest Fire Spreading",["An agent-based model built with Python and Mesa","CS486 Agent-Based Modelling  ·  National University of Technology","Ali Ahmed Khoso  ·  Mian Shakar Afzal","Muhammad Salman  ·  Abdul Mateen Amir"]),4*FPS)
    say("FireLab: our simulation workbench","Agents: trees and firefighters on an 80 × 80 grid"); hold(3.5)

    say("1. Baseline: watch the fire spread","Tree density 75%, humidity 20%, no wind"); click("[data-p=base]"); go(6); result()
    say("2. Low density: 50% trees","Trees are too far apart"); slider("density",.5); go(2.5); result()
    say("3. High density: 90% trees","Fuel is connected"); slider("density",.9); go(5,stride=2); result()
    say("4. Humid day","Humidity 50%"); click("[data-p=humid]"); go(4,stride=2); result()
    say("5. Dry storm: wind toward the East","Dense, dry forest with wind and embers"); click("[data-p=storm]"); go(5,stride=2); result(1)
    say("6. Change the wind direction","Wind now blows toward the North"); slider("wind_dir",90); go(4.5,stride=2); result(1)

    say("7. Ember jumps and a firebreak","Burning embers start new fires downwind"); click("[data-p=spot]")
    click("[data-tool=firebreak]")
    a=cell(54,65); b=cell(54,15); move(*a); pg.mouse.move(*a); pg.mouse.down()
    for i in range(1,26):
        xy=(a[0],a[1]+(b[1]-a[1])*i/25); pg.mouse.move(*xy,steps=2)
        pg.evaluate("([x,y])=>{cur.style.left=x+'px';cur.style.top=y+'px'}",list(xy)); pg.wait_for_timeout(60); shot(2)
    pos[:]=b; pg.mouse.up(); pg.wait_for_timeout(500)
    go(6); result(1.2)

    say("8. Mixed forest: three tree species","Pine catches fire more easily than oak"); click("[data-tool=inspect]"); click("[data-p=mixed]"); go(2.5,30)
    x,y=cell(20,60); move(x,y); ripple()
    sp=pg.evaluate("(()=>{for(let r=0;r<20;r++)for(let dx=-r;dx<=r;dx++){const x=20+dx,y=60+r;if(state.cells[y*80+x]==='1')return [x,y]}})()")
    x,y=cell(*sp); move(x,y,4); pg.mouse.click(x,y); pg.wait_for_timeout(350)
    say("Agent inspector: a single tree","Species and state of the selected agent"); hold(2.5)

    say("9. Ignite tool","Click any healthy tree to start another fire"); click("[data-p=base]"); click("[data-tool=ignite]")
    for c in [(15,15),(65,62),(12,66)]:
        t=pg.evaluate("([cx,cy])=>{for(let r=0;r<9;r++)for(let y=cy-r;y<=cy+r;y++)for(let x=cx-r;x<=cx+r;x++)if(state.cells[y*80+x]==='1')return [x,y]}",list(c))
        x,y=cell(*t); move(x,y,8); ripple(); pg.mouse.click(x,y); pg.wait_for_timeout(350); shot(4)
    go(3.5,45)

    say("10. Firefighter agents","12 firefighters respond after 5 steps"); click("[data-tool=inspect]"); click("[data-p=crew]"); go(3.5,9)
    a=pg.evaluate("state.firefighters[0]"); x,y=cell(a["x"],a["y"]); move(x,y); ripple(); pg.mouse.click(x,y); pg.wait_for_timeout(400)
    say("Agent inspector: a single firefighter","Position, status, strategy and trees put out")
    pg.evaluate("document.querySelector('aside.r').scrollTop=document.querySelector('#insp').offsetTop-260"); hold(3)
    pg.evaluate("()=>{sel=null;document.querySelector('aside.r').scrollTop=0;document.querySelector('#insp').innerHTML='<tr><td class=muted>Nothing selected</td><td></td></tr>'}")
    say("Blue trees were saved by firefighters","They move to the fire and put it out"); go(3.5); result(1.5)

    say("11. Add your own firefighter","Click the forest to place a new agent"); click("#setup"); click("[data-tool=firefighter]")
    for c in [(30,40),(52,40),(40,54)]:
        x,y=cell(*c); move(x,y,8); ripple(); pg.mouse.click(x,y); pg.wait_for_timeout(350); shot(5)
    say("12. Second strategy: attack the fire head","Firefighters prefer the downwind side"); click("[data-tool=inspect]")
    x,y=centre("#strategy"); move(x,y); ripple(); slider("wind_speed",2)
    pg.select_option("#strategy","head"); pg.wait_for_timeout(400); hold(1); go(4); result(1.2)

    say("13. Step, speed and random seed","Move one step at a time, or make a new forest"); click("[data-p=base]")
    for _ in range(4): click("#step",150)
    slider("speed",25); click("#newseed")
    hold(1)

    say("14. Experiments tab","10 runs for each tree density"); pg.select_option("#strategy","nearest"); pg.wait_for_timeout(400); click("[data-tab=exp]")
    def experiment():
        click("#e_go",30); k=0
        while pg.evaluate("expBusy") and k<400: shot(1); pg.wait_for_timeout(120); k+=1
        shot(20)
    experiment(); say("Mean result with error bars","The curve rises sharply between 55% and 70% density"); hold(2.5)
    say("Compare two settings","Same experiment again with 40% humidity"); click("[data-tab=sim]"); slider("humidity",.4); click("[data-tab=exp]"); experiment(); hold(2)
    say("Export the results","Download the table as a CSV file")
    with pg.expect_download(): click("#e_csv")
    hold(1.5)
    say("15. Model description","Agents, environment and interaction rules"); click("[data-tab=doc]"); hold(4.5)
    marks.append((round(n/FPS,1),"Thanks"))
    write(card("Thank you",["Trees and firefighters follow simple local rules.","Together they create large fire patterns."]),4*FPS)
    br.close()
ff.stdin.close(); assert ff.wait()==0
import os; os.rename("part.mp4","FireLab_Demo.mp4")
print("seconds",n/FPS,"errors",errs)
import json; json.dump({"marks":marks,"end":n/FPS},open("marks.json","w"))
for m in marks: print(m)
