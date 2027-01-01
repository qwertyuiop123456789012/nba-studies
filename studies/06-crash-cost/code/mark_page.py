"""A page for marking the 100 drawings by clicking, for a person. It shows the same shots and letters as ../marking/sheet-*.png, drawn larger.
It never shows the rule's answer, Claude's marks, the result, the teams or the names.

python3 mark_page.py     then open http://localhost:8766. Every mark is saved at once to ../marking/marks-owner.csv (shot, letters that went).
A shot with no letters was marked "nobody went". A shot that isn't in the file hasn't been marked.
"""
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
import pandas as pd

OUT = Path("~/nba-reruns/06-crash-cost").expanduser(); HERE = Path(__file__).resolve().parents[1] / "marking"; SAVE = HERE / "marks-owner.csv"; PORT = 8766


def shots():
    """Positions only, in feet from the basket. Letters come from key.csv, so they are the ones on the sheets."""
    k = pd.read_csv(HERE / "key.csv", dtype={"game": str, "action": str, "player": str}); p = pd.read_parquet(OUT / "players.parquet")
    p = p.assign(game=p.game.astype(str), action=p.action.astype(str), player=p.player.astype(str))
    k["game"] = k.game.str.lstrip("0"); p["game"] = p.game.str.lstrip("0"); out = []
    for n, g in k.groupby("shot"):
        q = p[(p.game == g.game.iloc[0]) & (p.action == g.action.iloc[0])]; letter = dict(zip(g.player, g.letter))
        assert len(q) == 10 and sorted(letter.values()) == list("ABCDS"), n
        rows = [[letter.get(r.player, "")] + [round(float(v), 2) for v in (r.x0, r.y0, r.xm, r.ym, r.x1, r.y1)] for r in q.itertuples()]
        out.append(sorted(rows, key=lambda r: r[0]))
    assert len(out) == 100
    return out


def load():
    if not SAVE.exists(): return {}
    d = pd.read_csv(SAVE, dtype=str, keep_default_na=False); return dict(zip(d.shot, d.went))


def save(m):
    for k, v in m.items():
        assert k.isdigit() and 1 <= int(k) <= 100 and set(v) <= set("ABCD")
    t = SAVE.with_suffix(".tmp"); t.write_text("shot,went\n" + "".join(f"{k},{''.join(sorted(m[k]))}\n" for k in sorted(m, key=int))); t.replace(SAVE)


