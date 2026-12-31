"""Write every sample's decision to outputs/: a summary table, readable reports and raw JSON."""
import csv
import json

from invoice_flow.pipeline import ROOT, process

OUT = ROOT / "outputs"
STATE = {"pass": "Passed", "warn": "Note", "fail": "FAILED", "not_run": "Not run", "na": "Not needed"}


def report(r):
    lines = [f"# {r['file']}: {r['decision']}", "", r["headline"], "",
             f"Vendor: {r['vendor'] or 'not identified'}. PO: {r['po'] or 'none'}"
             f"{' (inferred)' if r['po_inferred'] else ''}. Read by {r['method']}.", ""]
    if r["actions"]:
        lines += ["## What happens next", ""] + [f"- **{a['owner']}:** {a['action']}" for a in r["actions"]] + [""]
    for m in r["messages"]:
        lines += [f"## Draft message to {m['to']}", "", f"Subject: {m['subject']}", "", "```", m["body"], "```", ""]
    lines += ["## Checks", ""]
    for c in r["checks"]:
        lines.append(f"- **{c['title']}** [{STATE[c['status']]}] {c['reason']}")
        lines += [f"    - {e}" for e in c["evidence"]]
    lines += ["", "## Extracted fields", "", "| Field | Value | Read from |", "|---|---|---|"]
    lines += [f"| {k.replace('_', ' ')} | {'not found' if v['value'] is None else v['value']} | "
              f"{(v['source'] or '').replace('|', '/')} |" for k, v in r["fields"].items()]
    return "\n".join(lines) + "\n"


def main():
    OUT.mkdir(exist_ok=True)
    rows = []
    for path in sorted((ROOT / "samples").glob("*.pdf")):
        r = process(path)
        (OUT / f"{path.stem}.md").write_text(report(r), encoding="utf-8")
        (OUT / f"{path.stem}.json").write_text(json.dumps(r, indent=2), encoding="utf-8")
        rows.append([r["file"], r["decision"], r["vendor"], r["po"], r["invoice"]["gross"], r["headline"]])
    with open(OUT / "summary.csv", "w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh)
        writer.writerow(["invoice", "decision", "vendor", "po", "amount_inr", "reason"])
        writer.writerows(rows)
    for row in rows:
        print(row[0], row[1])


if __name__ == "__main__":
    main()
