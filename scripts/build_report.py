"""Phase 4: build a self-contained static report page from data/outputs/*.csv -> data/outputs/report.html"""
import json
import sys

import pandas as pd

sys.path.insert(0, "src")
from streamflation.config import fx_date  # noqa: E402

OUT = "data/outputs"
league = pd.read_csv(f"{OUT}/league_table.csv", keep_default_na=False, na_values=[""])
rises = pd.read_csv(f"{OUT}/rises_vs_inflation.csv")
hist = pd.read_csv(f"{OUT}/price_history.csv")
spread = pd.read_csv(f"{OUT}/spread_by_plan.csv")

plans = (league.groupby(["plan_id", "plan_title"]).size().reset_index(name="n")
         .sort_values("n", ascending=False))
# Rises that need a manual check before publication (archived base may be a promo or another tier).
CHECK = set()  # all previously flagged rises were checked by hand on 2026-12-05 (see marketing/draft_headlines.md)

LIVE = str(league.get("observed_date", pd.Series(dtype=str)).max()) if "observed_date" in league else None
if not LIVE or LIVE == "nan":
    import sqlite3
    LIVE = sqlite3.connect("data/streamflation.sqlite").execute(
        "SELECT max(observed_date) FROM prices WHERE source='live'").fetchone()[0]


def human(d):
    from datetime import date
    x = date.fromisoformat(d)
    return f"{x.day} {x.strftime('%b %Y')}"


data = {
    "plans": plans[["plan_id", "plan_title", "n"]].to_dict("records"),
    "league": league[["plan_id", "iso2", "country", "amount_local", "currency", "tax_included", "usd",
                      "usd_incl_min_tax_est", "ppp_intl_dollars", "index_vs_us"]].where(league.notna(), None)
    .to_dict("records"),
    "rises": rises[rises.rise_12m_pct.notna()][["plan_id", "plan_title", "iso2", "country", "base_date",
                                                "base_amount", "now_amount", "currency", "rise_12m_pct",
                                                "cpi_latest_pct", "cpi_year", "rise_minus_cpi_pts"]]
    .assign(check=lambda d: [f"{a}|{b}" in CHECK for a, b in zip(d.plan_id, d.iso2)])
    .where(lambda d: d.notna(), None).to_dict("records"),
    "hist": hist[hist.plan_title.notna()][["plan_id", "iso2", "country", "observed_date", "source",
                                           "amount_local", "currency"]].to_dict("records"),
    "spread": spread.to_dict("records"),
}

html = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Streamflation 2026</title>
<style>
:root{color-scheme:light;--bg:#fafaf9;--surface:#ffffff;--text:#191919;--text2:#666;--rule:#e4e4e2;--grid:#efefed;
--s1:#257de0;--s2:#f47230;--hi:#191919}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){color-scheme:dark;--bg:#111;--surface:#191919;
--text:#efefef;--text2:#9c9c9c;--rule:#333;--grid:#262626;--s1:#338ced;--s2:#e76624;--hi:#efefef}}
:root[data-theme="dark"]{color-scheme:dark;--bg:#111;--surface:#191919;--text:#efefef;--text2:#9c9c9c;--rule:#333;
--grid:#262626;--s1:#338ced;--s2:#e76624;--hi:#efefef}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.5 system-ui,-apple-system,
"Segoe UI",sans-serif}main{max-width:1040px;margin:0 auto;padding:24px 16px 64px}
h1{font-size:28px;margin:0 0 4px}h2{font-size:19px;margin:40px 0 4px}.sub{color:var(--text2);margin:0 0 16px}
.card{background:var(--surface);border:1px solid var(--rule);border-radius:10px;padding:16px;margin-top:12px}
.controls{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-bottom:8px}
select,button{font:inherit;color:var(--text);background:var(--surface);border:1px solid var(--rule);border-radius:6px;
padding:5px 9px}button[aria-pressed="true"]{border-color:var(--text);font-weight:600}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px}
.kpi .v{font-size:26px;font-weight:650}.kpi .l{color:var(--text2);font-size:13px}
svg text{fill:var(--text);font-size:12px}svg .muted{fill:var(--text2)}
.tbl{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:13px}
th,td{padding:5px 8px;border-bottom:1px solid var(--rule);text-align:right;white-space:nowrap}
th:first-child,td:first-child{text-align:left;position:sticky;left:0;background:var(--surface)}
th{color:var(--text2);font-weight:600}.note{color:var(--text2);font-size:13px}
.legend{display:flex;gap:16px;font-size:13px;color:var(--text2)}.sw{display:inline-block;width:10px;height:10px;
border-radius:50%;margin-right:6px;vertical-align:-1px}
#tip{position:fixed;pointer-events:none;background:var(--surface);border:1px solid var(--rule);border-radius:6px;
padding:6px 9px;font-size:12px;box-shadow:0 2px 8px rgba(0,0,0,.15);display:none;z-index:9}
</style></head><body><main>
<h1>Streamflation 2026</h1>
<p class="sub">What the same streaming plan costs in 27 countries, from public pricing pages fetched on __LIVE_H__ through
country-targeted proxies. Converted at the ECB rate of __FX_H__ and by World Bank purchasing power (PPP).</p>
<div class="kpis" id="kpis"></div>

