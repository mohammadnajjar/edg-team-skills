// Live Android emulator view for the Claude desktop app's built-in browser panel.
// Serves http://localhost:8799: the emulator screen, refreshed continuously; click = tap,
// drag = swipe, keyboard = typing; buttons for Back / Home / Apps. Local only (127.0.0.1).
import http from 'node:http'
import { execFile, spawn } from 'node:child_process'
import { join } from 'node:path'

const PORT = Number(process.env.EMU_PORT || 8799)
const SDK = join(process.env.LOCALAPPDATA || '', 'Android', 'Sdk')
const ADB = join(SDK, 'platform-tools', 'adb.exe')
const EMU = join(SDK, 'emulator', 'emulator.exe')

const adb = (args, opts = {}) => new Promise((resolve) => {
  execFile(ADB, args, { encoding: opts.binary ? 'buffer' : 'utf8', maxBuffer: 64 * 1024 * 1024, timeout: 20000 }, (err, stdout) => resolve(err ? null : stdout))
})
async function serial() {
  const out = await adb(['devices'])
  const m = out && out.match(/^(emulator-\d+)\s+device$/m)
  return m ? m[1] : null
}

const PAGE = `<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Android emulator</title>
<style>
:root{color-scheme:dark}
body{margin:0;background:#16181d;color:#e7e9ee;font:13px system-ui,Segoe UI,sans-serif;display:flex;flex-direction:column;align-items:center;gap:10px;padding:12px}
#bar{display:flex;gap:6px;flex-wrap:wrap;justify-content:center}
button{background:#2a2f3a;color:#e7e9ee;border:1px solid #3a4150;border-radius:8px;padding:7px 12px;font:inherit;cursor:pointer;min-height:34px}
button:hover{background:#343b48}
#phone{position:relative;border:10px solid #000;border-radius:28px;overflow:hidden;background:#000;box-shadow:0 8px 30px rgba(0,0,0,.5);cursor:pointer;touch-action:none}
#screen{display:block;height:min(78vh,820px);width:auto;user-select:none;-webkit-user-drag:none}
#status{color:#9aa3b2;min-height:16px}
#type{display:flex;gap:6px}
input{background:#0f1115;color:#e7e9ee;border:1px solid #3a4150;border-radius:8px;padding:7px 10px;font:inherit;width:220px}
</style></head><body>
<div id="bar">
<button onclick="post('/key?c=4')">Back</button><button onclick="post('/key?c=3')">Home</button><button onclick="post('/key?c=187')">Apps</button>
<button onclick="post('/start')">Start emulator</button><button onclick="rotate()">Pause</button>
</div>
<div id="phone"><img id="screen" alt="Android emulator screen" draggable="false"></div>
<div id="type"><input id="txt" placeholder="Type into the focused field"><button onclick="sendText()">Send</button></div>
<div id="status">Connecting...</div>
<script>
const img=document.getElementById('screen'),st=document.getElementById('status');let W=1080,H=2400,paused=false,down=null;
async function post(u){await fetch(u,{method:'POST'});setTimeout(load,350)}
function rotate(){paused=!paused;event.target.textContent=paused?'Resume':'Pause';if(!paused)load()}
function sendText(){const t=document.getElementById('txt');if(t.value){post('/text?t='+encodeURIComponent(t.value));t.value=''}}
document.getElementById('txt').addEventListener('keydown',e=>{if(e.key==='Enter')sendText()});
function devXY(e){const r=img.getBoundingClientRect();return[Math.round((e.clientX-r.left)/r.width*W),Math.round((e.clientY-r.top)/r.height*H)]}
img.addEventListener('pointerdown',e=>{down={xy:devXY(e),t:Date.now()};img.setPointerCapture(e.pointerId)});
img.addEventListener('pointerup',e=>{if(!down)return;const[a,b]=down.xy,[c,d]=devXY(e);const dist=Math.hypot(c-a,d-b);
 if(dist<20){post('/tap?x='+a+'&y='+b)}else{post('/swipe?x1='+a+'&y1='+b+'&x2='+c+'&y2='+d+'&ms='+Math.max(120,Date.now()-down.t))}down=null});
img.addEventListener('wheel',e=>{e.preventDefault();const y=Math.round(H*.5);const dy=e.deltaY>0?-Math.round(H*.3):Math.round(H*.3);post('/swipe?x1='+Math.round(W/2)+'&y1='+y+'&x2='+Math.round(W/2)+'&y2='+(y+dy)+'&ms=200')},{passive:false});
async function load(){if(paused)return;try{const r=await fetch('/status');const s=await r.json();if(!s.online){st.textContent=s.note;setTimeout(load,2000);return}
 W=s.width;H=s.height;const u='/shot.png?'+Date.now();const n=new Image();n.onload=()=>{img.src=u;st.textContent=s.serial+'  '+W+'x'+H+'  - click to tap, drag to swipe, wheel to scroll';setTimeout(load,400)};n.onerror=()=>setTimeout(load,1000);n.src=u}catch(e){st.textContent='Server not reachable';setTimeout(load,2000)}}
load();
</script></body></html>`

