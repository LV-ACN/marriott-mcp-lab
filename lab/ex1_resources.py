"""LAB EXERCISE 1 — Resources (10 min).

The PMS server already registers the resource template  pms://properties/{code}
and calls property_detail(code) to build the JSON it returns.

Implement property_detail so that it returns, for a known code (see backend/data.py):
    {"code": "LONCY", "name": ..., "brand": ..., "region": ..., "currency": ...}
Do NOT include the "bar" rate: resources are context the user attaches, and prices
must come from the quote_extension TOOL so they are always fresh.
For an unknown code raise ValueError("unknown property <code>").
"""
from backend import data

def property_detail(code: str) -> dict:
    # TODO(lab-1): implement
    return {"todo": "implement property_detail in lab/ex1_resources.py"}
