"""Shared dashboard renderer: spec dict -> self-contained HTML page (Chart.js 4.4)."""
import json, html

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
__OGTAGS__
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.0/chart.umd.min.js"></script>
<style>
:root{color-scheme:light;
 --page:#f6f7f9;--surface:#ffffff;--ink:#191919;--ink2:#666666;--grid:#e7e7e7;--axis:#c2c2c2;--ring:rgba(11,11,11,.10);
 --accent:#257de0;--good:#006c10;--bad:#c23435;
 --s1:#257de0;--s2:#f47230;--s3:#00b894;--s4:#f2a600;--s5:#ee7fac;--s6:#008a17;--s7:#6a4ce2;--s8:#ec4647;--muted:#b9bec7;}
:root[data-theme="dark"]{color-scheme:dark;
 --page:#0b0b0b;--surface:#191919;--ink:#efefef;--ink2:#9c9c9c;--grid:#303030;--axis:#474747;--ring:rgba(255,255,255,.10);
 --accent:#338ced;--good:#53c556;--bad:#eb6263;
 --s1:#338ced;--s2:#e76624;--s3:#00a888;--s4:#d28e05;--s5:#e24d8b;--s6:#0aac23;--s7:#9887ef;--s8:#eb6263;--muted:#4a4f57;}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;background:var(--page);color:var(--ink);line-height:1.45}
.wrap{max-width:1280px;margin:0 auto;padding:28px 24px 48px}
header{display:flex;justify-content:space-between;gap:24px;align-items:flex-start;flex-wrap:wrap;margin-bottom:20px}
.eyebrow{font-size:.72rem;letter-spacing:.12em;text-transform:uppercase;color:var(--accent);font-weight:700}
h1{font-size:1.85rem;font-weight:750;letter-spacing:-.01em;margin:4px 0 6px}
.lede{color:var(--ink2);max-width:760px}
.meta{font-size:.8rem;color:var(--ink2);text-align:right}
.meta a{color:var(--accent)}
.controls{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin:0 0 18px}
.controls label{font-size:.8rem;color:var(--ink2);font-weight:600}
select,button{font:inherit;font-size:.85rem;color:var(--ink);background:var(--surface);border:1px solid var(--ring);border-radius:8px;padding:7px 12px;cursor:pointer}
button:hover,select:hover{border-color:var(--axis)}
.seg{display:inline-flex;border:1px solid var(--ring);border-radius:8px;overflow:hidden;background:var(--surface)}
.seg button{border:0;border-radius:0;padding:7px 14px}
.seg button[aria-pressed="true"]{background:var(--accent);color:#fff}
.spacer{flex:1}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:14px;margin-bottom:18px}
.kpi{background:var(--surface);border:1px solid var(--ring);border-radius:12px;padding:16px 18px}
.kpi .l{font-size:.78rem;color:var(--ink2);font-weight:600}
.kpi .v{font-size:1.9rem;font-weight:750;margin-top:2px;letter-spacing:-.01em}
.kpi .n{font-size:.78rem;color:var(--ink2);margin-top:2px}
.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
.card{background:var(--surface);border:1px solid var(--ring);border-radius:12px;padding:16px 18px 14px;min-width:0}
.card.span2{grid-column:span 2}
.card h2{font-size:1rem;font-weight:700}
.card .sub{font-size:.82rem;color:var(--ink2);margin:2px 0 10px}
.card .head{display:flex;justify-content:space-between;gap:10px;align-items:flex-start}
.card .tbtn{font-size:.72rem;padding:4px 9px;white-space:nowrap}
.cv{position:relative;height:300px}
.card.tall .cv{height:420px}
.tbl{display:none;max-height:300px;overflow:auto}
.card.showtable .tbl{display:block}.card.showtable .cv{display:none}
table{border-collapse:collapse;width:100%;font-size:.82rem;font-variant-numeric:tabular-nums}
th,td{text-align:left;padding:6px 8px;border-bottom:1px solid var(--grid)}
th{color:var(--ink2);font-weight:600;position:sticky;top:0;background:var(--surface)}
td.num,th.num{text-align:right}
.static .tbl{display:block;max-height:420px}
section.notes{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:14px}
section.notes .card ul{padding-left:18px;margin-top:8px}
section.notes .card li{margin:6px 0;font-size:.9rem}
footer{margin-top:22px;font-size:.78rem;color:var(--ink2);display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px}
@media(max-width:860px){.grid,section.notes{grid-template-columns:1fr}.card.span2{grid-column:auto}.meta{text-align:left}}
</style>
</head>
<body>
<div class="wrap">
<header>
 <div>
  <div class="eyebrow">__EYEBROW__</div>
  <h1>__TITLE__</h1>
  <p class="lede">__LEDE__</p>
 </div>
 <div class="meta">Michael Gonella &middot; Data Analytics Portfolio<br>Data: __SOURCE__</div>
</header>
<div class="controls">
 __FILTER__
 <span class="spacer"></span>
 <div class="seg" role="group" aria-label="Theme"><button id="tLight" aria-pressed="true">Light</button><button id="tDark" aria-pressed="false">Dark</button></div>
</div>
<div class="kpis" id="kpis"></div>
<div class="grid" id="grid"></div>
<section class="notes">
 <div class="card"><h2>Key findings</h2><ul>__INSIGHTS__</ul></div>
 <div class="card"><h2>Data &amp; method</h2><ul>__METHOD__</ul></div>
</section>
<footer><span>Built with Python (pandas) and Chart.js &middot; hover any chart for values, or switch it to a table.</span><span>__FOOTNOTE__</span></footer>
</div>
<script>
const SPEC=__DATA__;
const SLOTS=['--s1','--s2','--s3','--s4','--s5','--s6','--s7','--s8'];
const css=v=>getComputedStyle(document.documentElement).getPropertyValue(v).trim();
const charts={};
function fmt(v,f){if(v===null||v===undefined||Number.isNaN(v))return '–';
 const a=Math.abs(v);
 const short=(x,p)=>a>=1e9?(x/1e9).toFixed(1)+'bn':a>=1e6?(x/1e6).toFixed(1)+'m':a>=1e4?(x/1e3).toFixed(0)+'k':x.toLocaleString('en-GB',{maximumFractionDigits:p});
 switch(f){case 'gbp':return '£'+short(v,0);case 'usd':return '$'+short(v,0);case 'eur':return '€'+short(v,0);
  case 'usdm':return '$'+v.toLocaleString('en-GB',{maximumFractionDigits:0})+'m';
  case 'pct':return v.toLocaleString('en-GB',{maximumFractionDigits:1})+'%';
  case 'dec1':return v.toLocaleString('en-GB',{minimumFractionDigits:1,maximumFractionDigits:1});
  case 'dec2':return v.toLocaleString('en-GB',{minimumFractionDigits:2,maximumFractionDigits:2});
  case 'gbpf':return '£'+Math.round(v).toLocaleString('en-GB');case 'usdf':return '$'+Math.round(v).toLocaleString('en-GB');case 'eurf':return '€'+Math.round(v).toLocaleString('en-GB');
  case 'int':return Math.round(v).toLocaleString('en-GB');
  case 'year':return String(v);
  default:return short(v,1);}}
function colorFor(c,i,s){if(s.color==='muted')return css('--muted');const k=(s.slot!==undefined?s.slot:i);return css(SLOTS[k%8]);}
function esc(s){return String(s).replace(/[&<>"]/g,m=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[m]));}
function tableHTML(c){
 if(c.type==='table'){let h='<table><thead><tr>'+c.columns.map((k,j)=>`<th class="${c.colfmt&&c.colfmt[j]&&c.colfmt[j]!=='text'?'num':''}">${esc(k)}</th>`).join('')+'</tr></thead><tbody>';
  c.rows.forEach(r=>{h+='<tr>'+r.map((v,j)=>{const f=c.colfmt?c.colfmt[j]:'text';return f&&f!=='text'?`<td class="num">${fmt(v,f)}</td>`:`<td>${esc(v)}</td>`}).join('')+'</tr>'});return h+'</tbody></table>';}
 if(c.type==='scatter'){let h=`<table><thead><tr><th>${esc(c.pointLabel||'Point')}</th><th class="num">${esc(c.xTitle||'x')}</th><th class="num">${esc(c.yTitle||'y')}</th></tr></thead><tbody>`;
  c.series.forEach(s=>s.points.forEach(p=>{h+=`<tr><td>${esc(p.label||s.name)}</td><td class="num">${fmt(p.x,c.xfmt)}</td><td class="num">${fmt(p.y,c.fmt)}</td></tr>`}));return h+'</tbody></table>';}
 let h='<table><thead><tr><th>'+esc(c.catTitle||'')+'</th>'+c.series.map(s=>`<th class="num">${esc(s.name)}</th>`).join('')+'</tr></thead><tbody>';
 c.labels.forEach((l,i)=>{h+=`<tr><td>${esc(l)}</td>`+c.series.map(s=>`<td class="num">${fmt(s.data[i],c.fmt)}</td>`).join('')+'</tr>'});return h+'</tbody></table>';}
function build(c,el){
 const grid=css('--grid'),ink2=css('--ink2'),axis=css('--axis'),surface=css('--surface');
 const horiz=c.type==='hbar', stacked=!!c.stacked, multi=(c.series||[]).length>1;
 let type=c.type==='hbar'||c.type==='bar'?'bar':c.type;
 const ds=(c.series||[]).map((s,i)=>{const col=colorFor(c,i,s);
  if(type==='scatter')return{label:s.name,data:s.points,backgroundColor:col+'cc',borderColor:surface,borderWidth:1,pointRadius:c.r||4.5,pointHoverRadius:7};
  if(type==='line')return{label:s.name,data:s.data,borderColor:col,backgroundColor:col,borderWidth:2,pointRadius:c.points===false?0:(c.labels.length>40?0:3),pointHoverRadius:5,tension:0,spanGaps:true,fill:false};
  return{label:s.name,data:s.data,backgroundColor:s.colors?s.colors.map(k=>k==='muted'?css('--muted'):css(SLOTS[k%8])):col,borderRadius:stacked?0:4,borderSkipped:horiz?'left':'bottom',borderColor:surface,borderWidth:stacked?{top:horiz?0:2,right:horiz?2:0}:0,maxBarThickness:c.thick||28,categoryPercentage:.78,barPercentage:multi&&!stacked?.92:.8};});
 const valAxis={grid:{color:grid,drawTicks:false},border:{display:false},ticks:{color:ink2,padding:6,precision:(c.fmt==='int'?0:undefined),callback:v=>fmt(v,c.fmt)},stacked,beginAtZero:c.zero!==false,title:{display:!!c.yTitle,text:c.yTitle||'',color:ink2}};
 if(c.yMax!==undefined)valAxis.max=c.yMax; if(c.yMin!==undefined)valAxis.min=c.yMin;
 const catAxis={grid:{display:false},border:{color:axis},ticks:{color:ink2,autoSkip:!horiz&&c.labels&&c.labels.length>14,maxRotation:0,font:{size:11}},stacked,title:{display:!!c.xTitle&&type!=='scatter',text:c.xTitle||'',color:ink2}};
 let scales=horiz?{x:valAxis,y:catAxis}:{x:catAxis,y:valAxis};
 if(type==='scatter'){scales={x:{type:'linear',grid:{color:grid},border:{display:false},ticks:{color:ink2,callback:v=>fmt(v,c.xfmt)},title:{display:true,text:c.xTitle,color:ink2},min:c.xMin,max:c.xMaxV},y:{grid:{color:grid},border:{display:false},ticks:{color:ink2,callback:v=>fmt(v,c.fmt)},title:{display:true,text:c.yTitle,color:ink2},min:c.yMin,max:c.yMax}};}
 if(c.type==='line'&&c.yMin!==undefined)scales.y.beginAtZero=false;
 const cfg={type,data:{labels:c.labels,datasets:ds},options:{indexAxis:horiz?'y':'x',maintainAspectRatio:false,animation:{duration:350},
  interaction:type==='line'?{mode:'index',intersect:false}:{mode:'nearest',intersect:type==='scatter'},
  plugins:{legend:{display:multi||!!c.legend,position:'top',align:'start',labels:{color:ink2,boxWidth:10,boxHeight:10,useBorderRadius:true,borderRadius:2,font:{size:12}}},
   tooltip:{backgroundColor:css('--ink'),titleColor:css('--surface'),bodyColor:css('--surface'),padding:10,cornerRadius:8,
    callbacks:{label:ctx=>{if(type==='scatter'){const p=ctx.raw;return (p.label?p.label+': ':'')+`${c.xTitle} ${fmt(p.x,c.xfmt)}, ${c.yTitle} ${fmt(p.y,c.fmt)}`;}
     return (multi?ctx.dataset.label+': ':'')+fmt(horiz?ctx.parsed.x:ctx.parsed.y,c.fmt)+(c.suffix||'');}}}},scales}};
 if(type==='line')cfg.options.plugins.tooltip.callbacks.title=items=>items[0].label;
 return new Chart(el,cfg);}
let current=SPEC.defaultView;
function render(){const v=SPEC.views[current];
 document.getElementById('kpis').innerHTML=v.kpis.map(k=>`<div class="kpi"><div class="l">${esc(k[0])}</div><div class="v">${esc(k[1])}</div><div class="n">${esc(k[2]||'')}</div></div>`).join('');
 Object.values(charts).forEach(ch=>ch.destroy());
 const g=document.getElementById('grid');g.innerHTML='';
 v.charts.forEach((c,i)=>{const d=document.createElement('div');d.className='card'+(c.span===2?' span2':'')+(c.tall?' tall':'')+(c.type==='table'?' static':'');
  d.innerHTML=`<div class="head"><div><h2>${esc(c.title)}</h2><div class="sub">${esc(c.sub||'')}</div></div>${c.type==='table'?'':'<button class="tbtn" aria-pressed="false">Table</button>'}</div>`+(c.type==='table'?'':'<div class="cv"><canvas role="img" aria-label="'+esc(c.title)+'"></canvas></div>')+`<div class="tbl">${tableHTML(c)}</div>`;
  g.appendChild(d);
  if(c.type==='hbar'&&c.labels.length>12)d.querySelector('.cv').style.height=Math.max(300,c.labels.length*19+60)+'px';
  if(c.type!=='table'){charts[i]=build(c,d.querySelector('canvas'));
   const b=d.querySelector('.tbtn');b.onclick=()=>{const on=d.classList.toggle('showtable');b.textContent=on?'Chart':'Table';b.setAttribute('aria-pressed',on)};}});}
function setTheme(t){document.documentElement.dataset.theme=t;document.getElementById('tLight').setAttribute('aria-pressed',t==='light');document.getElementById('tDark').setAttribute('aria-pressed',t==='dark');
 try{localStorage.setItem('mg-theme',t)}catch(e){} render();}
document.getElementById('tLight').onclick=()=>setTheme('light');document.getElementById('tDark').onclick=()=>setTheme('dark');
const sel=document.getElementById('view');if(sel)sel.onchange=e=>{current=e.target.value;render();};
let t0='light';try{t0=localStorage.getItem('mg-theme')||(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light')}catch(e){}
setTheme(t0);
</script>
</body>
</html>"""


def _clean(o):
    """Make numpy / NaN values JSON-safe."""
    import math
    import numpy as np
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating, float)):
        f = float(o)
        return None if math.isnan(f) or math.isinf(f) else round(f, 4)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def render(spec, path):
    views = spec["views"]
    filt = ""
    if len(views) > 1:
        opts = "".join(f'<option value="{html.escape(k)}">{html.escape(k)}</option>' for k in views)
        filt = f'<label for="view">{html.escape(spec["filterLabel"])}</label><select id="view">{opts}</select>'
    data = {"defaultView": list(views)[0], "views": views}
    og = ""
    if spec.get("slug"):
        url = f"https://mgonella-alt.github.io/{spec['slug']}/"
        desc = html.escape(spec.get("og_description") or spec["lede"][:200], quote=True)
        t = html.escape(spec["title"], quote=True)
        og = (f'<meta name="description" content="{desc}">\n'
              f'<meta property="og:type" content="website">\n<meta property="og:title" content="{t}">\n'
              f'<meta property="og:description" content="{desc}">\n<meta property="og:url" content="{url}">\n'
              f'<meta property="og:image" content="{url}images/preview.png">\n'
              f'<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="627">\n'
              f'<meta name="twitter:card" content="summary_large_image">')
    page = (TEMPLATE.replace("__OGTAGS__", og).replace("__TITLE__", html.escape(spec["title"]))
            .replace("__EYEBROW__", html.escape(spec["eyebrow"]))
            .replace("__LEDE__", html.escape(spec["lede"]))
            .replace("__SOURCE__", html.escape(spec["source"]))
            .replace("__FOOTNOTE__", html.escape(spec.get("footnote", "")))
            .replace("__FILTER__", filt)
            .replace("__INSIGHTS__", "".join(f"<li>{html.escape(x)}</li>" for x in spec["insights"]))
            .replace("__METHOD__", "".join(f"<li>{html.escape(x)}</li>" for x in spec["method"]))
            .replace("__DATA__", json.dumps(_clean(data), ensure_ascii=False, separators=(",", ":"))))
    with open(path, "w", encoding="utf-8") as f:
        f.write(page)