let cachedSize = { at: 0, width: 1080, height: 2400 }
const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, 'http://localhost')
  const q = (k) => url.searchParams.get(k) || ''
  const int = (k) => String(parseInt(q(k), 10) || 0)
  try {
    if (url.pathname === '/') { res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' }); return res.end(PAGE) }
    const s = await serial()
    if (url.pathname === '/status') {
      if (!s) { res.writeHead(200, { 'content-type': 'application/json' }); return res.end(JSON.stringify({ online: false, note: 'No emulator running. Press Start emulator.' })) }
      const boot = ((await adb(['-s', s, 'shell', 'getprop', 'sys.boot_completed'])) || '').trim()
      if (boot !== '1') { res.writeHead(200, { 'content-type': 'application/json' }); return res.end(JSON.stringify({ online: false, note: 'Emulator is booting...' })) }
      if (Date.now() - cachedSize.at > 15000) {
        const m = ((await adb(['-s', s, 'shell', 'wm', 'size'])) || '').match(/(?:Override|Physical) size:\s*(\d+)x(\d+)/)
        if (m) cachedSize = { at: Date.now(), width: +m[1], height: +m[2] }
      }
      res.writeHead(200, { 'content-type': 'application/json' })
      return res.end(JSON.stringify({ online: true, serial: s, width: cachedSize.width, height: cachedSize.height }))
    }
    if (url.pathname === '/start') { spawn(EMU, ['-avd', q('avd') || process.env.EDG_EMU_AVD || 'Pixel_8', '-no-snapshot-save'], { detached: true, stdio: 'ignore' }).unref(); res.writeHead(204); return res.end() }
    if (!s) { res.writeHead(503); return res.end('offline') }
    if (url.pathname === '/shot.png') {
      const png = await adb(['-s', s, 'exec-out', 'screencap', '-p'], { binary: true })
      if (!png) { res.writeHead(503); return res.end() }
      res.writeHead(200, { 'content-type': 'image/png', 'cache-control': 'no-store' }); return res.end(png)
    }
    if (url.pathname === '/tap') await adb(['-s', s, 'shell', 'input', 'tap', int('x'), int('y')])
    else if (url.pathname === '/swipe') await adb(['-s', s, 'shell', 'input', 'swipe', int('x1'), int('y1'), int('x2'), int('y2'), int('ms')])
    else if (url.pathname === '/key') await adb(['-s', s, 'shell', 'input', 'keyevent', int('c')])
    else if (url.pathname === '/text') {
      const t = q('t').replace(/([\\"'`$&|;<>()*?!#~])/g, '\\$1').replace(/ /g, '%s')
      await adb(['-s', s, 'shell', 'input', 'text', t])
    } else { res.writeHead(404); return res.end() }
    res.writeHead(204); return res.end()
  } catch (e) { res.writeHead(500); return res.end(String(e)) }
})
server.listen(PORT, '127.0.0.1', () => console.log(`Android emulator view on http://localhost:${PORT}`))
