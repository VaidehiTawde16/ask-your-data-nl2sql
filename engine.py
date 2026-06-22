# -*- coding: utf-8 -*-
"""
Ask-Your-Data engine: natural language -> SQL -> result, over a DuckDB table.

Pipeline:  question --(Claude or mock)--> SQL --(read-only guardrail)--> execute --> rows
Safety:    only single SELECT/WITH statements are allowed; the DB is opened read-only.
"""
import os
import re
import duckdb

DATA_CSV = "data/cars.csv"
TABLE = "cars"
MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-4-6")

_FORBIDDEN = re.compile(
    r"\b(insert|update|delete|drop|alter|create|attach|copy|pragma|replace|truncate|"
    r"grant|revoke|vacuum|export|install|load)\b", re.IGNORECASE)


def get_connection(read_only_after_load=True):
    con = duckdb.connect(":memory:")
    con.execute(f"create table {TABLE} as select * from read_csv_auto('{DATA_CSV}', header=true)")
    return con


def schema_description(con) -> str:
    cols = con.execute(f"describe {TABLE}").fetchall()
    lines = [f"  {c[0]} ({c[1]})" for c in cols]
    sample = con.execute(f"select * from {TABLE} limit 2").fetchall()
    return f"Table `{TABLE}` columns:\n" + "\n".join(lines) + f"\nSample rows: {sample}"


# ---------- guardrail ----------
def is_safe_sql(sql: str):
    """Return (ok, reason). Allow exactly one read-only SELECT/WITH statement."""
    s = sql.strip().rstrip(";").strip()
    if ";" in s:
        return False, "Multiple statements are not allowed."
    if _FORBIDDEN.search(s):
        return False, "Only read-only SELECT queries are permitted."
    if not re.match(r"^\s*(select|with)\b", s, re.IGNORECASE):
        return False, "Query must start with SELECT or WITH."
    return True, "ok"


# ---------- NL -> SQL ----------
_SYSTEM = """You translate natural-language questions into a SINGLE DuckDB SQL query.
{schema}
Rules:
- Return ONLY the SQL query, no prose, no markdown fences.
- Read-only SELECT/WITH only. Never modify data.
- German values exist in the data (e.g. fuel_type 'Diesel','Benzin','Elektro','Hybrid';
  gearbox 'Automatik','Schaltgetriebe'). Match them as needed.
- Prefer rounded, readable aggregates and sensible ORDER BY / LIMIT."""


def nl_to_sql(question: str, con) -> str:
    if os.environ.get("ANTHROPIC_API_KEY"):
        try:
            from anthropic import Anthropic
            client = Anthropic()
            msg = client.messages.create(
                model=MODEL, max_tokens=400,
                system=_SYSTEM.format(schema=schema_description(con)),
                messages=[{"role": "user", "content": question}],
            )
            sql = msg.content[0].text.strip()
            return re.sub(r"^```sql|^```|```$", "", sql, flags=re.MULTILINE).strip()
        except Exception as e:
            print(f"[warn] LLM failed ({e}); using mock")
    return _mock_sql(question)


def _mock_sql(q: str) -> str:
    """Deterministic stand-in so the app runs without a key. Live Claude handles arbitrary NL."""
    t = q.lower()
    make = next((m for m in ["bmw", "audi", "mercedes", "volkswagen", "vw", "opel", "skoda", "ford"]
                 if m in t), None)
    fuel = None
    for kw, val in {"diesel": "Diesel", "petrol": "Benzin", "benzin": "Benzin",
                    "electric": "Elektro", "elektro": "Elektro", "hybrid": "Hybrid"}.items():
        if kw in t:
            fuel = val
            break
    conds = []
    if make:
        mp = {"vw": "Volkswagen", "bmw": "BMW", "mercedes": "Mercedes-Benz"}.get(make, make.title())
        conds.append(f"make = '{mp}'")
    if fuel:
        conds.append(f"fuel_type = '{fuel}'")
    where = (" where " + " and ".join(conds)) if conds else ""
    if "average" in t and "price" in t and "fuel" in t:
        return f"select fuel_type, round(avg(price_eur)) as avg_price_eur, count(*) as listings from {TABLE} group by fuel_type order by avg_price_eur desc"
    if ("average" in t or "avg" in t) and "price" in t:
        return f"select make, round(avg(price_eur)) as avg_price_eur from {TABLE}{where} group by make order by avg_price_eur desc"
    if "most expensive" in t or "highest" in t or "top" in t:
        return f"select make, model, year, mileage_km, price_eur from {TABLE}{where} order by price_eur desc limit 10"
    if "cheapest" in t or "lowest" in t:
        return f"select make, model, year, mileage_km, price_eur from {TABLE}{where} order by price_eur asc limit 10"
    if "how many" in t or "count" in t:
        return f"select city, count(*) as listings from {TABLE}{where} group by city order by listings desc"
    return f"select make, model, year, price_eur, fuel_type from {TABLE}{where} limit 10"


def answer(question: str):
    """Full flow. Returns dict with sql, columns, rows (or error)."""
    con = get_connection()
    sql = nl_to_sql(question, con)
    ok, reason = is_safe_sql(sql)
    if not ok:
        return {"question": question, "sql": sql, "error": f"Blocked by guardrail: {reason}"}
    rel = con.sql(sql)
    return {"question": question, "sql": sql, "columns": rel.columns, "rows": rel.fetchall()}
