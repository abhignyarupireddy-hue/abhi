"""Drafts for the people who have to act. Nothing is sent; a person copies what they want."""

OPENING = {
    "Vendor": "Hello,\n\nWe cannot process your invoice yet.",
    "Procurement": "Hi Procurement,\n\nThis invoice needs your decision.",
    "Receiving": "Hi Receiving,\n\nPlease check a delivery for us.",
    "AP team": "Hi team,\n\nThis invoice needs a look.",
    "AP lead": "Hi,\n\nPlease look at this before any payment is made.",
}


def draft(result):
    """One message per person who has to act, built only from the findings."""
    number = result["fields"]["invoice_no"]["value"]
    name = f"invoice {number}" if number else f"the invoice in {result['file']} (no number on it)"
    vendor = result["vendor"] or "an unrecognised vendor"
    date = result["invoice"]["date"]
    about = f"{name} from {vendor}" + (f", dated {date}" if date else "")
    out = []

    def add(to, reasons, asks):
        body = [OPENING[to], "", f"Invoice: {about}", f"PO: {result['po'] or 'none matched'}", ""]
        body += [f"- {x}" for x in reasons] + ["", "What we need:"] + [f"- {x}" for x in asks] + ["", "Thank you,", "Accounts Payable"]
        out.append({"to": to, "subject": f"{result['decision'].title()}: {name}, {vendor}", "body": "\n".join(map(str, body))})

    failed = [c for c in result["checks"] if c["status"] == "fail"]
    for to in dict.fromkeys(c["owner"] for c in failed):
        mine = [c for c in failed if c["owner"] == to]
        add(to, [c["reason"] for c in mine], [c["action"] for c in mine])
    # A rejection also has to reach the vendor. Internal findings stay internal.
    if result["decision"] == "REJECT":
        duplicate = any(c["key"] == "duplicate" for c in failed)
        add("Vendor", ["Our records show this invoice has already been billed." if duplicate
                       else "We are not able to pay this invoice."],
            ["No action is needed if this was sent in error. Otherwise, reply with the supporting details."])
    return out
