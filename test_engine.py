# -*- coding: utf-8 -*-
"""Smoke test: NL->SQL->execute works (mock mode) and the guardrail blocks writes."""
from engine import answer, is_safe_sql

QUESTIONS = [
    "What is the average price by fuel type?",
    "Show me the 10 most expensive BMWs",
    "How many listings are there per city?",
    "Which are the cheapest diesel cars?",
]

print("=== NL -> SQL -> result (mock mode) ===")
for q in QUESTIONS:
    res = answer(q)
    print(f"\nQ: {q}")
    print(f"SQL: {res['sql']}")
    if "error" in res:
        print("ERROR:", res["error"])
    else:
        print("cols:", res["columns"])
        for r in res["rows"][:3]:
            print("   ", r)

print("\n=== Guardrail unit checks ===")
cases = [
    ("select * from cars limit 5", True),
    ("drop table cars", False),
    ("select 1; delete from cars", False),
    ("update cars set price_eur = 0", False),
    ("with t as (select * from cars) select * from t", True),
]
allp = True
for sql, expected in cases:
    ok, reason = is_safe_sql(sql)
    status = "PASS" if ok == expected else "FAIL"
    allp &= (ok == expected)
    print(f"  [{status}] allowed={ok:<5} expected={expected:<5} :: {sql[:45]}  ({reason})")
print("\nGuardrail:", "ALL PASS" if allp else "FAILURES PRESENT")
