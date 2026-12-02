"""python -m scripts.chaos --latency 5 | --down | --reset"""
import argparse, json
from backend.upstream import CHAOS

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--latency", type=float); ap.add_argument("--down", action="store_true")
    ap.add_argument("--reset", action="store_true")
    a = ap.parse_args(argv)
    CHAOS.parent.mkdir(exist_ok=True)
    state = {"latency_s": 0.0, "down": False}
    if not a.reset:
        if a.latency is not None: state["latency_s"] = a.latency
        if a.down: state["down"] = True
    CHAOS.write_text(json.dumps(state))
    print(f"  upstream chaos -> {state}")

if __name__ == "__main__":
    main()
