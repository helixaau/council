#!/usr/bin/env python3
"""Build demo/index.html: saved debates replayed in the app's own interface, with no AI tools.

  python3 tools/build_demo.py

The page is one self-contained file. It reuses PAGE from council_app.py, so rebuild it after
changing the interface. To add or remove a debate, edit DEBATES.
"""
import json, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
from council_app import FONT, MEMBERS, PAGE, refresh, verdict  # noqa: E402

# Everything listed here becomes public if the demo is published.
DEBATES = [
    "cli/council-20261224-001315.md",
    "app/20261228-003412-29fb.json",
    "app/20261228-001339-5d63.json",
    "app/20261224-002338-52dc.json",
]
# Short names for the lists, for debates whose question is long. The player shows the question in full.
TITLES = {"20261228-003412-29fb": "Three doors, one car, one liar. Should you switch?"}
REPO_URL = "https://github.com/helixaau/council"  # the "Get the code" link; empty hides it


def from_cli(text):
    """Turn a one-round transcript from legacy/council.py into the app's events."""
    parts = re.split(r"^## (Task|Proposal: \w+|Round \d+ draft \(chair: \w+\)|Round \d+ vote: \w+|FINAL)\n", text, flags=re.M)
    parts = [(h, b.strip()) for h, b in zip(parts[1::2], parts[2::2])]
    task, final = parts[0][1], parts[-1][1]
    names = [h.split(": ")[1] for h, _ in parts if h.startswith("Proposal")]
    ev = [dict(type="start", task=task, mode="", rounds=1, members=names, files=[]), dict(type="phase", phase="propose")]
    seat = lambda n, s: ev.append(dict(type="seat", name=n, state=s))
    msg = lambda kind, n, rnd, body, **more: ev.append(
        dict(type="msg", kind=kind, name=n, round=rnd, text=body, error=None, fix=None, **more))
    draft, against, voting = "", [], False
    for n in names:
        seat(n, "think")
    for head, body in parts[1:-1]:
        name = re.search(r"(\w+)\)?$", head)[1]
        if head.startswith("Proposal"):
            msg("proposal", name, 0, body)
            seat(name, "done")
            continue
        rnd = int(re.search(r"Round (\d+)", head)[1])
        if rnd != 1:
            raise ValueError("Only one-round transcripts are supported")
        if "draft" in head:
            ev.append(dict(type="phase", phase="draft", round=rnd, chair=name))
            seat(name, "think")
            msg("draft", name, rnd, body)
            seat(name, "done")
            draft = body
            continue
        if not voting:
            voting = True
            ev.append(dict(type="phase", phase="vote", round=rnd))
            for n in names:
                seat(n, "think")
        ok = re.findall(r"VOTE:\W*(APPROVE|OBJECT)", body)[-1] == "APPROVE"
        msg("vote", name, rnd, body, approve=ok)
        seat(name, "approve" if ok else "object")
        if not ok:
            against.append(name)
    if against and not final.startswith("NO CONSENSUS"):
        raise ValueError("The votes do not match the recorded result")
    if against:
        ev.append(dict(type="final", kind="split", text=draft, **dict(zip(("title", "detail"), verdict(ev, 1)))))
    else:
        ev.append(dict(type="final", kind="consensus", title="Consensus in round 1", text=draft,
                       detail=f"{len(names)} of {len(names)} models approved."))
    return ev


def load(rel):
    path = ROOT / "sample-runs" / rel
    text = path.read_text(encoding="utf-8")
    events = json.loads(text) if path.suffix == ".json" else from_cli(text)
    if events[0].get("files"):
        raise SystemExit(f"{rel} has attached files. Their full text would be public, so it is refused.")
    return {"id": path.stem, "title": TITLES.get(path.stem, events[0]["task"]), "events": refresh(events)}


