"""Marriott Guest FX Service: a standalone currency-exchange API (Exercise 7, optional).

This simulates a third-party provider Marriott might integrate with to show guests
multi-currency pricing. Unlike backend/upstream.py, nothing here is called in-process —
it is a separate, real HTTP service. servers/fx_server.py wraps it as an MCP tool.

Run it on its own, in its own terminal:

    uvicorn services.fx_api:app --port 9000
"""
from __future__ import annotations
from datetime import datetime, timedelta, timezone
from fastapi import FastAPI, HTTPException

app = FastAPI(title="Marriott Guest FX Service")

# Synthetic rates, each currency's value in USD. Not real exchange rates.
RATES_TO_USD = {"USD": 1.0, "GBP": 0.79, "INR": 83.1, "AED": 3.67, "EUR": 0.92}

IST = timezone(timedelta(hours=5, minutes=30), name="IST")


def _as_of() -> str:
    return datetime.now(IST).isoformat(timespec="seconds")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/rates")
def rates():
    """Current rate snapshot, each value expressed as 1 unit of that currency in USD."""
    return {"base": "USD", "rates": RATES_TO_USD, "as_of": _as_of()}


@app.get("/convert")
def convert(amount: float, from_currency: str, to_currency: str):
    """Convert amount from from_currency to to_currency using the snapshot above."""
    frm, to = from_currency.upper(), to_currency.upper()
    if frm not in RATES_TO_USD:
        raise HTTPException(status_code=404, detail=f"unknown currency: {frm}")
    if to not in RATES_TO_USD:
        raise HTTPException(status_code=404, detail=f"unknown currency: {to}")
    if amount < 0:
        raise HTTPException(status_code=422, detail="amount must be >= 0")
    usd = amount / RATES_TO_USD[frm]
    converted = usd * RATES_TO_USD[to]
    rate = RATES_TO_USD[to] / RATES_TO_USD[frm]
    return {
        "amount": amount,
        "from_currency": frm,
        "to_currency": to,
        "converted_amount": round(converted, 2),
        "rate": round(rate, 6),
        "as_of": _as_of(),
    }