PAGE = r"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Who went to the glass?</title><style>
:root{color-scheme:light}*{box-sizing:border-box}body{margin:0;font:16px/1.45 system-ui;color:#222;background:#fff}main{max-width:620px;margin:auto;padding:14px 16px 28px}
h1{font-size:20px;margin:0}header{display:flex;justify-content:space-between;align-items:baseline;gap:12px}p{margin:6px 0 10px;color:#444}
svg{width:100%;max-height:50vh;display:block;border:1px solid #ccc;background:#fff}.m{cursor:pointer}.row{display:flex;gap:8px;margin-top:10px;flex-wrap:wrap}
button{font:inherit;padding:9px 14px;border:1px solid #888;border-radius:6px;background:#fff;color:#222;cursor:pointer}button.go{background:#222;color:#fff;border-color:#222;margin-left:auto}button:disabled{opacity:.4;cursor:default}
button:focus-visible{outline:3px solid #7aa7e0}#said{min-height:24px;margin:10px 0 0;font-weight:600}#err{color:#a00}progress{width:100%;height:8px}</style>
<main><header><h1 id="t"></h1><span id="c"></span></header><progress id="p" max="100"></progress>
<p>Click every orange teammate (A to D) who <b>went to the glass</b>: by the end he ran in toward the basket, or was already close and stayed to rebound. Standing outside, drifting or running back doesn't count. Leave out the shooter, S.</p>
<svg id="s" viewBox="-6 -25.5 48.5 51" role="img" aria-label="Court with the players' paths"></svg>
<div id="said" aria-live="polite"></div><div class="row"><button id="b">Back</button><button id="u">Next unmarked</button><button class="go" id="n"></button></div>
<p>The thin tail shows the path while the ball was in the air. The letter is where he ended. Gray is the defense. Keys: A to D, Enter to save, left arrow to go back.</p><div id="err" role="alert"></div></main>
<script>const S=__SHOTS__,M=__MARKS__;let i=0,w=new Set,busy=false;const $=x=>document.getElementById(x);
const next=()=>{for(let k=0;k<100;k++)if(!(k+1 in M))return k;return -1};
function show(k){i=k;w=new Set(M[k+1]||"");draw()}
function draw(){let h='<g fill="none" stroke="#b8b8b8" stroke-width=".15"><rect x="-5.25" y="-25" width="47" height="50"/><rect x="-5.25" y="-8" width="19" height="16"/><path d="M-5.25 -22H8.9A23.75 23.75 0 0 1 8.9 22H-5.25"/></g><circle r=".75" fill="none" stroke="#000" stroke-width=".25"/>';
for(const pass of [0,1])for(const [l,a,b,c,d,e,f] of S[i]){if(!!l!=!!pass)continue;const q=l?"#c65000":"#8a8a8a",on=w.has(l);
h+=`<g ${l&&l!="S"?`class="m" data-l="${l}"`:""}><polyline points="${a},${-b} ${c},${-d} ${e},${-f}" fill="none" stroke="${q}" stroke-width=".3"/><circle cx="${a}" cy="${-b}" r=".3" fill="${q}"/>`;
if(on)h+=`<circle cx="${e}" cy="${-f}" r="2" fill="none" stroke="#111" stroke-width=".45"/>`;
h+=`<circle cx="${e}" cy="${-f}" r="${l?1.35:.7}" fill="${q}"/>`+(l?`<text x="${e}" y="${-f+.6}" text-anchor="middle" font-size="1.7" font-weight="700" fill="#fff">${l}</text>`:"")+(l&&l!="S"?`<circle cx="${e}" cy="${-f}" r="2.1" fill="transparent"/>`:"")+"</g>"}
$("s").innerHTML=h;document.querySelectorAll(".m").forEach(g=>g.onclick=()=>flip(g.dataset.l));const n=Object.keys(M).length,L=[...w].sort();
$("t").textContent="Shot "+(i+1)+" of 100";$("c").textContent=n+" marked";$("p").value=n;$("said").textContent=L.length?"Went: "+L.join(", "):(i+1 in M?"Saved as: nobody went":n==100?"All 100 are marked":"");
$("n").textContent=L.length?"Save and next":"Nobody went, next";$("b").disabled=i==0;$("u").disabled=next()<0}
function flip(l){w.has(l)?w.delete(l):w.add(l);draw()}
async function go(){if(busy)return;busy=true;const v=[...w].sort().join("");try{const r=await fetch("/save",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({shot:String(i+1),went:v})});if(!r.ok)throw 0;M[i+1]=v;$("err").textContent="";show(Math.min(i+1,99))}catch(e){$("err").textContent="That mark was not saved. Ask Claude to start the marking page again, then reload."}busy=false}
$("n").onclick=go;$("b").onclick=()=>show(i-1);$("u").onclick=()=>show(next());
onkeydown=e=>{if(e.metaKey||e.ctrlKey||e.altKey||e.repeat)return;const k=e.key.toUpperCase();if("ABCD".includes(k)&&k.length==1)flip(k);else if(e.key=="Enter"){e.preventDefault();go()}else if(e.key=="ArrowLeft"&&i)show(i-1)};show(Math.max(next(),0))</script></html>"""


class H(BaseHTTPRequestHandler):
    def out(self, code, body=b"", kind="text/html; charset=utf-8"):
        self.send_response(code); self.send_header("Content-Type", kind); self.send_header("Cache-Control", "no-store"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        if self.path != "/": return self.out(404)
        self.out(200, PAGE.replace("__SHOTS__", json.dumps(SHOTS)).replace("__MARKS__", json.dumps(load())).encode())

    def do_POST(self):
        if self.path != "/save" or self.headers.get("Content-Type") != "application/json": return self.out(400)
        try:
            d = json.loads(self.rfile.read(int(self.headers["Content-Length"]))); m = load(); m[d["shot"]] = d["went"]; save(m)
        except (AssertionError, KeyError, ValueError, TypeError, AttributeError): return self.out(400)
        self.out(200)

    def log_message(self, *a): pass


if __name__ == "__main__":
    SHOTS = shots(); print(f"http://localhost:{PORT}", flush=True); HTTPServer(("127.0.0.1", PORT), H).serve_forever()