CSS = """
#compose,#running,#more,#again,#test,#folder,.home #hint{display:none!important}
.home .table,.live .seat:not(.in),aside~main>.wrap>.fine{display:none}
#home h1{font-size:44px;line-height:1.04;font-weight:700;letter-spacing:-.03em;max-width:16ch}
#home>p{color:var(--mute);font-size:17px;margin:16px 0 30px;max-width:54ch}
#ask{-webkit-line-clamp:none}#ask.long{font-size:17px;line-height:1.4;font-weight:600;letter-spacing:-.01em;text-wrap:pretty}
.card{display:grid;grid-template-columns:1fr auto;gap:4px 20px;align-items:center;width:100%;text-align:left;border-top:1px solid var(--line);padding:18px 4px}
.card:last-of-type{border-bottom:1px solid var(--line)}
.card b{font-size:20px;font-weight:700;letter-spacing:-.02em;line-height:1.25}
.card span{color:var(--mute);grid-column:1}
.card i{font-style:normal;font-weight:600;color:var(--redtext);grid-column:2;grid-row:1/3}
.card:hover b{color:var(--redtext)}
#player{margin:-10px 0 34px}
#track{height:3px;background:var(--line);margin-bottom:16px}
#track div{height:100%;width:0;background:var(--red);transition:width .3s}
#player .bar{gap:10px}
#speed{min-width:58px}
#say{min-height:78px;margin-bottom:18px;border-left:3px solid var(--line);padding:2px 0 2px 16px;font-size:16.5px}
#say b{display:block}
#say.approve{border-color:var(--green)}#say.object{border-color:var(--red)}
.fine{color:var(--mute);font-size:13px;margin-top:34px}.fine a{color:var(--redtext)}
aside .fine{margin:14px 10px 0}
@media(max-width:760px){aside~main>.wrap>.fine{display:block}body{overflow:auto}#home h1{font-size:34px}.seat{padding:0 10px;gap:7px}.link{padding:7px 12px}}
"""

HOME = """<section id="home" hidden><h1>One question. Several AIs. They argue it out.</h1>
<p>Each model answers alone. One writes a decision, then everyone votes. Objections go into the next draft, until they agree or run out of rounds.</p>
<div id="cards"></div></section>
"""

PLAYER = """<div id="player" hidden><div id="say" aria-live="off"></div><div id="track"><div></div></div>
<div class="bar"><button class="link" id="play">Pause</button><button class="link" id="speed" aria-label="Playback speed">1&times;</button><button class="link" id="skip">Skip to result</button><button class="link" id="all">All debates</button></div></div>
"""

NOTE = """<p class="fine">Real debates, replayed. The words are the models&rsquo; own. The pauses are simulated.__LINK__</p>"""

API = """const DEMO=__DATA__;
const about=d=>`${d.events[0].members.length} models${d.events[0].saboteur?", one secret saboteur":""}`;
const api=async p=>{if(p==="/api/history")return{items:DEMO.map(d=>({id:d.id,task:d.title,result:about(d)}))};throw Error("Not part of the demo")};"""

