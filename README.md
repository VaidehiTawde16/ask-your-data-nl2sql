# Ask-Your-Data — Natural-Language → SQL Analytics Assistant (Claude + DuckDB)

Ask questions about a dataset in **plain English** and get answers back. **Claude**
translates the question into SQL against a **DuckDB** warehouse, a **read-only guardrail**
validates the query before it runs, and the result renders in a **Streamlit** UI.

Demo dataset: **4,000 German used-car listings** (AutoScout-style: make, model, year,
mileage, price, fuel type, gearbox, city).

> **Why this project:** this is the "data + AI" pattern hiring managers ask about most —
> end-to-end ownership of an LLM application, from prompt design to a safe execution layer
> to a working UI. It joins my SQL/analytics background with applied LLM engineering.

## Architecture
```
"What's the average price by fuel type?"
        │
        ▼
   Claude (NL → SQL, schema injected into the prompt)
        │   e.g. SELECT fuel_type, round(avg(price_eur)) ... GROUP BY fuel_type
        ▼
   READ-ONLY GUARDRAIL  ──► blocks INSERT/UPDATE/DELETE/DROP/…, multi-statements, non-SELECT
        │ (safe)
        ▼
   DuckDB executes  ──►  table of results in Streamlit
```

## Safety: the guardrail (this is the important part)
LLM-generated SQL must **never** be trusted blindly. Before execution, `is_safe_sql()`:
- allows **only** a single `SELECT`/`WITH` statement,
- **blocks** `INSERT/UPDATE/DELETE/DROP/ALTER/CREATE/ATTACH/COPY/PRAGMA/…`,
- **rejects** multiple statements (`;` injection).

`test_engine.py` asserts all of this (5/5 guardrail checks pass, including a
`select 1; delete from cars` injection attempt).

## Quickstart
```bash
python -m venv .venv && source .venv/Scripts/activate
pip install -r requirements.txt

python generate_cars.py        # writes data/cars.csv (4,000 listings)
python test_engine.py          # verify NL->SQL->execute + guardrail (mock mode, no key)

# run the app:
export ANTHROPIC_API_KEY=sk-ant-...      # Windows: set ANTHROPIC_API_KEY=...
streamlit run app.py
```
Without a key the app runs in **mock mode** (a keyword-based SQL stand-in) so it always
demos; with a key, Claude (`claude-sonnet-4-6` by default) handles arbitrary questions.

## Example questions
- *"What is the average price by fuel type?"* → Elektro/Hybrid command a clear premium.
- *"Show the 10 most expensive BMWs"*
- *"How many listings per city?"*
- *"Which are the cheapest diesel cars?"*

## Design decisions (mine)
- **Schema-in-prompt** grounding so the model uses real column names and German values
  (`Diesel`, `Automatik`, …).
- **Guardrail before execution**, not after — security is a precondition, not a log line.
- **Graceful mock fallback** so the project is runnable and reviewable without credentials.
- **Model configurable** via `ANTHROPIC_MODEL`.

## Files
`engine.py` (NL→SQL + guardrail + execution) · `app.py` (Streamlit UI) ·
`generate_cars.py` (dataset) · `test_engine.py` (smoke + guardrail tests).