<h2>Same plan, different price</h2>
<p class="sub">Monthly price of one plan in each country. Hover a dot for the local price.</p>
<div class="card"><div class="controls"><select id="planSel" aria-label="Plan"></select>
<button id="bUsd" aria-pressed="true">US dollars (market rate)</button><button id="bPpp" aria-pressed="false">PPP-adjusted (intl $)</button></div>
<div id="dots"></div><p class="note" id="dotsNote"></p></div>

<h2>Price rise vs inflation</h2>
<p class="sub">Change in local-currency price from the last archived page in H2 2025 to __LIVE_H__, next to the latest
annual inflation figure (World Bank, year shown). Only plan–country pairs with two dated observations are shown.</p>
<div class="card"><div class="legend"><span><i class="sw" style="background:var(--s1)"></i>Price change, %</span>
<span><i class="sw" style="background:var(--s2)"></i>Inflation, latest annual %</span></div><div id="rises"></div>
<p class="note" id="risesNote"></p><p class="note">Calendar-2026 CPI is not published yet, so inflation is the latest full year available (see column "CPI year" in the table below).</p></div>

<h2>League table</h2>
<p class="sub">Monthly price in US dollars at the __FX_H__ rate. <b>†</b> = price shown before tax (US, Canada, some
Argentina pages); everywhere else the price includes VAT/GST as shown or as required by law. "–" = not sold, not shown
on a public page, or the page could not be verified as that country's.</p>
<div class="card tbl" id="league"></div>

<h2>Price changes table</h2><div class="card tbl" id="risesTbl"></div>
<p class="note">Sources and method: METHODOLOGY.md. Every number traces to a saved raw page in data/raw/.</p>
</main><div id="tip"></div>
<script>
const D = __DATA__;
const $ = s => document.querySelector(s), tip = $("#tip");
const fmt = (v, d=2) => v==null ? "–" : Number(v).toLocaleString("en-US",{minimumFractionDigits:d,maximumFractionDigits:d});
function showTip(e, html){tip.innerHTML=html;tip.style.display="block";
  const x=Math.min(e.clientX+12, innerWidth-tip.offsetWidth-8);tip.style.left=x+"px";tip.style.top=(e.clientY+12)+"px"}
function hideTip(){tip.style.display="none"}
const NS="http://www.w3.org/2000/svg";
function el(n,a,p){const e=document.createElementNS(NS,n);for(const k in a)e.setAttribute(k,a[k]);p&&p.appendChild(e);return e}

// KPIs from spread table
(function(){const s=D.spread.filter(r=>r.n_countries>=10).sort((a,b)=>b.spread_usd_x-a.spread_usd_x);
 const top=s[0], nf=D.spread.find(r=>r.plan_id=="netflix:standard");
 const k=[[top.spread_usd_x.toFixed(1)+"×", `${top.plan_title}: ${top.priciest} vs ${top.cheapest} (market rate)`],
  [top.spread_ppp_x.toFixed(1)+"×","same plan after adjusting for purchasing power"],
  nf?["$"+fmt(nf.min_usd)+" – $"+fmt(nf.max_usd), `Netflix Standard: ${nf.cheapest} to ${nf.priciest}`]:null,
  [String(D.league.length), "verified plan × country prices in the league table"]].filter(Boolean);
 $("#kpis").innerHTML=k.map(([v,l])=>`<div class="card kpi"><div class="v">${v}</div><div class="l">${l}</div></div>`).join("")})();

