import json,html
from pathlib import Path
t=json.loads(Path("traces/T12_local.json").read_text())
esc=lambda x:html.escape(str(x))
target=t["calculations"][0]["lines"][0]["row"]["order_id"]
rows=t["database_rows"]
cols=["order_id","order_date","delivered_date","name","quantity","unit_price","clearance","delivery_method","delivery_fee","assembly_fee"]
table="<table><thead><tr>"+"".join(f"<th>{esc(k.replace('_',' '))}</th>" for k in cols)+"</tr></thead><tbody>"
for r in rows:
 table+=f'<tr class="{"target" if r["order_id"]==target else ""}">'+''.join(f"<td>{esc(r[k])}</td>" for k in cols)+"</tr>"
table+="</tbody></table>"
calc=t["calculations"][0]
summaries=[]
for l in calc["lines"]:
 summaries.append(f'{l["row"]["name"]}: '+(f'eligible; item subtotal ${l["subtotal"]}; restocking ${l["restocking"]}' if l["eligible"] else l["reason"]))
chunks="".join(f'<article><h3>Section {esc(c["section"])} · {esc(c["id"])} <small>score {c["score"]} · {esc(c["retrieval"])}</small></h3><pre>{esc(c["text"])}</pre></article>' for c in t["retrieved_chunks"])
head="""<!doctype html><meta charset="utf-8"><title>T12 local trace</title><style>body{font:15px system-ui,sans-serif;color:#172b35;background:#eef3f4;margin:0;padding:34px}main{max-width:1260px;margin:auto}h1{margin:8px 0 0;font-size:36px}h2{font-size:22px;margin-top:26px;color:#124957}h3{font-size:16px;margin:0 0 8px}small{font-weight:normal;color:#546574}article{background:white;border:1px solid #d2e0e1;border-radius:8px;padding:16px;margin:12px 0}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:13px/1.5 ui-monospace,monospace;margin:0}table{border-collapse:collapse;background:#fff;width:100%;font-size:12px}th,td{border:1px solid #d4e1e5;padding:7px;text-align:left}th{background:#dbe7e8}.target{background:#e2f4e8}p{line-height:1.5}.label{display:inline-block;background:#ddf0ed;padding:6px 10px;border-radius:5px;font-weight:700;color:#175743}.result{font-size:26px;font-weight:700;color:#175743}.grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}</style><main>"""
body=f'<span class="label">ACTUAL LOCAL RUN · NOT LIVE</span><h1>T12 audit trace</h1><p><b>Customer:</b> {esc(t["customer_id"])} · <b>Frozen date:</b> {esc(t["today"])} · <b>Database:</b> {esc(t["database_mode"])}<br><b>Question:</b> {esc(t["question"])}</p><div class="grid"><article><h3>Refund calculation</h3><p>{"<br>".join(map(esc,summaries))}<br>One pickup: ${esc(calc["pickup"])}</p><div class="result">Refund: ${esc(calc["refund"])}</div></article><article><h3>Retrieval</h3><p>{esc(t["retrieval_mode"])}<br>{len(t["retrieved_chunks"])} sections returned. Complete chunk text below.<br>Source order: {esc(target)}</p></article></div><h2>Database rows read at question time</h2>{table}<p>Highlighted rows belong to the latest order selected for the calculation. This table shows a subset of columns; the raw JSON retains every returned field.</p><h2>Retrieved policy chunks</h2>{chunks}<h2>Actual answer</h2><article><pre>{esc(t["answer"])}</pre></article></main>'
Path("traces/T12_local.html").write_text(head+body)
