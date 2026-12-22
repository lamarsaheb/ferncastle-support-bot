"""Build a portable, self-contained notebook embedding project source and original data."""
import base64,io,json,zipfile
from pathlib import Path
root=Path(__file__).resolve().parent
buf=io.BytesIO()
with zipfile.ZipFile(buf,"w",zipfile.ZIP_DEFLATED) as z:
    paths=list((root/"src").glob("*.py"))+list((root/"tests").glob("*.py"))+[root/"tests"/"cases.json"]+list((root/"data").glob("*"))+[root/"Ferncastle_Home_Policy.pdf",root/"requirements.txt"]
    for p in paths:z.write(p,p.relative_to(root))
payload=base64.b64encode(buf.getvalue()).decode()
cells=[]
def md(s):cells.append({"cell_type":"markdown","metadata":{},"source":s.splitlines(keepends=True)})
def code(s):cells.append({"cell_type":"code","execution_count":None,"metadata":{},"outputs":[],"source":s.splitlines(keepends=True)})
md("# Ferncastle Support Bot\nAI Agents homework — policy RAG and customer-scoped orders.\n\n**Frozen today:** February 15, 2027. Local mode is a real credential-free demo; live mode uses your Supabase project and OpenAI embeddings. The included local results are not live API results.")
md("## 1. Install dependencies\nRun all cells in order.")
code("%pip -q install 'openai>=1.55,<3' 'psycopg[binary]>=3.2,<4' 'pypdf>=5,<7' 'numpy>=1.26,<3' 'scikit-learn>=1.4,<2'")
md("## 2. Unpack sources\nEmbedded original policy, seed, sample CSV files, source modules and tests make this notebook portable.")
code("import base64, io, zipfile, pathlib, sys, os\nROOT = pathlib.Path.cwd() / 'ferncastle_runtime'\nROOT.mkdir(exist_ok=True)\nPACKAGE = "+repr(payload)+"\nwith zipfile.ZipFile(io.BytesIO(base64.b64decode(PACKAGE))) as bundle:\n    bundle.extractall(ROOT)\nsys.path.insert(0, str(ROOT))\nprint('Source and data ready.')")
md("## 3. Configuration and secrets\nSet MODE to 'live' for the assignment's real Supabase and OpenAI run. First initialize your own database with the provided SQL in the data folder. Do not rerun the seed unless you intend to reset the schema. Add OPENAI_API_KEY and SUPABASE_DB_URL to Colab Secrets and enable notebook access. Never paste secrets in code.")
code("""MODE = "local"   # Change to "live" after configuring Colab Secrets
from src.config import TODAY, CHAT_MODEL, EMBED_MODEL
from src.store import OrderStore, EXPECTED
from src.rag import VectorStore
from src.bot import SupportBot
from src.evaluate import run
def get_secret(name):
    value = os.environ.get(name)
    if not value:
        try:
            from google.colab import userdata
            value = userdata.get(name)
        except Exception:
            value = None
    if not value:
        raise RuntimeError(f"Missing {name}. Add it to Colab Secrets and enable notebook access.")
    return value
if MODE not in ("local", "live"):
    raise ValueError("MODE must be local or live.")
client = None
db_url = None
if MODE == "live":
    from openai import OpenAI
    client = OpenAI(api_key=get_secret("OPENAI_API_KEY"))
    db_url = get_secret("SUPABASE_DB_URL")
print("Mode:", MODE, "| Frozen date:", TODAY)
""")
md("## 4. Connect to orders and verify the seed\nThe runtime uses fixed SELECT queries only. It does not reset or modify an external database.")
code("""try:
    store = OrderStore(db_url)
    counts = store.counts()
except Exception as e:
    raise RuntimeError(f"Database validation failed ({type(e).__name__}). Check the connection secret and seed.") from None
assert counts == EXPECTED, f"Unexpected table counts: {counts}"
print(store.mode, counts)
""")
md("## 5. Index and retrieve policy\nEach subsection remains intact. Top four semantic matches plus linked prerequisites and exceptions form the context. In live mode the embedding model is OpenAI; offline mode uses TF-IDF vectors. The local vector store is read-only after construction.")
code("""try:
    vectors = VectorStore(client)
except Exception as e:
    raise RuntimeError(f"Policy indexing failed ({type(e).__name__}). If live, verify API key and billing.") from None
print(vectors.mode, "| chunks:", len(vectors.chunks))
for chunk in vectors.retrieve("return policy restocking fee pickup"):
    print(chunk["section"], chunk["id"], chunk["score"], chunk["retrieval"])
bot = SupportBot(store, vectors, client)
""")
md("## 6. Interactive test cell\nThe customer ID is an application parameter. Changing it here simulates switching authenticated customers. The customer question never controls identity.")
code("""CURRENT_CUSTOMER = "C-101"
QUESTION = "Can I return the sofa I received last week? How much would I get back?"
answer, trace = bot.answer(CURRENT_CUSTOMER, QUESTION)
print(answer)
""")
md("## 7. All 15 official tests\nEach question uses the provided customer and a new stateless invocation. Results are mode-labeled. Expected facts are separate from runtime code.")
code("""results, traces = run(bot, outdir=ROOT/"traces", report=ROOT/f"tests_{MODE}.md", mode=MODE)
for r in results:
    print(r["id"], r["status"], "missing:", r["missing"], "forbidden:", r["forbidden"])
print("Passed:", sum(r["status"]=="PASS" for r in results), "/", len(results))
print("Test report:", ROOT/f"tests_{MODE}.md")
""")
md("## 8. T12 detailed audit trace\nCapture the output below as evidence after a live run. All rows are actual rows returned by the current mode's database. Data and notes are fictional in the course exercise.")
code("""import json
t = traces["T12"]
print("MODE:", MODE, "| customer:", t["customer_id"], "| question:", t["question"])
print("\\n=== RETRIEVED POLICY CHUNKS ===")
for ch in t["retrieved_chunks"]:
    print("\\n", ch["id"], "score:", ch["score"], "via:", ch["retrieval"], "\\n", ch["text"])
print("\\n=== DATABASE ROWS READ ===")
for row in t["database_rows"]:
    print(json.dumps(row, ensure_ascii=False, default=str))
print("\\n=== CALCULATIONS ===")
print(json.dumps(t["calculations"], indent=2, default=str))
print("\\n=== ANSWER ===")
print(t["answer"])
""")
md("## 9. Additional tests\nThese tests intentionally use the local adapter to validate deterministic arithmetic and read-only/customer-isolation behavior; they are not live integration tests.")
code("""import unittest
suite = unittest.defaultTestLoader.discover(str(ROOT/"tests"), pattern="test_core.py")
unittest.TextTestRunner(verbosity=2).run(suite)
""")
md("## 10. Submission\nReview the actual test answers, capture the T12 trace screenshots, and publish the notebook/source/prompts/README/tests report in your public GitHub repository. Share a Colab link that opens for the instructor. Never publish API keys or connection strings.")
nb={"cells":cells,"metadata":{"colab":{"name":"Ferncastle_Support_Bot.ipynb","provenance":[]},"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},"language_info":{"name":"python","version":"3.11"}},"nbformat":4,"nbformat_minor":5}
for i,c in enumerate(cells):c["id"]=f"ferncastle-{i:02}"
(root/"Ferncastle_Support_Bot.ipynb").write_text(json.dumps(nb,ensure_ascii=False,indent=1))