# Runs after the app's own script, and drives its view() from the saved events.
PLAY = """
M=__MEMBERS__;on=new Set(M.map(m=>m.id));busy=testing=true;ready=()=>{};
let script=[],at=0,playing=false,fast=1,tick=null;
const main=document.querySelector("main"),appView=view;
const pause=e=>e.type==="msg"?({proposal:1900,draft:2800,vote:1900}[e.kind]||1500):e.type==="phase"?700:e.type==="final"?1300:0;
view=function(){appView();const live=!!job;main.classList.toggle("home",!live);$("home").hidden=live;$("player").hidden=!live;if(!live)return;$("ask").classList.toggle("long",$("ask").textContent.length>160);
 const ph=ev.filter(e=>e.type==="phase").pop();if(!fin()&&ph?.phase==="vote"&&!ph.critic)$("stage").textContent=`Round ${ph.round}: everyone is voting`;
 const done=at>=script.length,m=ev.filter(e=>e.type==="msg").pop(),box=$("say");box.hidden=done;
 box.className=m&&m.kind==="vote"?(m.approve?"approve":"object"):"";
 box.innerHTML=m&&!m.error?`<b>${esc(label(m.name))}${m.kind==="vote"?({changed:" changed its mind",won:" is won over",lost:" withdraws its approval"}[m.shift]||(m.approve?" approves":" objects")):m.kind==="draft"?" drafts a decision":m.kind==="accuse"?(m.suspect?" suspects "+esc(label(m.suspect)):" names nobody"):""}</b>${esc(m.shift?why(m.text):gist(m.text,m.kind==='proposal'))}`:"";
 $("track").firstChild.style.width=100*at/script.length+"%";$("play").textContent=done?"Replay":playing?"Pause":"Play";$("skip").hidden=$("speed").hidden=done};
function step(){clearTimeout(tick);if(!playing)return;
 do ev.push(script[at++]);while(at<script.length&&!pause(script[at]));
 if(at>=script.length)playing=false;view();if(playing)tick=setTimeout(step,pause(script[at])/fast)}
function start(id){const d=DEMO.find(x=>x.id===id);if(!d)return home();clearTimeout(tick);job={id,past:true};cur=id;ev=[];script=d.events;at=0;playing=true;
 $("log").innerHTML="";window.history.replaceState(null,"","#"+id);main.scrollTop=0;scrollTo(0,0);history();step()}
function home(){clearTimeout(tick);playing=false;job=null;ev=[];cur=null;window.history.replaceState(null,"",location.pathname+location.search);view();history();main.scrollTop=0;scrollTo(0,0)}
$("play").onclick=()=>{if(at>=script.length)return start(cur);playing=!playing;view();if(playing)step()};
$("speed").onclick=()=>{fast=fast===1?2:fast===2?4:1;$("speed").textContent=fast+"\\u00d7";if(playing){clearTimeout(tick);tick=setTimeout(step,pause(script[at])/fast)}};
$("skip").onclick=()=>{clearTimeout(tick);ev=script.slice();at=script.length;playing=false;view()};
$("all").onclick=$("new").onclick=home;
$("list").onclick=$("cards").onclick=e=>{const b=e.target.closest("[data-id]");if(b)start(b.dataset.id)};
$("cards").innerHTML=DEMO.map(d=>`<button class="card" data-id="${d.id}"><b>${esc(d.title)}</b><span>${about(d)}</span><i>Watch</i></button>`).join("");
addEventListener("hashchange",()=>start(location.hash.slice(1)));
location.hash?start(location.hash.slice(1)):home();
</script>"""


def swap(page, old, new):
    if page.count(old) != 1:
        raise SystemExit(f"The interface in council_app.py changed: expected one match for {old[:70]!r}. Update this script.")
    return page.replace(old, new)


def between(page, start, end):
    i = page.index(start)
    return page[i:page.index(end, i)]


def js(value):
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def build():
    link = f' <a href="{REPO_URL}">Get the code</a>' if REPO_URL else ""
    note = NOTE.replace("__LINK__", link)
    page = PAGE
    page = swap(page, "<title>Trust Issues</title>", """<title>Trust Issues: watch AI models debate</title>
<meta name="description" content="Several AI models debate a question, vote, and object until they agree. Real debates, replayed.">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; font-src data:">""")
    page = swap(page, "</style>", CSS + "</style>")
    page = swap(page, '<button id="new">New debate</button>', '<button id="new">All debates</button>')
    page = swap(page, "</button></aside>", "</button>" + note + "</aside>")
    page = swap(page, '<main><div class="wrap">\n', '<main><div class="wrap">\n' + HOME)
    page = swap(page, ' <p id="hint" role="alert"></p>\n', ' <p id="hint" role="alert"></p>\n' + PLAYER)
    page = swap(page, ' <section id="log"></section>\n', ' <section id="log"></section>\n' + note + "\n")
    page = swap(page, between(page, "const api=async", "\n"), API)
    page = swap(page, between(page, '(async()=>{const s=await api("/api/status");M=', "</script>") + "</script>", PLAY)
    page = re.sub(r"\bhistory\(", "listing(", page)  # the app's history() hides window.history, which the player needs
    members = [{"id": k, "label": v[0], "fix": v[2], "installed": True} for k, v in MEMBERS.items()]
    page = page.replace("__MEMBERS__", js(members)).replace("__TOKEN__", "").replace("__FONT__", FONT)
    page = page.replace("__DATA__", js([load(d) for d in DEBATES]))  # last, so debate text is never searched
    out = ROOT / "demo"
    out.mkdir(exist_ok=True)
    (out / "index.html").write_text(page, encoding="utf-8")
    shutil.copyfile(ROOT / "assets/Inter-LICENSE.txt", out / "Inter-LICENSE.txt")  # the font is embedded in the page
    print(f"Built {out / 'index.html'} ({len(page.encode()) // 1024} KB, {len(DEBATES)} debates)")


if __name__ == "__main__":
    build()
