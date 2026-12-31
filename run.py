"""Command line: python run.py invoice.pdf [more.pdf ...] [--json]"""
import json
import sys

from invoice_flow.pipeline import process

MARK = {"pass": "ok  ", "warn": "warn", "fail": "FAIL", "not_run": "skip", "na": "n/a "}


def main(argv):
    paths = [a for a in argv if not a.startswith("--")]
    if not paths:
        print(__doc__)
        return 2
    for path in paths:
        r = process(path)
        if "--json" in argv:
            print(json.dumps(r, indent=2))
            continue
        print(f"\n{r['file']}  ->  {r['decision']}\n  {r['headline']}")
        print(f"  read by {r['method']}; vendor {r['vendor']}; PO {r['po']}{' (inferred)' if r['po_inferred'] else ''}")
        for c in r["checks"]:
            print(f"  [{MARK[c['status']]}] {c['title']}: {c['reason']}")
        for a in r["actions"]:
            print(f"  -> {a['owner']}: {a['action']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
