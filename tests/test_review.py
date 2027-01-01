import json
import shutil
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

import app
from invoice_flow.pipeline import ROOT, process


@pytest.fixture
def desk(tmp_path, monkeypatch):
    """A real server on a spare port with throwaway history."""
    monkeypatch.setattr(app, "RUNS", tmp_path / "runs.jsonl")
    monkeypatch.setattr(app, "LABELS", tmp_path / "labels.json")
    monkeypatch.setattr(app, "LEDGER", tmp_path / "ledger.csv")
    server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
    monkeypatch.setattr(app, "PORT", server.server_port)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def post(path, body=None):
        url = f"http://127.0.0.1:{server.server_port}{path}"
        data = json.dumps(body).encode() if body else b""
        try:
            with urllib.request.urlopen(urllib.request.Request(url, data=data, method="POST")) as res:
                return res.status, res.read().decode()
        except urllib.error.HTTPError as err:
            return err.code, err.read().decode()

    def run(name):
        return json.loads(post(f"/api/run?file={name}.pdf")[1].strip().splitlines()[-1])["run"]

    yield post, run
    server.shutdown()
    server.server_close()


YES = {"action": "approve", "reviewer": "Asha", "reason": "PO amendment raised."}


def test_review_needs_a_reason_and_happens_once(desk):
    post, run = desk
    flagged = run("05_total_matches_lines_do_not")
    url = f"/api/review?id={flagged['id']}"
    assert post(url, {**YES, "reason": " "})[0] == 400
    status, body = post(url, YES)
    assert status == 200 and json.loads(body)["recorded"] == "approved"
    assert post(url, YES)[0] == 409
    # The approval is now history: the same invoice is a duplicate.
    assert run("05_total_matches_lines_do_not")["decision"] == "REJECT"


def test_two_copies_cannot_both_be_approved(desk):
    post, run = desk
    first, second = run("07_changed_bank_account"), run("07_changed_bank_account")
    assert post(f"/api/review?id={first['id']}", YES)[0] == 200
    assert post(f"/api/review?id={second['id']}", YES)[0] == 409


def test_held_invoice_can_only_be_rejected(desk):
    post, run = desk
    held = run("06_missing_invoice_number_SCAN")
    url = f"/api/review?id={held['id']}"
    assert post(url, YES)[0] == 409
    assert post(url, {**YES, "action": "reject"})[0] == 200


def test_messages_go_to_the_right_people():
    def to(name):
        return [m["to"] for m in process(ROOT / "samples" / f"{name}.pdf")["messages"]]

    assert to("01_happy_path") == []
    assert to("06_missing_invoice_number_SCAN") == ["Vendor"]
    assert to("07_changed_bank_account") == ["AP lead"]  # never reply to a possibly forged invoice
    assert to("03b_disguised_duplicate") == ["AP team", "Vendor"]


def test_money_flagged_is_not_double_counted():
    assert process(ROOT / "samples" / "02_split_po_overbill_SCAN.pdf")["at_risk"] == "36000.00"
    assert process(ROOT / "samples" / "05_total_matches_lines_do_not.pdf")["at_risk"] == "30000.00"


def test_correction_is_learned_for_that_vendor_only(desk):
    sample = lambda n: ROOT / "samples" / f"{n}.pdf"
    first = process(sample("08_new_label_ref_no"), app.database())
    assert first["decision"] == "HOLD"
    run = app.new_run("08_new_label_ref_no.pdf", first)
    assert app.teach(run["id"], "PO Number")[0] == 400
    assert app.teach(run["id"], "Wrong words")[0] == 400 and not app.labels()
    status, updated = app.teach(run["id"], "Ref No")
    assert status == 200 and updated["decision"] == "APPROVE" and updated["invoice_no"] == "SFS-3001"
    later = process(sample("09_same_vendor_next_month"), app.database())
    assert later["decision"] == "APPROVE" and later["fields"]["invoice_no"]["value"] == "SFS-3045"
    assert process(sample("06_missing_invoice_number_SCAN"), app.database())["decision"] == "HOLD"