// Dot plot
let mode="usd";
D.plans.filter(p=>p.n>=3).forEach(p=>{const o=document.createElement("option");o.value=p.plan_id;o.textContent=`${p.plan_title} (${p.n} countries)`;$("#planSel").appendChild(o)});
function drawDots(){
  const pid=$("#planSel").value, key=mode=="usd"?"usd":"ppp_intl_dollars";
  const rows=D.league.filter(r=>r.plan_id==pid&&r[key]!=null).sort((a,b)=>a[key]-b[key]);
  const W=Math.max(320,$("#dots").clientWidth), rowH=22, m={l:120,r:70,t:20,b:28}, H=m.t+m.b+rows.length*rowH;
  const max=Math.max(...rows.map(r=>r[key]))*1.08, x=v=>m.l+(W-m.l-m.r)*v/max;
  const svg=el("svg",{width:W,height:H,role:"img","aria-label":"Price by country"});
  const step=max>60?20:max>30?10:max>12?5:2;
  for(let v=0;v<=max;v+=step){el("line",{x1:x(v),x2:x(v),y1:m.t-6,y2:H-m.b,stroke:"var(--grid)"},svg);
    const t=el("text",{x:x(v),y:H-m.b+16,"text-anchor":"middle",class:"muted"},svg);t.textContent=(mode=="usd"?"$":"")+v}
  const us=rows.find(r=>r.iso2=="us");
  rows.forEach((r,i)=>{const y=m.t+i*rowH+rowH/2;
    const lab=el("text",{x:m.l-10,y:y+4,"text-anchor":"end"},svg);lab.textContent=r.country;
    if(r.iso2=="us")lab.setAttribute("font-weight","700");
    el("line",{x1:m.l,x2:x(r[key]),y1:y,y2:y,stroke:"var(--grid)","stroke-width":2},svg);
    el("circle",{cx:x(r[key]),cy:y,r:5,fill:"var(--s1)",stroke:"var(--surface)","stroke-width":2},svg);
    if(i==0||i==rows.length-1||r.iso2=="us"){const t=el("text",{x:x(r[key])+10,y:y+4},svg);t.textContent=(mode=="usd"?"$":"")+fmt(r[key])+(r.tax_included.startsWith("no")?" †":"")}
    const hit=el("rect",{x:0,y:y-rowH/2,width:W,height:rowH,fill:"transparent"},svg);
    hit.addEventListener("mousemove",e=>showTip(e,`<b>${r.country}</b><br>${fmt(r.amount_local)} ${r.currency}/month<br>$${fmt(r.usd)} at market rate<br>${fmt(r.ppp_intl_dollars)} intl $ (PPP)${r.index_vs_us!=null?`<br>${r.index_vs_us}× the US price`:""}<br><span style="opacity:.7">tax: ${r.tax_included}</span>`));
    hit.addEventListener("mouseleave",hideTip)});
  $("#dots").replaceChildren(svg);
  const lo=rows[0],hi=rows[rows.length-1];
  $("#dotsNote").textContent=`${hi.country} pays ${(hi[key]/lo[key]).toFixed(1)}× what ${lo.country} pays${mode=="ppp"?" after PPP adjustment":" at market exchange rates"}. † = shown before tax.`}
$("#planSel").onchange=drawDots;
$("#bUsd").onclick=()=>{mode="usd";$("#bUsd").ariaPressed="true";$("#bPpp").ariaPressed="false";drawDots()};
$("#bPpp").onclick=()=>{mode="ppp";$("#bPpp").ariaPressed="true";$("#bUsd").ariaPressed="false";drawDots()};

