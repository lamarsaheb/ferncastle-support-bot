# Ferncastle Support Bot — AI Agents homework

Customer-care assistant over the supplied fictional policy and orders dataset. The date is frozen to **Monday, February 15, 2027**. No real customer data is included.

## Verification status

- 15/15 official questions passed automated fact checks in an actual **local** execution (SQLite database populated from the instructor CSVs and TF-IDF vector retrieval).
- 14/14 independent unit/security tests passed.
- All standalone notebook code cells ran locally, excluding the dependency-installation cell because the needed local packages were already installed.
- **Live Supabase setup and independent SQL validation completed (2026-12-22):** 15 customers, 30 products, 42 orders, 64 order items. All four tables have RLS enabled and deny SELECT to anonymous/authenticated roles. The scoped T13 query returned zero unauthorized rows. Existing unrelated tables were preserved.
- **Full live Colab + OpenAI evaluation remains unverified.** The local test report is not proof of a live OpenAI run. A Colab attempt encountered an AuthenticationError during policy indexing; a replacement key was requested.
- Public GitHub repository: [Ferncastle Support Bot](https://github.com/lamarsaheb/ferncastle-support-bot). The self-contained notebook can be opened in [Google Colab](https://colab.research.google.com/github/lamarsaheb/ferncastle-support-bot/blob/main/Ferncastle_Support_Bot.ipynb). Colab execution requires runtime access.
- T12 evidence: `traces/T12_local.json` includes original retrieved policy chunks/scores, source rows, arithmetic and the answer. A human-readable HTML rendering of this local trace is also supplied. Screenshot generation was unavailable; capture the actual T12 notebook outputs during the live run.

## Architecture and rationale

```
Application-controlled customer + customer question
           |
           v
Fixed read-only parameterized SQL   PDF -> section chunks -> embedding vectors
           |                                   |
           +-------------+---------------------+
                         v
             Grounded intent-specific tools
                Decimal / datetime
                         |
                 Answer + section citations
                         |
                 Structured trace + checks
```

The implementation uses a deterministic orchestrator for order workflows, not an autonomous SQL-writing LLM. The low-cost model configured in `src/config.py` is `gpt-4o-mini` for general policy questions; supported transactional intents are answered by deterministic grounded tools. This avoids exposing customer notes to the model and reduces arithmetic hallucination. There is no LLM inference in the local test mode. In live mode the OpenAI `text-embedding-3-small` model embeds the actual PDF text and each question. The embedded vectors are stored in a NumPy in-memory vector store, not pgvector. This is an intentional design choice because the PDF is small and a local vector store avoids requiring write access to the customer database. Rebuilding the index is idempotent and never inserts duplicate vectors.

### Policy retrieval

The PDF is extracted using pypdf's layout-preserving text extraction; one chunk per numbered subsection or standalone Section 9, 10 or 11 (26 chunks). No overlapping chunks are necessary at this scale because the section boundaries preserve complete rules and table rows. The vector index retrieves the top 4 chunks by maximum cosine similarity across the question and its intent-specific topic query. Linked prerequisite/exception sections are appended by ID, such as definitions, day counting, exclusions and membership. All those passages are fetched from indexed PDF chunks. Numerical inputs are parsed from the retrieved text, not copied from expected test answers. Trace records the chunk IDs, section numbers, scores, and whether a chunk was selected by cosine ranking or linked by section.

### Database and identity

The live adapter accepts a PostgreSQL connection string for the user's own Supabase project and reads the schema supplied by the instructor. Each fixed SQL statement includes the application-controlled customer ID, plus an order ID when requested. The customer's ID is never selected by the model; a deployed application must obtain it from authenticated session claims. The notebook selector is a simulation of a trusted application boundary, not real authentication. The live connection sets `default_transaction_read_only=on` and every transaction is explicitly read-only. The model cannot execute SQL, modify the database, set the customer ID, or issue refunds. For a real deployment, grant a dedicated non-owner role SELECT-only privileges and enforce identity in RLS or a server-side authorization layer. The instructor seed enables RLS without policies; a privileged direct connection is therefore needed for the classroom setup. Keep the connection string private. The offline adapter creates a database from the original CSVs and turns SQLite query_only on after setup.

Only customer-scoped rows are read by the answer workflow. Checkout notes are untrusted input: they are stored in the trace for the synthetic homework data but are not interpreted or sent to the LLM. Unauthorized order references receive the same denial as nonexistent order references. Production traces should omit or redact personally identifying and customer-written data.

### Arithmetic

Decimal handles monetary values and rounds to cents using ROUND_HALF_UP. Python datetime performs calendar-day deadline calculations from actual order/delivery dates. Refund calculations exclude final-sale and expired lines, apply any applicable restocking fee, and deduct a single pickup per order. Multi-order returns are calculated separately rather than assuming consolidated pickup. The code never executes a refund, change, cancellation or booking. The frozen data does not include prior price-match history or actual installment balances; answers state those limitations when relevant. For T7 the possible sideboard refund is conditional on the damage having existed at delivery and the product satisfying the return condition rule.

## Run in Colab (fresh session)

1. Open https://colab.research.google.com/ and upload **Ferncastle_Support_Bot.ipynb**. The notebook embeds the source modules, original policy PDF and data so it does not need a repository checkout.
2. In your own Supabase project, paste `data/ferncastle_seed.sql` into SQL Editor and execute it **only if you intend to initialize/reset the ferncastle schema**. This script drops and recreates that schema. Verify counts 15 / 30 / 42 / 64.
3. In Colab Secrets (key icon), create `OPENAI_API_KEY` and `SUPABASE_DB_URL` (PostgreSQL connection URI), grant notebook access, and set the mode to `live` in the configuration cell. The program never prints secret values. No LangSmith key is required; traces are local.
4. Runtime → Run all. The notebook installs requirements, unpacks sources, validates database counts, builds the vector index, runs a sample question and all 15 tests, and prints a detailed T12 trace. If either credential fails, the cell stops with a sanitized error instead of falsely reporting live test results.
5. In live mode download the generated `tests_live.md` and `traces/T12_live.json`. Review every required fact and capture screenshots of the T12 trace cell for submission. Do not commit live traces containing sensitive information. The offline mode can run without secrets for a classroom demonstration.

## Local reproducibility

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m src.evaluate
```

## Files

- Standalone notebook: Ferncastle_Support_Bot.ipynb
- Fictional home policy PDF; SQL and CSVs in data/. The instructor's homework brief is kept outside the public repository.
- src/: configuration, vector search, read-only store, calculator, orchestrator, evaluator
- tests/: exact 15 official questions, isolated expected checks, independent unit tests
- prompts/: development prompts and decisions
- tests.md, reflection.md, traces/: actual local answers and verification evidence

## Limitations and next steps

The live database, OpenAI calls, and real Colab runtime cannot be verified without external account credentials. General policy question fallback is a model response grounded in retrieved chunks; novel questions, ambiguous product choices, unusual multi-item combinations, condition claims, and prompt injection beyond tested cases need broader testing. Keyword routing is transparent but limited to known intents in the exercise. The API fallback never receives the scoped database rows; unsupported order-specific questions may require clarification rather than model reasoning. Production requires authenticated sessions, a least-privilege PostgreSQL role, trace redaction, and adversarial evaluation. Live execution verification remains pending.
