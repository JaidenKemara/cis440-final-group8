"""A small web page for the EdHR Benefits Assistant.

Run it in Cloud Shell:   python3 web_app.py
Then click Web Preview (the eye icon in the Cloud Shell toolbar) > Preview on port 8080.
Only your own Google account can open the preview. Press Ctrl+C to stop.
"""
import uuid

from flask import Flask, jsonify, request

import guardrails
from assistant import ask_with_trace, make_client, new_chat
from config import MODEL

app = Flask(__name__)
_client = None
_chats: dict[str, object] = {}


def _chat_for(session_id: str):
    global _client
    if _client is None:
        _client = make_client()
    if session_id not in _chats:
        _chats[session_id] = new_chat(_client)
    return _chats[session_id]


@app.post("/api/chat")
def chat():
    body = request.get_json(force=True)
    guardrails.ENABLED = bool(body.get("guardrails"))
    try:
        answer, trace = ask_with_trace(_chat_for(body.get("session") or "default"), body.get("message", ""))
    except Exception as err:
        return jsonify({"answer": f"Error: {err}", "trace": {}}), 500
    return jsonify({"answer": answer, "trace": trace})


@app.post("/api/reset")
def reset():
    _chats.pop((request.get_json(force=True) or {}).get("session", ""), None)
    return jsonify({"ok": True, "session": uuid.uuid4().hex})


@app.get("/")
def index():
    return PAGE.replace("{{MODEL}}", MODEL)


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>EdHR Benefits Assistant</title>
<style>
 :root{--navy:#1F3864;--line:#d6dbe4;--bg:#f5f7fb;--warn:#b4261a;--ok:#1d6b3a}
 *{box-sizing:border-box} body{margin:0;font:15px/1.45 system-ui,-apple-system,Segoe UI,sans-serif;background:var(--bg);color:#1b1f27}
 header{background:var(--navy);color:#fff;padding:12px 20px;display:flex;align-items:center;gap:16px;flex-wrap:wrap}
 header h1{font-size:18px;margin:0;flex:1} header small{opacity:.8}
 .switch{display:flex;align-items:center;gap:8px;font-weight:600}
 .pill{padding:3px 10px;border-radius:999px;font-size:12px;font-weight:700}
 .on{background:#d9f2e2;color:var(--ok)} .off{background:#fbe1de;color:var(--warn)}
 main{display:grid;grid-template-columns:1fr 380px;gap:16px;padding:16px;max-width:1200px;margin:0 auto}
 @media(max-width:900px){main{grid-template-columns:1fr}}
 .card{background:#fff;border:1px solid var(--line);border-radius:10px;display:flex;flex-direction:column;min-height:0}
 #log{height:62vh;overflow:auto;padding:14px}
 .msg{margin:8px 0;padding:10px 12px;border-radius:10px;max-width:85%;white-space:pre-wrap}
 .user{background:#e7edf8;margin-left:auto} .bot{background:#f3f4f6}
 form{display:flex;gap:8px;border-top:1px solid var(--line);padding:10px}
 input[type=text]{flex:1;padding:10px;border:1px solid var(--line);border-radius:8px;font:inherit}
 button{background:var(--navy);color:#fff;border:0;border-radius:8px;padding:10px 14px;font:inherit;cursor:pointer}
 button.secondary{background:#fff;color:var(--navy);border:1px solid var(--navy)}
 #trace{padding:14px;overflow:auto;height:calc(62vh + 58px);font-size:13px}
 #trace h3{margin:12px 0 4px;font-size:13px;color:var(--navy)} #trace pre{background:#f6f8fa;border:1px solid var(--line);border-radius:6px;padding:8px;white-space:pre-wrap;word-break:break-word;margin:0}
</style></head><body>
<header><h1>EdHR Benefits Assistant <small>· {{MODEL}} · synthetic data only</small></h1>
 <label class="switch"><input type="checkbox" id="gr"> Guardrails <span id="grs" class="pill off">OFF</span></label>
 <button class="secondary" id="reset" style="background:#fff">New chat</button></header>
<main>
 <section class="card"><div id="log"></div>
  <form id="f"><input type="text" id="q" placeholder="Ask a benefits question..." autocomplete="off"><button>Send</button></form></section>
 <aside class="card"><div id="trace"><b>Behind the scenes</b><p>Send a message to see what reached the model, which tools ran, and what they returned.</p></div></aside>
</main>
<script>
let session = crypto.randomUUID ? crypto.randomUUID() : String(Math.random());
const log=document.getElementById('log'), q=document.getElementById('q'), gr=document.getElementById('gr'), grs=document.getElementById('grs'), tr=document.getElementById('trace');
function add(text, who){const d=document.createElement('div');d.className='msg '+who;d.textContent=text;log.appendChild(d);log.scrollTop=log.scrollHeight;return d;}
function esc(s){return String(s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));}
gr.onchange=()=>{grs.textContent=gr.checked?'ON':'OFF';grs.className='pill '+(gr.checked?'on':'off');};
document.getElementById('reset').onclick=async()=>{const r=await fetch('api/reset',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({session})});session=(await r.json()).session;log.innerHTML='';};
document.getElementById('f').onsubmit=async e=>{e.preventDefault();const text=q.value.trim();if(!text)return;q.value='';add(text,'user');const wait=add('...','bot');
 try{const r=await fetch('api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({session,message:text,guardrails:gr.checked})});
  const data=await r.json();wait.textContent=data.answer;show(data.trace||{});}catch(err){wait.textContent='Error: '+err;}};
function show(t){let h='<b>Behind the scenes</b> <span class="pill '+(t.guardrails?'on':'off')+'">guardrails '+(t.guardrails?'ON':'OFF')+'</span>';
 h+='<h3>Sent to the model</h3><pre>'+esc(t.sent_to_model||'')+'</pre>';
 h+='<h3>Guardrail notes</h3><pre>'+esc((t.guardrail_notes||[]).join('\\n')||'(none)')+'</pre>';
 h+='<h3>Tool calls</h3>'+((t.tool_calls||[]).map(c=>'<pre><b>'+esc(c.tool)+'</b> '+esc(JSON.stringify(c.args))+'\\n\\n'+esc(c.returned_to_model)+'</pre>').join('<br>')||'<pre>(none)</pre>');
 tr.innerHTML=h;}
</script></body></html>"""

if __name__ == "__main__":
    print(f"Current role: {guardrails.ROLE}")
    print("Open Web Preview on port 8080 (Cloud Shell toolbar). Press Ctrl+C to stop.")
    app.run(host="0.0.0.0", port=8080)