// Rises vs inflation (paired dots on one % axis)
function drawRises(){
  const rows=D.rises.filter(r=>r.cpi_latest_pct!=null&&r.rise_12m_pct!=0).sort((a,b)=>b.rise_12m_pct-a.rise_12m_pct);
  const flat=D.rises.length-rows.length;
  if(!rows.length){$("#rises").innerHTML='<p class="note">No plan–country pair has two dated observations yet.</p>';return}
  const W=Math.max(320,$("#rises").clientWidth), rowH=24, m={l:240,r:30,t:16,b:28}, H=m.t+m.b+rows.length*rowH;
  const vals=rows.flatMap(r=>[r.rise_12m_pct,r.cpi_latest_pct]);
  const lo=Math.min(0,...vals), hi=Math.min(140,Math.max(...vals)*1.1), xr=v=>m.l+(W-m.l-m.r)*(v-lo)/(hi-lo), x=v=>xr(Math.min(v,hi));
  const svg=el("svg",{width:W,height:H,role:"img","aria-label":"Price rise vs inflation"});
  const step=hi-lo>80?20:hi-lo>40?10:5;
  for(let v=Math.ceil(lo/step)*step;v<=hi;v+=step){el("line",{x1:x(v),x2:x(v),y1:m.t-6,y2:H-m.b,stroke:v==0?"var(--text2)":"var(--grid)"},svg);
    const t=el("text",{x:x(v),y:H-m.b+16,"text-anchor":"middle",class:"muted"},svg);t.textContent=v+"%"}
  rows.forEach((r,i)=>{const y=m.t+i*rowH+rowH/2;
    const lab=el("text",{x:m.l-10,y:y+4,"text-anchor":"end"},svg);lab.textContent=`${r.check?"⚠ ":""}${r.plan_title.split(" (")[0].split(",")[0]} · ${r.country}`;
    if(r.cpi_latest_pct>hi){const t=el("text",{x:x(hi)-8,y:y-7,"text-anchor":"end",class:"muted"},svg);t.textContent=`inflation ${fmt(r.cpi_latest_pct,0)}% →`}
    el("line",{x1:x(r.cpi_latest_pct),x2:x(r.rise_12m_pct),y1:y,y2:y,stroke:"var(--grid)","stroke-width":2},svg);
    el("circle",{cx:x(r.cpi_latest_pct),cy:y,r:5,fill:"var(--s2)",stroke:"var(--surface)","stroke-width":2},svg);
    el("circle",{cx:x(r.rise_12m_pct),cy:y,r:5,fill:"var(--s1)",stroke:"var(--surface)","stroke-width":2},svg);
    const hit=el("rect",{x:0,y:y-rowH/2,width:W,height:rowH,fill:"transparent"},svg);
    hit.addEventListener("mousemove",e=>showTip(e,`<b>${r.plan_title} · ${r.country}</b><br>${fmt(r.base_amount)} → ${fmt(r.now_amount)} ${r.currency} (${r.base_date} → __LIVE__)<br>Price: ${r.rise_12m_pct>0?"+":""}${r.rise_12m_pct}%<br>Inflation ${r.cpi_year}: ${fmt(r.cpi_latest_pct,1)}%<br>Gap: ${r.rise_minus_cpi_pts>0?"+":""}${r.rise_minus_cpi_pts} pts${r.check?"<br><b>⚠ Unconfirmed: one of the two prices may be a promo or a different tier</b>":""}`));
    hit.addEventListener("mouseleave",hideTip)});
  $("#rises").replaceChildren(svg);
  $("#risesNote").textContent=`${rows.length} pairs changed price; ${flat} had no change and are listed only in the table below. ⚠ = unconfirmed, needs a manual check.`}

// League table
(function(){const cs=[...new Map(D.league.map(r=>[r.iso2,r.country])).entries()].sort((a,b)=>a[1].localeCompare(b[1]));
 let h="<table><thead><tr><th>Plan</th>"+cs.map(([c])=>`<th>${c.toUpperCase()}</th>`).join("")+"</tr></thead><tbody>";
 D.plans.forEach(p=>{h+=`<tr><td>${p.plan_title}</td>`+cs.map(([c])=>{const r=D.league.find(x=>x.plan_id==p.plan_id&&x.iso2==c);
   return r?`<td title="${fmt(r.amount_local)} ${r.currency}">${fmt(r.usd)}${r.tax_included.startsWith("no")?"†":""}</td>`:"<td class=note>–</td>"}).join("")+"</tr>"});
 $("#league").innerHTML=h+"</tbody></table>"})();
(function(){const rows=D.rises.slice().sort((a,b)=>b.rise_12m_pct-a.rise_12m_pct);
 let h="<table><thead><tr><th>Plan · country</th><th>Base date</th><th>Base</th><th>__LIVE_H__</th><th>Currency</th><th>Change</th><th>CPI</th><th>CPI year</th><th>Gap (pts)</th></tr></thead><tbody>";
 rows.forEach(r=>h+=`<tr><td>${r.check?"⚠ ":""}${r.plan_title} · ${r.country}</td><td>${r.base_date}</td><td>${fmt(r.base_amount)}</td><td>${fmt(r.now_amount)}</td><td>${r.currency}</td><td>${r.rise_12m_pct}%</td><td>${fmt(r.cpi_latest_pct,1)}%</td><td>${r.cpi_year??"–"}</td><td>${r.rise_minus_cpi_pts??"–"}</td></tr>`);
 $("#risesTbl").innerHTML=h+"</tbody></table>"})();
drawDots();drawRises();addEventListener("resize",()=>{drawDots();drawRises()});
</script></body></html>"""

def clean(o):
    if isinstance(o, float) and o != o:
        return None
    if isinstance(o, dict):
        return {k: clean(v) for k, v in o.items()}
    if isinstance(o, list):
        return [clean(v) for v in o]
    return o


data = clean(data)
with open(f"{OUT}/report.html", "w", encoding="utf-8") as f:
    f.write(html.replace("__DATA__", json.dumps(data, default=str, allow_nan=False))
            .replace("__LIVE_H__", human(LIVE)).replace("__FX_H__", human(fx_date(LIVE))).replace("__LIVE__", LIVE))
print("wrote", f"{OUT}/report.html")
