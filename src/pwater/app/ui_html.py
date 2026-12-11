"""The app page (one HTML file, no internet needed)."""

UI = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>pwater __VERSION__</title>
<style>
:root{--navy:#14233c;--navy2:#1c3050;--teal:#1f7a74;--teal2:#2a9d8f;--bg:#f4f6f9;--line:#d9dee6;--ink:#1e293b;--mut:#64748b;
--amber:#b45309;--amberbg:#fff4e0;--red:#b91c1c;--green:#15803d;--violet:#7c3aed}
*{box-sizing:border-box}html,body{margin:0;height:100%;font:13px/1.4 "Segoe UI",Inter,system-ui,sans-serif;color:var(--ink);background:var(--bg)}
button{font:inherit;cursor:pointer;border:1px solid var(--line);background:#fff;color:var(--ink);padding:5px 10px;border-radius:4px}
button:hover{border-color:var(--teal)}button.pri{background:var(--teal);border-color:var(--teal);color:#fff}button.pri:hover{background:var(--teal2)}
button.on{background:var(--navy);color:#fff;border-color:var(--navy)}button:disabled{opacity:.45;cursor:default}
input,select{font:inherit;border:1px solid var(--line);border-radius:3px;padding:4px 6px;width:100%;background:#fff;color:var(--ink)}
input::placeholder{color:var(--amber);opacity:.9}
#top{height:48px;background:var(--navy);color:#fff;display:flex;align-items:center;gap:8px;padding:0 12px}
#top .logo{font-weight:700;letter-spacing:.5px;font-size:15px;margin-right:10px}#top .logo span{color:#7dd3c8}
#top button{background:transparent;color:#e2e8f0;border-color:#33496b}#top button:hover{border-color:#7dd3c8}
#top button.pri{background:var(--teal);border-color:var(--teal);color:#fff}
#top .name{font-weight:600;color:#fff;margin:0 8px;max-width:340px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#top .sp{flex:1}#saved{color:#94a3b8;font-size:12px;min-width:60px}
#main{position:absolute;top:48px;bottom:0;left:0;right:0;display:flex}
#left{width:220px;background:#fff;border-right:1px solid var(--line);overflow:auto;flex:none}
#left h4{margin:12px 12px 6px;font-size:11px;text-transform:uppercase;letter-spacing:.8px;color:var(--mut)}
.proj{padding:7px 12px;border-left:3px solid transparent;cursor:pointer}.proj:hover{background:#f1f5f9}
.proj.cur{border-left-color:var(--teal);background:#eef7f6}.proj small{color:var(--mut);display:block}
.dot{display:inline-block;width:7px;height:7px;border-radius:50%;margin-right:5px;background:#cbd5e1}.dot.ok{background:var(--green)}.dot.bad{background:var(--red)}
#center{flex:1;position:relative;overflow:hidden;background:#fbfcfd}
#cv{position:absolute;inset:0;width:100%;height:100%;cursor:crosshair}
#tools{position:absolute;top:10px;left:10px;display:flex;gap:4px;flex-wrap:wrap;background:#fff;padding:5px;border:1px solid var(--line);border-radius:5px;box-shadow:0 1px 3px rgba(0,0,0,.06)}
#tools button{padding:4px 8px;font-size:12px}#tools .sep{width:1px;background:var(--line);margin:0 3px}
#view{position:absolute;bottom:44px;right:10px;background:#fff;padding:6px 8px;border:1px solid var(--line);border-radius:5px;font-size:12px;display:flex;gap:8px;align-items:center}
#view select{width:auto;padding:2px 4px}#view input[type=range]{width:80px}
#hint{position:absolute;bottom:10px;left:10px;background:rgba(20,35,60,.88);color:#fff;padding:6px 10px;border-radius:4px;font-size:12px;max-width:70%}
#legend{position:absolute;bottom:10px;right:10px;background:#fff;border:1px solid var(--line);border-radius:5px;padding:6px 9px;font-size:11.5px}
#legend i{display:inline-block;width:10px;height:10px;border-radius:50%;margin:0 4px 0 8px;vertical-align:-1px}
#right{width:360px;background:#fff;border-left:1px solid var(--line);display:flex;flex-direction:column;flex:none}
#tabs{display:flex;border-bottom:1px solid var(--line)}#tabs div{flex:1;text-align:center;padding:9px 0;cursor:pointer;color:var(--mut);font-weight:600;border-bottom:2px solid transparent}
#tabs div.on{color:var(--navy);border-bottom-color:var(--teal)}
#panel{flex:1;overflow:auto;padding:12px}
.sec{font-size:11px;text-transform:uppercase;letter-spacing:.8px;color:var(--mut);margin:14px 0 6px;font-weight:600}.sec:first-child{margin-top:0}
.row{display:grid;grid-template-columns:44% 56%;align-items:center;gap:6px;margin:4px 0}.row label{color:#334155}
.badge{display:inline-block;font-size:10.5px;padding:1px 6px;border-radius:9px;background:var(--amberbg);color:var(--amber);margin-left:4px;font-weight:600}
.badge.g{background:#e7f6ee;color:var(--green)}.badge.r{background:#fde8e8;color:var(--red)}.badge.t{background:#e6f4f2;color:var(--teal)}
.status{padding:10px;border-radius:5px;color:#fff;font-weight:600;margin-bottom:8px}.status.ok{background:var(--green)}.status.bad{background:var(--red)}
.ind{background:var(--amberbg);color:#7c2d12;border:1px solid #f5d6a8;padding:8px;border-radius:5px;margin-bottom:8px;font-size:12px}
.warn{background:#fde8e8;color:#7f1d1d;border:1px solid #f5b5b5;padding:8px;border-radius:5px;margin:6px 0;font-size:12px}
table{border-collapse:collapse;width:100%;font-size:11.5px}th{background:var(--navy);color:#fff;font-weight:600;padding:3px 4px;text-align:left;position:sticky;top:0}
td{padding:3px 4px;border-bottom:1px solid #eef1f5}tr.click:hover td{background:#f1f5f9;cursor:pointer}td.a{background:var(--amberbg)}td.bad{color:var(--red);font-weight:600}
.kv{display:grid;grid-template-columns:52% 48%;gap:2px 6px;font-size:12px}.kv b{font-weight:600}
.muted{color:var(--mut);font-size:12px}.ass li{margin:3px 0}
#modal{position:fixed;inset:0;background:rgba(15,23,42,.45);display:none;align-items:center;justify-content:center;z-index:9}
#modal .box{background:#fff;border-radius:6px;padding:18px;width:460px;max-height:80vh;overflow:auto;box-shadow:0 10px 30px rgba(0,0,0,.25)}
#modal h3{margin:0 0 10px;color:var(--navy)}#modal .btns{display:flex;justify-content:flex-end;gap:6px;margin-top:14px}
.layers label{display:block;padding:2px 0}.layers input{width:auto;margin-right:6px}
#empty{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;pointer-events:none}
#empty .card{pointer-events:auto;background:#fff;border:1px solid var(--line);border-radius:8px;padding:26px 30px;max-width:520px;text-align:left}
#empty h2{margin:0 0 6px;color:var(--navy)}#empty p{color:var(--mut)}#empty .opts{display:grid;gap:8px;margin-top:14px}
#empty .opts button{text-align:left;padding:10px 12px}#empty .opts b{display:block;color:var(--navy)}#empty .opts span{color:var(--mut);font-size:12px}
#busy{position:fixed;inset:0;background:rgba(255,255,255,.5);display:none;align-items:center;justify-content:center;z-index:10;font-weight:600;color:var(--navy)}
</style></head><body>
<div id="top">
 <div class="logo">p<span>water</span></div>
 <button onclick="newProject()">New</button>
 <button onclick="pickFile('dxf')">Import DXF</button>
 <button onclick="pickFile('plan')">Trace PDF / image</button>
 <button onclick="pickFile('inp')">Open EPANET .inp</button>
 <div class="name" id="pname"></div><span id="saved"></span>
 <div class="sp"></div>
 <button class="pri" id="bRun" onclick="run(false)" disabled>Run analysis</button>
 <button id="bAuto" onclick="run(true)" disabled title="Step up assumed pipe sizes until the checks pass">Auto-size pipes</button>
 <button id="bPdf" onclick="openOut('pdf')" disabled>Report PDF</button>
 <button id="bFolder" onclick="openOut('folder')" disabled>Folder</button>
 <button onclick="settings()">Settings</button>
</div>
<div id="main">
 <div id="left"><h4>Projects</h4><div id="plist"></div></div>
 <div id="center">
  <canvas id="cv"></canvas>
  <div id="tools">
   <button data-t="select" class="on" onclick="tool('select')" title="Select and drag (S)">Select</button>
   <button data-t="pipe" onclick="tool('pipe')" title="Draw pipes: click points, click a pipe to tee into it, Esc to stop (P)">Pipe</button>
   <button data-t="junction" onclick="tool('junction')" title="Add junction (J)">Junction</button>
   <button data-t="reservoir" onclick="tool('reservoir')">Reservoir</button>
   <button data-t="tank" onclick="tool('tank')">Tank</button>
   <button data-t="pump" onclick="tool('pump')" title="Click the suction node, then the delivery node">Pump</button>
   <button data-t="delete" onclick="tool('delete')" title="Click a node or pipe to delete (Del deletes the selection)">Delete</button>
   <div class="sep"></div>
   <button data-t="calibrate" onclick="tool('calibrate')" title="Set the plan scale: click two points a known distance apart">Set scale</button>
   <button onclick="fit()">Fit</button>
  </div>
  <div id="view">Colour <select id="colorBy" onchange="draw()"><option value="pressure">pressure</option><option value="velocity">velocity</option>
   <option value="diameter">diameter</option><option value="assumed">assumed values</option></select>
   <label><input type="checkbox" id="labels" checked onchange="draw()" style="width:auto"> labels</label>
   <span id="bdctl" style="display:none">plan <input type="range" id="bdop" min="0" max="1" step="0.05" value="0.6" oninput="bdOpacity(this.value)"></span>
  </div>
  <div id="legend"></div>
  <div id="hint"></div>
  <div id="empty"><div class="card"><h2>Start a water network</h2><p>Bring in a plan, then run EPANET. Any value the plan does not give is filled with a sensible default and flagged as assumed in the results and the report.</p>
   <div class="opts">
    <button onclick="pickFile('dxf')"><b>Import a CAD plan (DXF)</b><span>A site plan becomes a pipe network. A building plumbing plan is recognised: storeys from the floor plan titles, fixtures per floor.</span></button>
    <button onclick="pickFile('plan')"><b>Trace a PDF or image plan</b><span>The plan shows behind the drawing. Set its scale, then click along the pipes.</span></button>
    <button onclick="pickFile('inp')"><b>Open an EPANET .inp</b><span>Analyse an existing EPANET model with the same checks and report.</span></button>
    <button onclick="newProject('building')"><b>Building plumbing</b><span>2-, 3-, 4-storey or high-rise: fixtures per floor, risers, pumps, tanks, pressure zones, plumbing code checks.</span></button>
    <button onclick="newProject()"><b>Draw from scratch</b><span>An empty site network.</span></button>
   </div></div></div>
 </div>
 <div id="right"><div id="tabs"><div data-p="sel" class="on" onclick="tab('sel')">Selected</div><div data-p="proj" onclick="tab('proj')">Project</div><div data-p="res" onclick="tab('res')">Results</div></div>
  <div id="panel"></div></div>
</div>
<div id="modal"><div class="box" id="mbox"></div></div>
<div id="busy"><span id="busytxt">Working…</span></div>
<input type="file" id="file" style="display:none">
<script>
const TOKEN="__TOKEN__"; const FIX=__FIXTURES__;
const FSHORT={water_closet_tank:'WC',water_closet_flushometer:'WC-FV',urinal_flushometer:'UR-FV',urinal_tank:'UR',lavatory:'LAV',shower:'SH',bathtub:'BT',kitchen_sink:'KS',laundry_tub:'LT',clothes_washer:'CW',dishwasher:'DW',service_sink:'SS',drinking_fountain:'DF',hose_bibb:'HB',bidet:'BD'};
const SUPPLY={auto:'auto: as the DXF shows, else tap on the main (2–4 storeys) or zoned (high-rise)',direct:'direct from the water main (tap on the main line)',booster:'cistern + booster pump (upfeed)',roof_tank:'cistern + transfer pump + roof tank',zoned:'high-rise: roof tank, PRV zones, booster for top floors'};
const SUPPLY_RES={direct_boost:'direct from the main + cistern and booster for the upper floors'};
let openFloor=null;
let cur=null, sel=null, curTab='sel', curTool='select', view={cx:0,cy:0,s:1}, dirty=false, saveT=null, pipeStart=null, cal=[], bdImg=null, drag=null, hover=null;
const cv=document.getElementById('cv'), ctx=cv.getContext('2d');
const $=id=>document.getElementById(id);
async function api(path, body){
  const o={headers:{'X-Token':TOKEN,'Content-Type':'application/json'}};
  if(body!==undefined){o.method='POST';o.body=JSON.stringify(body)}
  const r=await fetch(path,o); const j=await r.json(); if(!r.ok||j.error) throw new Error(j.error||('HTTP '+r.status)); return j;
}
function busy(on,t){$('busy').style.display=on?'flex':'none'; if(t)$('busytxt').textContent=t}
function esc(s){return String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]))}
function fmt(v,d=2){return v===null||v===undefined||isNaN(v)?'–':Number(v).toFixed(d)}
let mgen=0;
function msg(title, html, buttons){
  const g=++mgen;
  $('mbox').innerHTML=`<h3>${title}</h3>${html}<div class="btns" id="mbtns"></div>`;
  const b=$('mbtns'); (buttons||[['OK',null,true]]).forEach(([t,fn,pri])=>{const x=document.createElement('button');x.textContent=t;if(pri)x.className='pri';
    x.onclick=async()=>{ if(fn){ const keep=await fn(); if(keep===false) return;} if(g===mgen) $('modal').style.display='none'};b.appendChild(x)});
  $('modal').style.display='flex';
}
function fail(e){busy(false);msg('Something went wrong',`<p>${esc(e.message||e)}</p>`)}

// ---------------- projects
async function loadList(){
  const j=await api('/api/projects'); window.SETTINGS=j.settings; window.WS=j.workspace;
  $('plist').innerHTML=j.projects.map(p=>`<div class="proj ${cur&&cur.path===p.path?'cur':''}" onclick='openProject(${JSON.stringify(p.path)})'>
   <span class="dot ${p.ok===true?'ok':p.ok===false?'bad':''}"></span>${esc(p.name)}<small>${p.nodes} nodes · ${p.pipes} pipes</small></div>`).join('')||'<p class="muted" style="padding:0 12px">No projects yet.</p>';
  return j;
}
async function openProject(path){ try{ await flush(); setCur(await api('/api/project?path='+encodeURIComponent(path)), true); loadList(); }catch(e){fail(e)} }
function setCur(v, refit){
  cur=v; sel=null; pipeStart=null;
  $('pname').textContent=cur?cur.project.name:''; $('empty').style.display=cur&&(cur.project.nodes.length||cur.project.backdrop)?'none':(cur?'none':'flex');
  ['bRun','bAuto','bFolder'].forEach(b=>$(b).disabled=!cur); $('bPdf').disabled=!(cur&&cur.pdf);
  const isB=!!(cur&&cur.project.building); $('bAuto').style.display=isB?'none':''; $('bRun').textContent=isB?'Design & run':'Run analysis';
  if(isB) $('empty').style.display='none';
  loadBackdrop(); if(refit) fit(); refresh();
  if(cur && cur.project.building && !cur.project.nodes.length) hint('Enter the storeys and fixtures under Project, then press Design & run: pwater draws the risers here.');
  else if(cur && !cur.project.nodes.length && !cur.project.backdrop) hint('Empty project: pick a tool above. Pipe draws junctions and pipes as you click.');
}
function refresh(){ draw(); panel(); }
function newProject(kind){
  msg('New project',`<div class="row"><label>Name</label><input id="npn" value="${kind==='building'?'Building':'Water network'}"></div>
   <div class="row"><label>Kind</label><select id="npk" onchange="$('npb').style.display=this.value==='building'?'':'none'"><option value="network">Site / subdivision network</option><option value="building" ${kind==='building'?'selected':''}>Building plumbing (cold water)</option></select></div>
   <div id="npb" style="display:${kind==='building'?'':'none'}"><div class="row"><label>Storeys</label><input id="nps" value="3"></div>
   <div class="row"><label>Fixture units</label><select id="npo"><option value="private">private (houses, apartments)</option><option value="public">public (offices, schools, malls)</option></select></div>
   <p class="muted">2-storey, 3-storey, 4-storey or high-rise (5 storeys or 15 m and up) is set from the storeys.</p></div>`,[['Cancel'],['Create',async()=>{
    try{ const k=$('npk').value; setCur(await api('/api/new',{name:$('npn').value,kind:k,storeys:+$('nps').value||2,occupancy:$('npo').value}), true); loadList(); tab('proj'); }catch(e){fail(e)} },true]]);
}
function markDirty(){ dirty=true; $('saved').textContent='editing…'; clearTimeout(saveT); saveT=setTimeout(flush,700); if(cur) cur.results=null; }
async function flush(){
  if(!cur||!dirty) return; dirty=false; clearTimeout(saveT);
  try{ const v=await api('/api/save',{path:cur.path,project:cur.project}); cur.preview=v.preview; cur.errors=v.errors; $('saved').textContent='saved'; panel(); }
  catch(e){ $('saved').textContent='not saved'; fail(e) }
}
async function run(auto){
  if(!cur) return; await flush();
  busy(true, auto?'Sizing pipes with EPANET…':'Running EPANET…');
  try{ const v=await api('/api/run',{path:cur.path,autosize:auto}); const keepSel=sel; const isB=!!v.project.building; setCur(v,isB); sel=keepSel; busy(false); tab('res'); loadList(); if(isB) hint('');
    if(auto) msg('Auto-size', v.autosize_log.length?`<p>${v.autosize_log.length} size step(s):</p><p class="muted">${esc(v.autosize_log.join('; '))}</p>`:'<p>No pipe needed a bigger size, or none could help (check the warnings).</p>');
  }catch(e){fail(e)}
}
async function openOut(k){ try{ if(k==='pdf') await api('/api/open',{path:cur.pdf}); else await api('/api/open',{path:cur.path.replace(/[\\/][^\\/]*$/,'')}); }catch(e){fail(e)} }
function settings(){
  const s=window.SETTINGS||{};
  msg('Settings',`<div class="row"><label>Projects folder</label><input id="sws" value="${esc(s.workspace||'')}"></div>
   <div class="row"><label>Prepared by</label><input id="spb" value="${esc(s.prepared_by||'')}"></div>
   <div class="row"><label>Checked by</label><input id="scb" value="${esc(s.checked_by||'')}"></div><p class="muted">Names appear on the report.</p>`,
   [['Cancel'],['Save',async()=>{ try{ await api('/api/settings',{workspace:$('sws').value,prepared_by:$('spb').value,checked_by:$('scb').value}); loadList(); }catch(e){fail(e)} },true]]);
}

// ---------------- import
let pickKind=null;
function pickFile(kind){
  pickKind=kind; const f=$('file');
  f.accept=kind==='dxf'?'.dxf':kind==='inp'?'.inp':'.pdf,.png,.jpg,.jpeg';
  f.value=''; f.click();
}
$('file').onchange=async e=>{
  const file=e.target.files[0]; if(!file) return;
  const data=await new Promise((res,rej)=>{const r=new FileReader();r.onload=()=>res(r.result);r.onerror=rej;r.readAsDataURL(file)});
  try{
    if(pickKind==='dxf'){
      busy(true,'Reading the DXF…'); const info=await api('/api/dxf-scan',{filename:file.name,data}); busy(false);
      const rows=info.layers.filter(l=>l.lines).map(l=>`<label><input type="checkbox" value="${esc(l.name)}" ${info.suggested.includes(l.name)?'checked':''}>${esc(l.name)} <span class="muted">(${l.lines} lines)</span></label>`).join('');
      const bi=info.building;
      const modeHtml=`<div class="row"><label>Read the plan as</label><select id="dmode" onchange="$('netopts').style.display=$('dkal').style.display=this.value==='network'?'':'none'">
         <option value="building" ${bi?'selected':''}>building plumbing plan</option><option value="network" ${bi?'':'selected'}>site / subdivision network</option></select></div>`+
        (bi?`<div class="ind" style="background:#e6f4f2;border-color:#bfe3de;color:#134e4a"><b>Recognised as a building: ${bi.storeys} storey(s), ${esc(bi.category)}.</b><br>${bi.notes.map(esc).join('<br>')}</div>`:'<p class="muted">No floor plan titles or fixtures found: read as a site network.</p>');
      msg('Import DXF',`${modeHtml}<div id="netopts" style="display:${bi?'none':''}"><p class="muted">Tick the layer(s) that hold the water pipes.</p><div class="layers" id="lyr">${rows}</div>
       <div class="row"><label>Drawing units</label><select id="dun"><option value="">from the file (${esc(info.units)})</option><option>mm</option><option>cm</option><option>m</option><option>ft</option><option>in</option></select></div>
       <div class="row"><label>Snap tolerance (m)</label><input id="dsn" value="0.25"></div>
</div><div><div class="row"><label>Project name</label><input id="dnm" value="${esc(file.name.replace(/\.dxf$/i,''))}"></div>
       <label class="muted" id="dkal" style="display:${bi?'none':''}"><input type="checkbox" id="dka" style="width:auto"> keep parts that do not connect to the main network</label></div>`,
       [['Cancel'],['Import',async()=>{
         const layers=[...document.querySelectorAll('#lyr input:checked')].map(x=>x.value);
         busy(true,'Building the network…');
         try{ setCur(await api('/api/dxf-import',{upload:info.upload,layers,units:$('dun').value,snap:$('dsn').value,name:$('dnm').value,keep_all:$('dka').checked,mode:$('dmode').value}),true); busy(false); loadList(); tab('proj');
           const n=cur.project.source.notes||[];
           if(cur.project.building) msg('Building plan imported',`<ul class="ass">${n.map(x=>'<li>'+esc(x)+'</li>').join('')}</ul><p class="muted">Check the storeys and fixtures under Project, then press Design &amp; run.</p>`);
           else msg('Network imported',`<p>${cur.project.nodes.length} nodes and ${cur.project.pipes.length} pipes.</p><ul class="ass">${n.map(x=>'<li>'+esc(x)+'</li>').join('')}</ul><p class="muted">Enter the population (or connections) under Project, check the source, then Run analysis.</p>`);
         }catch(e){fail(e)} },true]]);
    } else if(pickKind==='inp'){
      busy(true,'Reading the EPANET file…'); setCur(await api('/api/inp-import',{filename:file.name,data}),true); busy(false); loadList();
    } else {
      if(!cur){ const nm=file.name.replace(/\.[^.]+$/,''); cur=await api('/api/new',{name:nm}).catch(async e=>{ return await api('/api/new',{name:nm+' '+Date.now()%10000}) }); }
      let page=1;
      busy(true,'Loading the plan…'); setCur(await api('/api/backdrop',{path:cur.path,filename:file.name,data,page}),true); busy(false); loadList();
      tool('calibrate'); msg('Set the plan scale','<p>Click two points on the plan a known distance apart (a dimension line or scale bar), then type the real distance.</p><p class="muted">Then use Pipe to click along the water lines. Click on an existing pipe to make a tee.</p>');
    }
  }catch(err){fail(err)}
};

// ---------------- backdrop
function loadBackdrop(){
  bdImg=null; const b=cur&&cur.project.backdrop; $('bdctl').style.display=b?'':'none';
  if(!b) return; $('bdop').value=b.opacity??0.6;
  const dir=cur.path.replace(/[\\/][^\\/]*$/,''); const sep=cur.path.includes('\\')?'\\':'/';
  const img=new Image(); img.onload=()=>{bdImg=img; if(!cur.project.nodes.length) fit(); draw()}; img.src='/api/file?t='+TOKEN+'&path='+encodeURIComponent(dir+sep+b.file);
}
function bdOpacity(v){ if(cur&&cur.project.backdrop){cur.project.backdrop.opacity=+v; draw(); markDirty()} }

// ---------------- geometry
function W(){return cv.clientWidth} function H(){return cv.clientHeight}
function toS(x,y){return [(x-view.cx)*view.s+W()/2, H()/2-(y-view.cy)*view.s]}
function toW(px,py){return [(px-W()/2)/view.s+view.cx, (H()/2-py)/view.s+view.cy]}
function nodesById(){const m={}; for(const n of cur.project.nodes) m[n.id]=n; return m}
function linePts(q,N){N=N||nodesById(); return [[N[q.from].x,N[q.from].y],...(q.vertices||[]),[N[q.to].x,N[q.to].y]]}
function bounds(){
  const p=cur.project; let xs=[],ys=[];
  p.nodes.forEach(n=>{xs.push(n.x);ys.push(n.y)}); p.pipes.forEach(q=>(q.vertices||[]).forEach(v=>{xs.push(v[0]);ys.push(v[1])}));
  const b=p.backdrop; if(b&&(!xs.length||!p.nodes.length)){ xs.push(b.x0,b.x0+b.w*b.m_per_px); ys.push(b.y0,b.y0+b.h*b.m_per_px) }
  if(!xs.length) return [0,0,100,100]; return [Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys)];
}
function fit(){ if(!cur) return; resize(); const [a,b,c,d]=bounds(); view.cx=(a+c)/2; view.cy=(b+d)/2; view.s=Math.min((W()-80)/Math.max(c-a,1),(H()-120)/Math.max(d-b,1)); draw() }
function resize(){ const r=window.devicePixelRatio||1; cv.width=cv.clientWidth*r; cv.height=cv.clientHeight*r; ctx.setTransform(r,0,0,r,0,0) }
function segDist(p,a,b){const dx=b[0]-a[0],dy=b[1]-a[1],L=dx*dx+dy*dy; let t=L?((p[0]-a[0])*dx+(p[1]-a[1])*dy)/L:0; t=Math.max(0,Math.min(1,t)); return [Math.hypot(a[0]+t*dx-p[0],a[1]+t*dy-p[1]),t]}
function hit(px,py){
  if(!cur) return null; const N=nodesById(); let best=null, bd=9;
  for(const n of cur.project.nodes){const [x,y]=toS(n.x,n.y); const d=Math.hypot(x-px,y-py); if(d<bd){bd=d;best={kind:'node',id:n.id}}}
  if(best) return best; bd=6;
  for(const q of [...cur.project.pipes,...cur.project.pumps]){ const pts=linePts(q,N).map(p=>toS(p[0],p[1]));
    for(let i=0;i<pts.length-1;i++){ const [d,t]=segDist([px,py],pts[i],pts[i+1]); if(d<bd){bd=d;best={kind:cur.project.pumps.includes(q)?'pump':'pipe',id:q.id,seg:i,t}} } }
  return best;
}
function nextId(prefix){ const ids=new Set([...cur.project.nodes,...cur.project.pipes,...cur.project.pumps].map(x=>x.id)); let i=1; while(ids.has(prefix+i)) i++; return prefix+i }
function addNode(x,y,type){ const n={id:nextId(type==='reservoir'?'R':type==='tank'?'T':'J'),type,x:+x.toFixed(3),y:+y.toFixed(3)};
  if(type==='junction'){n.elevation=null;n.demand_lps=null} if(type==='reservoir'){n.head=null} if(type==='tank'){n.elevation=null;n.staging_m=null}
  cur.project.nodes.push(n); return n }
function addPipe(a,b){ if(a===b) return null; if(cur.project.pipes.some(q=>(q.from===a&&q.to===b)||(q.from===b&&q.to===a))) return null;
  const q={id:nextId('P'),from:a,to:b,vertices:[],length:null,diameter_mm:null,roughness:null}; cur.project.pipes.push(q); return q }
function splitPipe(h){
  const q=cur.project.pipes.find(x=>x.id===h.id); const N=nodesById(); const pts=linePts(q,N);
  const a=pts[h.seg], b=pts[h.seg+1]; const x=a[0]+h.t*(b[0]-a[0]), y=a[1]+h.t*(b[1]-a[1]);
  const n=addNode(x,y,'junction'); const v=q.vertices||[];
  const before=v.slice(0,h.seg), after=v.slice(h.seg);
  const q2={...q,id:nextId('P'),from:n.id,to:q.to,vertices:after,length:null}; q.to=n.id; q.vertices=before; if(q.length!==null) q.length=null;
  cur.project.pipes.push(q2); return n;
}
function delNode(id){ const p=cur.project; p.nodes=p.nodes.filter(n=>n.id!==id); p.pipes=p.pipes.filter(q=>q.from!==id&&q.to!==id); p.pumps=p.pumps.filter(q=>q.from!==id&&q.to!==id) }

// ---------------- drawing
const C={ok:'#15803d',low:'#ea580c',neg:'#b91c1c',high:'#7c3aed',navy:'#14233c',amber:'#d97706',teal:'#1f7a74',grey:'#94a3b8'};
function resIndex(){ const r=cur&&cur.results; if(!r) return null; const n={},p={}; r.nodes.forEach(x=>n[x.id]=x); r.pipes.forEach(x=>p[x.id]=x); return {n,p} }
function pColor(x,cr){ if(!x||x.p_min===undefined) return '#475569'; if(x.p_min<0) return C.neg; if(x.p_min<cr.min_pressure_m) return C.low; if(x.p_max>cr.max_pressure_m) return C.high; return C.ok }
function draw(){
  resize(); ctx.clearRect(0,0,W(),H()); if(!cur){legend();return}
  const p=cur.project, N=nodesById(), R=resIndex(), mode=$('colorBy').value, cr=p.criteria, lab=$('labels').checked;
  const b=p.backdrop;
  if(b&&bdImg){ const [x,y]=toS(b.x0,b.y0+b.h*b.m_per_px); ctx.globalAlpha=b.opacity??0.6; ctx.drawImage(bdImg,x,y,b.w*b.m_per_px*view.s,b.h*b.m_per_px*view.s); ctx.globalAlpha=1 }
  const pv=cur.preview||{}; const rp=pv.resolved_pipes||{};
  const dmax=Math.max(50,...p.pipes.map(q=>(q.diameter_mm??(rp[q.id]||{}).diameter_mm)||50));
  for(const q of p.pipes){
    const pts=linePts(q,N).map(v=>toS(v[0],v[1])); const d=q.diameter_mm??(rp[q.id]||{}).diameter_mm??100;
    let col=C.navy; const rr=R&&R.p[q.id];
    if(mode==='velocity'&&rr) col=rr.issues.length?C.neg:rr.velocity<cr.min_velocity_mps?C.grey:C.teal;
    else if(mode==='pressure'&&rr) col=rr.issues.length?C.neg:C.navy;
    else if(mode==='diameter') col=q.diameter_mm==null?C.amber:(q.sized?C.teal:C.navy);
    else if(mode==='assumed') col=(q.diameter_mm==null||q.roughness==null)?C.amber:C.navy;
    if(q.status==='closed') col=C.grey;
    ctx.strokeStyle=col; ctx.lineWidth=1.2+3*d/dmax; ctx.lineCap='round'; ctx.lineJoin='round';
    if(sel&&sel.kind==='pipe'&&sel.id===q.id){ctx.save();ctx.strokeStyle='rgba(42,157,143,.35)';ctx.lineWidth+=8;stroke(pts);ctx.restore()}
    stroke(pts);
    if(lab&&view.s*avgLen(q,N)>40){ const m=mid(pts); ctx.fillStyle=col; ctx.font='10.5px Segoe UI,sans-serif';
      let t=q.id; if(mode==='diameter'||mode==='assumed') t=`${fmt(d,0)}`; else if(rr&&mode==='velocity') t=`${fmt(rr.velocity)} m/s`; else if(rr) t=`${fmt(rr.flow_lps,2)} L/s`;
      ctx.fillText(t,m[0]+4,m[1]-4) }
  }
  for(const q of (p.valves||[])){ const a=toS(N[q.from].x,N[q.from].y), c=toS(N[q.to].x,N[q.to].y); ctx.strokeStyle='#7c3aed'; ctx.lineWidth=2.5; stroke([a,c]);
    const m=[(a[0]+c[0])/2,(a[1]+c[1])/2]; ctx.fillStyle='#7c3aed'; ctx.beginPath(); ctx.moveTo(m[0]-7,m[1]-5); ctx.lineTo(m[0]+7,m[1]+5); ctx.lineTo(m[0]+7,m[1]-5); ctx.lineTo(m[0]-7,m[1]+5); ctx.closePath(); ctx.fill();
    if(lab){ ctx.font='10px Segoe UI'; ctx.fillText(q.id+' '+q.setting_m+' m',m[0]+9,m[1]-6) } }
  for(const q of p.pumps){ const a=toS(N[q.from].x,N[q.from].y), c=toS(N[q.to].x,N[q.to].y); ctx.strokeStyle='#be185d'; ctx.lineWidth=2.5; ctx.setLineDash([5,3]); stroke([a,c]); ctx.setLineDash([]);
    const m=[(a[0]+c[0])/2,(a[1]+c[1])/2]; ctx.fillStyle='#be185d'; ctx.beginPath(); ctx.arc(m[0],m[1],7,0,7); ctx.fill(); ctx.fillStyle='#fff'; ctx.font='bold 9px sans-serif'; ctx.fillText('P',m[0]-3,m[1]+3) }
  for(const n of p.nodes){
    const [x,y]=toS(n.x,n.y); const issel=sel&&sel.kind==='node'&&sel.id===n.id;
    if(issel){ctx.fillStyle='rgba(42,157,143,.3)';ctx.beginPath();ctx.arc(x,y,11,0,7);ctx.fill()}
    if(n.type==='reservoir'){ ctx.fillStyle='#2563eb'; ctx.fillRect(x-6,y-6,12,12); ctx.strokeStyle='#fff'; ctx.strokeRect(x-6,y-6,12,12) }
    else if(n.type==='tank'){ ctx.fillStyle='#0891b2'; ctx.fillRect(x-7,y-5,14,10); ctx.strokeStyle='#fff'; ctx.strokeRect(x-7,y-5,14,10) }
    else { let col='#475569'; const rn=R&&R.n[n.id];
      if(mode==='pressure'&&rn) col=(rn.p_req===null)?(rn.p_min<0?C.neg:C.grey):pColor(rn,{...cr,min_pressure_m:rn.p_req??cr.min_pressure_m}); else if(mode==='assumed') col=(n.elevation==null||n.demand_lps==null)?C.amber:'#475569';
      ctx.fillStyle=col; ctx.beginPath(); ctx.arc(x,y,4.2,0,7); ctx.fill(); ctx.strokeStyle='#fff'; ctx.lineWidth=1; ctx.stroke() }
    if(lab&&!(p.building&&n.type==='junction'&&!n.label&&!n.id.startsWith('F'))){ ctx.fillStyle='#1e293b'; ctx.font='10.5px Segoe UI,sans-serif'; let t=n.label||(p.building&&n.id.startsWith('F')?'':n.id); const rn=R&&R.n[n.id];
      if(rn&&rn.p_min!==undefined&&mode==='pressure') t+=` ${fmt(rn.p_min,1)} m`; ctx.fillText(t,x+7,y+12) }
  }
  if(pipeStart&&hover&&N[pipeStart]){ const a=toS(N[pipeStart].x,N[pipeStart].y); ctx.strokeStyle='rgba(31,122,116,.7)'; ctx.setLineDash([4,4]); ctx.lineWidth=1.5; stroke([a,[hover.px,hover.py]]); ctx.setLineDash([]) }
  if(curTool==='calibrate'&&cal.length){ ctx.fillStyle=C.neg; cal.forEach(c=>{const [x,y]=toS(c[0],c[1]); ctx.beginPath(); ctx.arc(x,y,4,0,7); ctx.fill()});
    if(cal.length===1&&hover){ const [x,y]=toS(cal[0][0],cal[0][1]); ctx.strokeStyle=C.neg; stroke([[x,y],[hover.px,hover.py]]) } }
  scaleBar(); legend();
}
function stroke(pts){ctx.beginPath();pts.forEach((p,i)=>i?ctx.lineTo(p[0],p[1]):ctx.moveTo(p[0],p[1]));ctx.stroke()}
function mid(pts){ let L=0; for(let i=0;i<pts.length-1;i++) L+=Math.hypot(pts[i+1][0]-pts[i][0],pts[i+1][1]-pts[i][1]); let h=L/2;
  for(let i=0;i<pts.length-1;i++){const s=Math.hypot(pts[i+1][0]-pts[i][0],pts[i+1][1]-pts[i][1]); if(h<=s&&s>0){const t=h/s; return [pts[i][0]+t*(pts[i+1][0]-pts[i][0]),pts[i][1]+t*(pts[i+1][1]-pts[i][1])]} h-=s} return pts[0] }
function avgLen(q,N){const p=linePts(q,N); let L=0; for(let i=0;i<p.length-1;i++) L+=Math.hypot(p[i+1][0]-p[i][0],p[i+1][1]-p[i][1]); return L}
function scaleBar(){ const target=120/view.s; const pw=Math.pow(10,Math.floor(Math.log10(target))); let v=pw; for(const m of [1,2,5]) if(pw*m<=target) v=pw*m;
  const x=W()-30-v*view.s, y=H()-50; ctx.strokeStyle=C.navy; ctx.lineWidth=2; stroke([[x,y],[x+v*view.s,y]]); ctx.fillStyle=C.navy; ctx.font='11px Segoe UI'; ctx.fillText(v+' m',x,y-5) }
function legend(){
  const m=$('colorBy').value, el=$('legend'); if(!cur){el.style.display='none';return} el.style.display='';
  const cr=cur.project.criteria;
  if(m==='pressure') el.innerHTML=cur.results?`Pressure<i style="background:${C.ok}"></i>ok<i style="background:${C.low}"></i>&lt; ${cr.min_pressure_m} m<i style="background:${C.neg}"></i>negative<i style="background:${C.high}"></i>&gt; ${cr.max_pressure_m} m`:'<span class="muted">Run the analysis to colour by pressure</span>';
  else if(m==='velocity') el.innerHTML=cur.results?`Pipes<i style="background:${C.teal}"></i>ok<i style="background:${C.grey}"></i>slow<i style="background:${C.neg}"></i>outside criteria`:'<span class="muted">Run the analysis first</span>';
  else el.innerHTML=`<i style="background:${C.navy}"></i>given<i style="background:${C.amber}"></i>assumed`+(m==='diameter'?`<i style="background:${C.teal}"></i>sized by pwater`:'');
}
function hint(t){ $('hint').textContent=t; $('hint').style.display=t?'':'none' }

// ---------------- interaction
const HINTS={select:'Click a node or pipe to edit it. Drag a node to move it. Drag empty space to pan, wheel to zoom.',
 pipe:'Click to start a pipe, click again to end it (on a node, a pipe for a tee, or empty space for a new junction). Esc stops.',
 junction:'Click to add a junction. Click on a pipe to tee into it.',reservoir:'Click an existing node to make it a reservoir, or empty space to add one.',
 tank:'Click an existing node to make it a tank, or empty space to add one.',pump:'Click the suction node, then the delivery node.',
 delete:'Click a node or pipe to delete it.',calibrate:'Click two points a known distance apart on the plan.'};
function tool(t){ curTool=t; pipeStart=null; cal=[]; document.querySelectorAll('#tools button[data-t]').forEach(b=>b.classList.toggle('on',b.dataset.t===t)); hint(HINTS[t]||''); draw() }
let down=null;
cv.addEventListener('mousedown',e=>{ if(!cur) return; const r=cv.getBoundingClientRect(); const px=e.clientX-r.left, py=e.clientY-r.top;
  down={px,py,cx:view.cx,cy:view.cy,moved:false,btn:e.button};
  if(curTool==='select'&&e.button===0){ const h=hit(px,py); if(h&&h.kind==='node'){ drag=h.id } } });
window.addEventListener('mousemove',e=>{ if(!cur) return; const r=cv.getBoundingClientRect(); const px=e.clientX-r.left, py=e.clientY-r.top; hover={px,py};
  if(down){ const dx=px-down.px, dy=py-down.py; if(Math.hypot(dx,dy)>3) down.moved=true;
    if(drag&&down.moved){ const n=nodesById()[drag]; const [x,y]=toW(px,py); n.x=+x.toFixed(3); n.y=+y.toFixed(3); }
    else if(down.moved){ view.cx=down.cx-dx/view.s; view.cy=down.cy+dy/view.s } draw(); }
  else if(pipeStart||curTool==='calibrate') draw(); });
window.addEventListener('mouseup',e=>{ if(!cur||!down) return; const r=cv.getBoundingClientRect(); const px=e.clientX-r.left, py=e.clientY-r.top;
  const wasDrag=drag&&down.moved, moved=down.moved, btn=down.btn; down=null; if(drag){ drag=null; if(wasDrag){ markDirty(); return } }
  if(moved||e.target!==cv) return; if(btn===2){ pipeStart=null; draw(); return } click(px,py) });
cv.addEventListener('contextmenu',e=>e.preventDefault());
cv.addEventListener('wheel',e=>{ e.preventDefault(); const r=cv.getBoundingClientRect(); const px=e.clientX-r.left, py=e.clientY-r.top; const [wx,wy]=toW(px,py);
  view.s*=Math.exp(-e.deltaY*0.0015); const [nx,ny]=toW(px,py); view.cx+=wx-nx; view.cy+=wy-ny; draw() },{passive:false});
function nodeAt(px,py,create){ const h=hit(px,py); if(h&&h.kind==='node') return h.id; if(h&&h.kind==='pipe') return splitPipe(h).id; if(!create) return null; const [x,y]=toW(px,py); return addNode(x,y,'junction').id }
function click(px,py){
  const h=hit(px,py);
  if(curTool==='select'){ sel=h; tab('sel'); draw(); return }
  if(curTool==='delete'){ if(!h) return; if(h.kind==='node') delNode(h.id); else if(h.kind==='pipe') cur.project.pipes=cur.project.pipes.filter(q=>q.id!==h.id); else cur.project.pumps=cur.project.pumps.filter(q=>q.id!==h.id); sel=null; markDirty(); refresh(); return }
  if(curTool==='junction'){ const id=nodeAt(px,py,true); sel={kind:'node',id}; markDirty(); refresh(); return }
  if(curTool==='reservoir'||curTool==='tank'){ let id; if(h&&h.kind==='node'){ id=h.id; const n=nodesById()[id]; setType(n,curTool) } else { const [x,y]=toW(px,py); id=addNode(x,y,curTool).id }
    sel={kind:'node',id}; tool('select'); tab('sel'); markDirty(); refresh(); return }
  if(curTool==='pipe'){ const id=nodeAt(px,py,true); if(pipeStart&&pipeStart!==id){ const q=addPipe(pipeStart,id); if(q) sel={kind:'pipe',id:q.id} } pipeStart=id; markDirty(); refresh(); return }
  if(curTool==='pump'){ const id=nodeAt(px,py,false); if(!id) return; if(!pipeStart){ pipeStart=id; draw(); return }
    if(id!==pipeStart){ const q={id:nextId('PU'),from:pipeStart,to:id,head_m:30,flow_lps:5}; cur.project.pumps.push(q); sel={kind:'pump',id:q.id} } pipeStart=null; tool('select'); markDirty(); refresh(); return }
  if(curTool==='calibrate'){ cal.push(toW(px,py)); draw(); if(cal.length===2){ const dpx=Math.hypot(cal[1][0]-cal[0][0],cal[1][1]-cal[0][1]);
    msg('Set the plan scale',`<p>Measured on screen: ${fmt(dpx)} m at the current scale.</p><div class="row"><label>Real distance (m)</label><input id="cald" value=""></div><p class="muted">Every node already drawn moves with the plan.</p>`,
     [['Cancel',()=>{cal=[];draw()}],['Apply',()=>{ const real=parseFloat($('cald').value); if(!(real>0)) return false; applyScale(real/dpx); cal=[]; tool('pipe'); return true },true]]) } return }
}
function setType(n,t){ n.type=t; if(t==='reservoir'){ if(!('head' in n)) n.head=null; delete n.demand_lps } else if(t==='tank'){ if(!('staging_m' in n)) n.staging_m=null; delete n.demand_lps } else { if(!('demand_lps' in n)) n.demand_lps=null } }
function applyScale(k){
  const b=cur.project.backdrop; const ox=b?b.x0:0, oy=b?b.y0:0;
  if(b){ b.m_per_px*=k; b.calibrated=true }
  cur.project.nodes.forEach(n=>{n.x=+(ox+(n.x-ox)*k).toFixed(3); n.y=+(oy+(n.y-oy)*k).toFixed(3)});
  cur.project.pipes.forEach(q=>{q.vertices=(q.vertices||[]).map(v=>[ox+(v[0]-ox)*k,oy+(v[1]-oy)*k]); });
  view.s/=k; view.cx=ox+(view.cx-ox)*k; view.cy=oy+(view.cy-oy)*k; markDirty(); draw();
}
window.addEventListener('keydown',e=>{ if(e.target.tagName==='INPUT'||e.target.tagName==='SELECT') return;
  if(e.key==='Escape'){ pipeStart=null; cal=[]; draw() }
  if((e.key==='Delete'||e.key==='Backspace')&&sel&&cur){ if(sel.kind==='node') delNode(sel.id); else if(sel.kind==='pipe') cur.project.pipes=cur.project.pipes.filter(q=>q.id!==sel.id); else cur.project.pumps=cur.project.pumps.filter(q=>q.id!==sel.id); sel=null; markDirty(); refresh() }
  const k={s:'select',p:'pipe',j:'junction'}[e.key.toLowerCase()]; if(k&&!e.ctrlKey) tool(k); if(e.key==='f') fit() });
window.addEventListener('resize',draw);

// ---------------- panels
function tab(t){ curTab=t; document.querySelectorAll('#tabs div').forEach(d=>d.classList.toggle('on',d.dataset.p===t)); panel() }
function field(label,obj,key,opts={}){
  const v=obj[key]; const ph=opts.ph!==undefined&&opts.ph!==null?`assumed: ${opts.ph}`:(opts.phText||'');
  const id='f'+Math.random().toString(36).slice(2,8); window._f=window._f||{}; window._f[id]=[obj,key,opts];
  if(opts.options) return `<div class="row"><label>${label}</label><select onchange="setF('${id}',this.value)">${opts.options.map(o=>`<option value="${esc(o[0])}" ${String(v??'')===String(o[0])?'selected':''}>${esc(o[1])}</option>`).join('')}</select></div>`;
  return `<div class="row"><label>${label}${v==null&&opts.assumable?'<span class="badge">assumed</span>':''}</label><input value="${v==null?'':esc(v)}" placeholder="${esc(ph)}" onchange="setF('${id}',this.value)"></div>`;
}
function setF(id,raw){
  if(!window._f||!window._f[id]) return; const [obj,key,opts]=window._f[id]; let v=raw;
  if(opts.num){ v=raw.trim()===''?(opts.nullable===false?obj[key]:null):parseFloat(raw); if(v!==null&&isNaN(v)) v=obj[key] }
  if(opts.list) v=raw.split(/[ ,;]+/).filter(Boolean);
  if(opts.options&&v==='') v=null;
  if(key==='type'){ setType(obj,v) } else obj[key]=v;
  if(opts.clear) obj[opts.clear]=null;
  if(key==='name') $('pname').textContent=v;
  markDirty(); draw(); if(opts.repaint) panel();
}
function panel(){
  const el=$('panel'); window._f={};
  if(!cur){ el.innerHTML='<p class="muted">Open or create a project.</p>'; return }
  if(curTab==='sel') el.innerHTML=selPanel(); else if(curTab==='proj') el.innerHTML=projPanel(); else el.innerHTML=resPanel();
}
function selPanel(){
  const p=cur.project, pv=cur.preview||{}, rn=pv.resolved_nodes||{}, rp=pv.resolved_pipes||{}, R=resIndex();
  let h='';
  if(cur.errors&&cur.errors.length) h+=cur.errors.map(e=>`<div class="warn">${esc(e)}</div>`).join('');
  if(!sel){ return h+`<p class="muted">Click a node or pipe on the plan to see and edit its values.</p><p class="muted">An empty box means the value is not given: pwater uses the default shown in orange and lists it as an assumption.</p>
   <div class="kv"><span>Nodes</span><b>${p.nodes.length}</b><span>Pipes</span><b>${p.pipes.length}</b><span>Total length</span><b>${pv.totals?fmt(pv.totals.length_m,0)+' m':'–'}</b><span>Assumed values</span><b>${pv.totals?pv.totals.assumed_values:'–'}</b></div>` }
  if(sel.kind==='node'){ const n=p.nodes.find(x=>x.id===sel.id); if(!n){sel=null;return selPanel()} const r=rn[n.id]||{}, res=R&&R.n[n.id];
    h+=`<div class="sec">Node ${esc(n.id)}</div>`+field('Type',n,'type',{options:[['junction','Junction'],['reservoir','Reservoir (fixed head)'],['tank','Tank']],repaint:true});
    h+=`<div class="kv muted" style="margin:4px 0"><span>x, y (m)</span><span>${fmt(n.x,1)}, ${fmt(n.y,1)}</span></div>`;
    if(n.type==='junction'){ h+=field('Ground elevation (m)',n,'elevation',{num:true,assumable:true,ph:fmt(r.elevation,2)})+field('Avg-day demand (L/s)',n,'demand_lps',{num:true,assumable:true,ph:fmt(r.demand_lps,4)}) }
    if(n.type==='reservoir') h+=field('Total head (m)',n,'head',{num:true,assumable:true,ph:fmt(r.head,2)})+'<p class="muted">Hydraulic grade at the source: water level, or main pressure + ground level at a connection.</p>';
    if(n.type==='tank') h+=field('Ground elevation (m)',n,'elevation',{num:true,assumable:true,ph:fmt(r.elevation,2)})+field('Floor height above ground (m)',n,'staging_m',{num:true,assumable:true,ph:fmt(r.staging_m,1)})+
      field('Diameter (m)',n,'diameter',{num:true,assumable:true,ph:fmt(r.diameter,1)})+field('Start level (m)',n,'init_level',{num:true,assumable:true,ph:fmt(r.init_level,1)})+
      field('Min level (m)',n,'min_level',{num:true,assumable:true,ph:fmt(r.min_level,1)})+field('Max level (m)',n,'max_level',{num:true,assumable:true,ph:fmt(r.max_level,1)});
    if(res&&res.p_min!==undefined) h+=`<div class="sec">Result</div><div class="kv"><span>Pressure, peak hour (lowest)</span><b>${fmt(res.p_min)} m</b><span>Pressure, night (highest)</span><b>${fmt(res.p_max)} m</b><span>Peak demand</span><b>${fmt(res.peak_demand_lps,4)} L/s</b><span>Status</span><b>${res.issues.length?'<span class="badge r">'+esc(res.issues.join(', '))+'</span>':'<span class="badge g">ok</span>'}</b></div>`;
  } else if(sel.kind==='pipe'){ const q=p.pipes.find(x=>x.id===sel.id); if(!q){sel=null;return selPanel()} const r=rp[q.id]||{}, res=R&&R.p[q.id];
    h+=`<div class="sec">Pipe ${esc(q.id)} <span class="muted">${esc(q.from)} → ${esc(q.to)}</span></div>`;
    h+=field('Length (m)',q,'length',{num:true,phText:r.length!=null?`from plan: ${fmt(r.length,1)}`:''});
    h+=field('Diameter (mm)',q,'diameter_mm',{num:true,assumable:true,ph:fmt(r.diameter_mm,0)});
    if(q.sized) h+='<p><span class="badge t">sized by pwater</span> <span class="muted">clear the box to go back to the default</span></p>';
    if(q.diameter_from) h+=`<p class="muted">From the drawing label "${esc(q.diameter_from)}"</p>`;
    h+=field('Hazen-Williams C',q,'roughness',{num:true,assumable:true,ph:fmt(r.roughness,0)});
    h+=field('Role (for the default size)',q,'role',{options:[['','auto ('+(r.role||'–')+')'],['main','main'],['branch','branch']]});
    h+=field('Status',q,'status',{options:[['','open'],['closed','closed']]});
    if(res) h+=`<div class="sec">Result (peak hour)</div><div class="kv"><span>Flow</span><b>${fmt(res.flow_lps,3)} L/s</b><span>Velocity</span><b>${fmt(res.velocity)} m/s</b><span>Head loss</span><b>${fmt(res.hl_km)} m/km</b><span>Status</span><b>${res.issues.length?'<span class="badge r">'+esc(res.issues.join(', '))+'</span>':res.notes.length?'<span class="badge">'+esc(res.notes.join(', '))+'</span>':'<span class="badge g">ok</span>'}</b></div>`;
  } else { const q=p.pumps.find(x=>x.id===sel.id); if(!q){sel=null;return selPanel()}
    h+=`<div class="sec">Pump ${esc(q.id)} <span class="muted">${esc(q.from)} → ${esc(q.to)}</span></div>`+field('Design flow (L/s)',q,'flow_lps',{num:true,nullable:false})+field('Design head (m)',q,'head_m',{num:true,nullable:false})+'<p class="muted">EPANET builds a pump curve through this one duty point.</p>';
  }
  return h;
}
function projPanel(){
  if(cur.project.building) return buildingPanel();
  const p=cur.project, d=p.demand, df=p.defaults, cr=p.criteria;
  let h=`<div class="sec">Project</div>`+field('Name',p,'name')+field('Location',p,'location');
  h+=`<div class="sec">Demand</div>`+field('Population served',d,'population',{num:true,phText:'or connections below'})+field('Service connections',d,'connections',{num:true})+
    field('Persons per connection',d,'persons_per_connection',{num:true,nullable:false})+field('Consumption (L/person/day)',d,'lpcd',{num:true,nullable:false})+
    field('Non-revenue water (%)',d,'nrw_percent',{num:true,nullable:false})+field('Peak hour factor',d,'peak_factor',{num:true,nullable:false})+
    field('Night (minimum hour) factor',d,'min_hour_factor',{num:true,nullable:false})+field('Maximum day factor',d,'max_day_factor',{num:true,nullable:false})+
    field('Spread demand',d,'distribute',{options:[['pipe_length','by pipe length served'],['equal','equally per junction']]})+
    field('Fire flow (L/s)',d,'fire_flow_lps',{num:true,nullable:false})+field('Fire flow at nodes',d,'fire_nodes',{list:true,phText:'e.g. J4, J12'});
  h+=`<div class="sec">Defaults for values not given</div>`+field('Ground elevation (m)',df,'elevation_m',{num:true,nullable:false})+'<p class="muted" style="margin:0 0 4px">Used only when no node has an elevation; otherwise missing ones are interpolated.</p>'+
    field('Main pipe diameter (mm)',df,'main_diameter_mm',{num:true,nullable:false})+field('Branch diameter (mm)',df,'branch_diameter_mm',{num:true,nullable:false})+
    field('Hazen-Williams C',df,'roughness_C',{num:true,nullable:false})+field('Pipe material (note)',df,'material')+
    field('Source head (m)',df,'source_head_m',{num:true,nullable:false})+field('Tank floor above ground (m)',df,'tank_staging_m',{num:true,nullable:false});
  h+=`<div class="sec">Criteria</div>`+field('Min pressure (m)',cr,'min_pressure_m',{num:true,nullable:false})+field('Max pressure (m)',cr,'max_pressure_m',{num:true,nullable:false})+
    field('Max velocity (m/s)',cr,'max_velocity_mps',{num:true,nullable:false})+field('Low velocity note (m/s)',cr,'min_velocity_mps',{num:true,nullable:false})+
    field('Max head loss (m/km)',cr,'max_headloss_m_per_km',{num:true,nullable:false})+field('Fire residual pressure (m)',cr,'fire_min_pressure_m',{num:true,nullable:false});
  h+=`<div class="sec">Analysis</div>`+field('Runs',p.analysis,'mode',{options:[['peak','peak hour + night'],['eps','peak, night + 24-hour (tanks)']]});
  if(p.source&&p.source.notes) h+=`<div class="sec">Imported from ${esc(p.source.file||'')}</div><ul class="ass muted">${p.source.notes.map(x=>'<li>'+esc(x)+'</li>').join('')}</ul>`;
  return h;
}
function resPanel(){
  if(cur.project.building) return bResPanel();
  const r=cur.results, pv=cur.preview||{};
  if(!r){ let h='<p class="muted">Not run yet (or changed since the last run). Press <b>Run analysis</b>.</p>';
    if(pv.assumptions&&pv.assumptions.length) h+=`<div class="sec">Values that will be assumed</div><ul class="ass">${pv.assumptions.map(a=>`<li>${esc(a.text)}${a.summary?` <span class="muted">(${esc(a.summary)})</span>`:''}</li>`).join('')}</ul>`;
    if(pv.error) h+=`<div class="warn">${esc(pv.error)}</div>`; return h }
  const s=r.summary;
  let h=`<div class="status ${s.all_ok?'ok':'bad'}">${s.all_ok?'All checks pass':`${s.failing_nodes} junction(s), ${s.failing_pipes} pipe(s)${s.failing_fire?', '+s.failing_fire+' fire check(s)':''} outside the criteria`}</div>`;
  if(s.assumed_values) h+=`<div class="ind"><b>Indicative:</b> ${s.assumed_values} value(s) are assumed (listed below). Replace them with real values before relying on the results.</div>`;
  h+=(r.warnings||[]).map(w=>`<div class="warn">${esc(w)}</div>`).join('');
  h+=`<div class="kv"><span>Average-day demand</span><b>${fmt(s.average_lps,3)} L/s</b><span>Peak-hour demand</span><b>${fmt(s.peak_lps,3)} L/s</b><span>Source grade</span><b>${fmt(s.source_hgl)} m</b>
   <span>Lowest pressure</span><b>${fmt(s.min_pressure)} m at ${esc(s.critical_node)}</b><span>Highest pressure</span><b>${fmt(s.max_pressure)} m</b><span>Highest velocity</span><b>${fmt(s.max_velocity)} m/s</b><span>Steepest head loss</span><b>${fmt(s.max_hl_km)} m/km</b></div>`;
  (r.fire||[]).forEach(f=>h+=`<p>Fire flow ${f.flow_lps} L/s at ${esc(f.node)}: residual ${fmt(f.residual_m)} m <span class="badge ${f.ok?'g':'r'}">${f.ok?'ok':'fails'}</span></p>`);
  if(r.assumptions.length) h+=`<div class="sec">Assumptions</div><ul class="ass">${r.assumptions.map(a=>`<li>${esc(a.text)}${a.summary?` <span class="muted">(${esc(a.summary)})</span>`:''}</li>`).join('')}</ul>`;
  h+=`<div class="sec">Junctions</div><table><tr><th>Node</th><th>Elev</th><th>Pmin</th><th>Pmax</th><th></th></tr>${r.nodes.filter(x=>x.type==='junction').map(x=>`<tr class="click" onclick="pick('node','${esc(x.id)}')"><td>${esc(x.id)}</td><td class="${x.assumed.includes('elevation')?'a':''}">${fmt(x.elevation,1)}</td><td class="${x.p_min<cur.project.criteria.min_pressure_m?'bad':''}">${fmt(x.p_min,1)}</td><td>${fmt(x.p_max,1)}</td><td>${x.issues.length?'<span class="badge r">'+esc(x.issues[0])+'</span>':''}</td></tr>`).join('')}</table>`;
  h+=`<div class="sec">Pipes</div><table><tr><th>Pipe</th><th>D</th><th>L/s</th><th>m/s</th><th>m/km</th></tr>${r.pipes.map(x=>`<tr class="click" onclick="pick('pipe','${esc(x.id)}')"><td>${esc(x.id)}</td><td class="${x.assumed.includes('diameter_mm')?'a':''}">${fmt(x.diameter_mm,0)}</td><td>${fmt(x.flow_lps,2)}</td><td class="${x.issues.includes('velocity high')?'bad':''}">${fmt(x.velocity)}</td><td class="${x.issues.includes('head loss high')?'bad':''}">${fmt(x.hl_km,1)}</td></tr>`).join('')}</table>`;
  h+=`<p class="muted">Engine: ${esc(r.engine)}. Orange cells are assumed values.</p>`;
  return h;
}
function fxSummary(fx){ const e=Object.entries(fx||{}).filter(([k,v])=>v); return e.length?e.map(([k,v])=>`${FSHORT[k]||k} ${v}`).join(' · '):'<span style="color:var(--amber)">no fixtures</span>' }
function floorWsfu(fx){ const k=cur.project.building.occupancy==='public'?1:0; const o=cur.project.building.fixture_wsfu||{}; let t=0; for(const [n,c] of Object.entries(fx||{})) if(c&&FIX[n]) t+=c*(o[n]??FIX[n].wsfu[k]); return t }
function bCategory(n,h){ return (n>=5||h>=15)?'high-rise':(n<=2?'2-storey':n+'-storey') }
function buildingPanel(){
  const p=cur.project, b=p.building, c=b.code||{};
  const n=b.storeys.length, h=(b.storeys[n-1].level_m??(n-1)*(b.floor_height_m||3))+(b.floor_height_m||3);
  let x=`<div class="sec">Project</div>`+field('Name',p,'name')+field('Location',p,'location');
  x+=`<div class="sec">Building</div><div class="kv"><span>Type</span><b>${bCategory(n,h)} (${n} storey${n>1?'s':''}, about ${fmt(h,1)} m)</b></div>`;
  x+=field('Supply system',b,'supply',{options:Object.entries(SUPPLY),repaint:true});
  if(b.supply==='direct'||(b.supply==='auto'&&bCategory(n,h)!=='high-rise')){
    if(b.street_pressure_m!=null) x+=`<div class="kv muted"><span>Main pressure in use</span><span>${fmt(b.street_pressure_m,1)} m (${fmt(b.street_pressure_m/0.70307,0)} psi)</span></div>`;
    x+=field('Main pressure at the tap (psi)',b,'street_pressure_psi',{num:true,assumable:b.street_pressure_m==null,ph:'20',clear:'street_pressure_m',repaint:true})+
       field('Meter + stop valve loss (m)',b,'meter_loss_m',{num:true,nullable:false})+
       field('Floors the main cannot reach',b,'direct_fallback',{options:[['booster','ground cistern + booster for those floors'],['none','no booster: report them as failing']]});
  }
  x+=field('Fixture units',b,'occupancy',{options:[['private','private (dwellings)'],['public','public (offices, schools)']],repaint:true})+
     field('Floor to floor (m)',b,'floor_height_m',{num:true,nullable:false,repaint:true});
  x+=`<div class="sec">Storeys and fixtures <span class="muted" style="text-transform:none;letter-spacing:0">click a floor to edit</span></div>
   <div style="display:flex;gap:6px;margin-bottom:6px"><button onclick="addFloor()">+ floor on top</button><button onclick="delFloor()" ${n<2?'disabled':''}>− top floor</button></div>`;
  for(let i=n-1;i>=0;i--){ const f=b.storeys[i];
    x+=`<div style="border:1px solid var(--line);border-radius:4px;margin:4px 0;${openFloor===i?'border-color:var(--teal)':''}">
     <div style="padding:6px 8px;cursor:pointer;display:flex;justify-content:space-between" onclick="openFloor=(openFloor===${i}?null:${i});panel()"><b>${esc(f.name)}</b><span class="muted">${fmt(floorWsfu(f.fixtures),0)} WSFU</span></div>
     <div class="muted" style="padding:0 8px 6px;font-size:11.5px">${fxSummary(f.fixtures)}</div>`;
    if(openFloor===i){ x+=`<div style="padding:4px 8px 8px">`+field('Name',f,'name',{repaint:true})+field('Floor level (m)',f,'level_m',{num:true,assumable:true,ph:fmt(i*(b.floor_height_m||3),2)})+
      field('Riser to farthest fixture (m)',f,'branch_length_m',{num:true,assumable:true,ph:fmt(b.branch_length_m??10,0)})+field('Occupants',f,'occupants',{num:true,phText:'estimated from fixtures'});
      f.fixtures=f.fixtures||{};
      for(const k of Object.keys(FIX)) x+=field(`${FIX[k].label} <span class="muted">${FSHORT[k]}</span>`,f.fixtures,k,{num:true,repaint:true});
      x+=`<div style="display:flex;gap:6px;margin-top:6px"><button onclick="copyFloor(${i},'up')">Copy fixtures to floors above</button><button onclick="copyFloor(${i},'all')">to all floors</button></div></div>` }
    x+=`</div>` }
  x+=`<div class="sec">Supply details</div>`+field('Fixture outlet above floor (m)',b,'outlet_height_m',{num:true,nullable:false})+field('Riser to farthest fixture (m)',b,'branch_length_m',{num:true,assumable:true,ph:'10'})+
    field('Fittings allowance (fraction)',b,'fittings_allowance',{num:true,nullable:false})+field('Hazen-Williams C',b,'roughness_C',{num:true,nullable:false})+field('Pipe material (note)',b,'material')+
    field('Cistern low water level (m)',b,'cistern_low_level_m',{num:true,nullable:false})+field('Roof tank floor above roof (m)',b,'tank_staging_m',{num:true,assumable:true,ph:'auto'})+
    field('Roof tank water depth (m)',b,'tank_depth_m',{num:true,nullable:false})+field('Consumption (L/person/day)',b,'lpcd',{num:true,nullable:false})+
    field('Occupants per floor',b,'occupants_per_floor',{num:true,phText:'estimated from fixtures'})+field('Transfer pump fill time (h)',b,'transfer_pump_hours',{num:true,nullable:false})+field('Pump efficiency',b,'pump_efficiency',{num:true,nullable:false});
  b.code=b.code||{};
  x+=`<div class="sec">Plumbing code values (RNPCP, UPC-based)</div>`+field('Min flowing pressure (kPa)',b.code,'min_pressure_kpa',{num:true,nullable:false})+
    field('Min at flushometers (kPa)',b.code,'min_pressure_flushometer_kpa',{num:true,nullable:false})+field('Max static, PRV above (kPa)',b.code,'max_static_kpa',{num:true,nullable:false})+
    field('Max velocity (m/s)',b.code,'max_velocity_mps',{num:true,nullable:false})+field('Storage (days)',b.code,'storage_days',{num:true,nullable:false});
  if(p.source&&p.source.notes&&p.source.notes.length) x+=`<div class="sec">Read from ${esc(p.source.file||'the plan')}</div><ul class="ass muted">${p.source.notes.map(t=>'<li>'+esc(t)+'</li>').join('')}</ul>`;
  x+=`<p class="muted">The risers, pumps and valves are drawn by pwater from these values each time you press Design &amp; run.</p>`;
  return x;
}
function addFloor(){ const b=cur.project.building; const n=b.storeys.length; const last=b.storeys[n-1];
  const m=n+1, sf=(m%100>=10&&m%100<=20)?'th':({1:'st',2:'nd',3:'rd'}[m%10]||'th'); b.storeys.push({name:m+sf+' floor',level_m:null,fixtures:{...(last.fixtures||{})},occupants:null}); markDirty(); panel() }
function delFloor(){ const b=cur.project.building; if(b.storeys.length>1){ b.storeys.pop(); markDirty(); panel() } }
function copyFloor(i,how){ const b=cur.project.building; const src=b.storeys[i].fixtures||{}; b.storeys.forEach((f,j)=>{ if(j!==i&&(how==='all'||j>i)) f.fixtures={...src} }); markDirty(); panel() }
function bResPanel(){
  const r=cur.results; if(!r||!r.building_design) return '<p class="muted">Press <b>Design &amp; run</b>: pwater draws the risers, sizes the pipes, pumps and tanks, runs EPANET and checks the plumbing code values.</p>';
  const d=r.building_design, s=r.summary, bc=r.building;
  let h=`<div class="status ${s.all_ok?'ok':'bad'}">${s.all_ok?'All plumbing checks pass':'Some checks fail: see below'}</div>`;
  if(r.assumptions.length) h+=`<div class="ind"><b>Preliminary:</b> ${r.assumptions.length} assumption(s), listed below.</div>`;
  h+=(r.warnings||[]).map(w=>`<div class="warn">${esc(w)}</div>`).join('');
  h+=`<div class="kv"><span>Building</span><b>${esc(d.category)}, ${d.storeys} storeys</b><span>Supply</span><b>${esc(d.supply_label)}</b>${d.main_pressure_m!=null?`<span>Main at the tap</span><b>${fmt(d.main_pressure_m,1)} m (${fmt(d.main_pressure_m/0.70307,0)} psi)</b>`:''}<span>Fixture units</span><b>${d.wsfu_total} WSFU${d.flushometer?' (flush valves)':''}</b>
   <span>Peak demand</span><b>${fmt(d.peak_lps)} L/s (${fmt(d.peak_lps/0.0630902,0)} gpm)</b><span>Daily demand</span><b>${fmt(d.daily_m3,1)} m³</b></div>`;
  if(d.main_needed_by_floor){ const have=d.main_pressure_m; h+=`<div class="sec">Main pressure needed per floor</div><table><tr><th>Floor</th><th>Needs</th><th>Fed by</th></tr>${Object.entries(d.main_needed_by_floor).map(([f,m])=>`<tr><td>${esc(f)}</td><td>${fmt(m,1)} m (${fmt(m/0.70307,0)} psi)</td><td>${(d.boost_floors||[]).includes(f)?'<span class="badge">booster</span>':'<span class="badge g">main</span>'}</td></tr>`).join('')}</table>` }
  h+=`<div class="sec">Zones</div>`+d.zones.map(z=>`<p style="margin:3px 0"><b>${esc(z.name)}</b> ${esc(z.floors.join(', '))} <span class="muted">← ${esc(z.fed_by)}${z.prv_setting_m?' set '+z.prv_setting_m+' m':''}</span></p>`).join('');
  if((d.pumps||[]).length||d.transfer_pump){ h+=`<div class="sec">Pumps</div>`+(d.pumps||[]).map(p=>`<p style="margin:3px 0"><b>${p.id}</b> booster: ${fmt(p.flow_lps)} L/s (${fmt(p.gpm,0)} gpm) at ${fmt(p.head_m,1)} m, about ${fmt(p.power_kw)} kW</p>`).join('');
    if(d.transfer_pump) h+=`<p style="margin:3px 0"><b>TP1</b> transfer: ${fmt(d.transfer_pump.flow_lps)} L/s at ${fmt(d.transfer_pump.head_m,1)} m, about ${fmt(d.transfer_pump.power_kw)} kW</p>` }
  if(d.tanks.length) h+=`<div class="sec">Tanks</div>`+d.tanks.map(t=>`<p style="margin:3px 0">${esc(t.role)}: <b>${fmt(t.volume_m3,1)} m³</b></p>`).join('');
  h+=`<div class="sec">Plumbing code checks</div><table><tr><th>Check</th><th>Provided</th><th></th></tr>${bc.rows.map(x=>`<tr title="${esc(x.required+' · '+x.ref)}"><td>${esc(x.item)}${x.verify?' <span class="badge">verify</span>':''}</td><td>${esc(x.provided)}</td><td>${x.ok?'<span class="badge g">OK</span>':'<span class="badge r">fails</span>'}</td></tr>`).join('')}</table>`;
  h+=`<div class="sec">Assumptions</div><ul class="ass">${r.assumptions.map(a=>`<li>${esc(a.text)}</li>`).join('')}</ul>`;
  h+=`<p class="muted">Hover a check for the requirement and its basis. Open the Report PDF for the full design.</p>`;
  return h;
}
function pick(kind,id){ sel={kind,id}; const n=kind==='node'?nodesById()[id]:null; if(n){view.cx=n.x;view.cy=n.y} tab('sel'); draw() }

setInterval(()=>api('/api/ping',{}).catch(()=>{}),10000); api('/api/ping',{}).catch(()=>{});
loadList().then(j=>{ if(j.projects.length) openProject(j.projects[0].path); else { setCur(null); $('empty').style.display='flex' } }).catch(fail);
hint(HINTS.select); tab('sel');
</script></body></html>
"""
