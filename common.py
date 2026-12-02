"""Reproducible static analysis utilities (Python 3.10+)."""
import csv, hashlib, html, io, json, math, urllib.request, gzip
from pathlib import Path
def raw(path,url):
    if path:return Path(path).read_bytes()
    with urllib.request.urlopen(url,timeout=90) as r:return r.read()
def read_csv(data):
    if data[:2]==b'\x1f\x8b':data=gzip.decompress(data)
    return csv.DictReader(io.StringIO(data.decode('utf-8-sig'),newline=''))
def csvout(path, rows):
    if not rows:raise ValueError('Empty output')
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def receipt(base, sources, note):
    (base/'provenance.json').write_text(json.dumps({"sources":[{"url":u,"raw_sha256":hashlib.sha256(d).hexdigest(),"bytes":len(d)} for u,d in sources],"method":note},indent=2)+'\n')
def finite(v):
    n=float(v)
    if not math.isfinite(n):raise ValueError('Non-finite value')
    return n
def panel(base,title,subtitle,stats,rows,fields,notes,source_links):
    esc=lambda x:html.escape(str(x))
    safejson=lambda x:json.dumps(x,ensure_ascii=False).replace('<','\\u003c')
    kpis="".join(f"<div><strong>{esc(v)}</strong><span>{esc(k)}</span></div>" for k,v in stats)
    disclaimer="".join(f"<li>{esc(t)}</li>" for t in notes)
    links=" ".join(f'<a href="{esc(u)}">{esc(t)}</a>' for t,u in source_links)
    heads="".join("<th scope='col'>"+esc(l)+"</th>" for k,l in fields)
    (base/'index.html').write_text(f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(title)}</title>
<style>:root{{font-family:system-ui,sans-serif;color:#152b26;background:#f2f7f5}}body{{margin:0}}main{{max-width:64rem;margin:auto;padding:1rem}}h1{{font-size:clamp(2rem,6vw,3.7rem);line-height:1.05;margin:.8rem 0}}header{{background:#0c3c32;color:#fff;padding:1.5rem;border-radius:1rem}}header p:first-child{{color:#9de3c8;letter-spacing:.13em;font-weight:700}}.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(10rem,1fr));gap:.7rem;margin:1rem 0}}.kpis div,section{{background:#fff;border:1px solid #d3e5dc;border-radius:1rem;padding:1rem}}.kpis strong{{font-size:1.7rem;display:block;color:#14614e}}.kpis span{{font-size:.9rem}}section{{margin-bottom:.7rem}}.tablewrap{{overflow:auto}}table{{border-collapse:collapse;width:100%;white-space:nowrap;text-align:left}}th,td{{padding:.55rem;border-bottom:1px solid #d3e5dc}}th{{background:#e9f3ee}}input,select{{font:inherit;padding:.4rem;margin:.3rem;max-width:99%}}a{{display:inline-block;color:#0b5946;margin-right:.7rem}}li{{margin:.35rem 0}}.small{{color:#415d52;font-size:.92rem}}</style>
<main><header><p>UK × NIGERIA / PUBLIC DATA PORTFOLIO</p><h1>{esc(title)}</h1><p>{esc(subtitle)}</p></header><div class="kpis">{kpis}</div>
<section><h2>Explore the evidence</h2><label>Search area <input type="search" id="search"></label><label>Order <select id="sort"><option value="rank">Published order</option><option value="name">Area name</option></select></label><p id="matches" aria-live="polite"></p>
<div class="tablewrap"><table><thead><tr>{heads}</tr></thead><tbody id="rows"></tbody></table></div></section>
<section><h2>How to use these results</h2><ul>{disclaimer}</ul><p><a href="data.csv" download>Download analysis CSV</a>{links}</p></section></main>
<script>const data={safejson(rows)},cols={safejson([k for k,l in fields])};const id=x=>document.getElementById(x);function draw(){{const q=id("search").value.toLowerCase().trim(),subset=data.filter(r=>String(r.area).toLowerCase().includes(q));if(id("sort").value==="name")subset.sort((a,b)=>a.area.localeCompare(b.area));id("matches").textContent=subset.length+" areas";id("rows").replaceChildren(...subset.map(r=>{{const tr=document.createElement("tr");cols.forEach(k=>{{const td=document.createElement("td");td.textContent=(r[k]===null||r[k]==="")?"Not available":r[k];tr.append(td)}});return tr}}));}}id("search").addEventListener("input",draw);id("sort").addEventListener("change",draw);draw();</script></html>''',encoding='utf-8')
def dump(base,obj):
    (base/'results.json').write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
