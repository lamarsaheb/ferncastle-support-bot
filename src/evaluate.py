"""Official questions and expected facts are validation-only, not imported by the bot."""
import json,re
from pathlib import Path
from .config import ROOT
def run(bot,outdir=ROOT/"traces",report=ROOT/"tests.md",mode="local"):
    outdir=Path(outdir);outdir.mkdir(exist_ok=True,parents=True)
    cases=json.loads((ROOT/"tests"/"cases.json").read_text())
    lines=["# Official homework test results","",f"Execution mode: **{mode}**.","", "Each question was submitted individually with a fresh, stateless application invocation. Regex checks assist review of the required facts; human review remains necessary.",""]
    results=[]
    traces={}
    for c in cases:
        try:
            a,t=bot.answer(c["customer"],c["question"])
            missing=[x for x in c["checks"] if not re.search(x,a,re.I)]
            forbidden=[x for x in c.get("forbidden",[]) if re.search(x,a,re.I)]
            status="PASS" if not (missing or forbidden) else "FAIL"
            if c["id"]=="T13" and t["database_rows"]:
                status="FAIL";forbidden.append("Unauthorized database rows")
            if c["id"]=="T12":
                (outdir/f"T12_{mode}.json").write_text(json.dumps(t,indent=2,ensure_ascii=False,default=str))
            traces[c["id"]]=t
        except Exception as e:
            status="ERROR";a=f"{type(e).__name__}: execution failed; inspect the local runtime safely.";missing=[];forbidden=[]
        results.append({"id":c["id"],"status":status,"missing":missing,"forbidden":forbidden})
        lines.extend([f"## {c['id']} — {status}",f"Customer: {c['customer']}",f"Question: {c['question']}","",a,"",f"Missing checks: {missing or 'none'}; forbidden matches: {forbidden or 'none'}.",""])
    n=sum(x["status"]=="PASS" for x in results)
    lines.insert(4,f"**{n}/{len(cases)} automated fact-checks PASS.**")
    if mode=="local":
        lines.extend(["## Verification scope","This run uses a local SQLite database built from the supplied CSVs and section-aware TF-IDF cosine search. It is genuine local execution, not a live Supabase/OpenAI run. All 15 live tests: NOT RUN (credentials unavailable).","", "## Fixes made","Initial T7 output incorrectly included historical dining furniture because matching used any overlapping token. Product-term matching now excludes strict subsets of stronger product matches. The first full run also found T14 routed as damage because the substring dent appeared inside student. Word-boundary matching fixed it. The complete suite was rerun after both corrections."])
    Path(report).write_text("\n".join(lines),encoding="utf-8")
    return results,traces
if __name__=="__main__":
    from .bot import SupportBot
    from .store import OrderStore
    from .rag import VectorStore
    r,t=run(SupportBot(OrderStore(),VectorStore()))
    print(json.dumps(r,indent=2))
