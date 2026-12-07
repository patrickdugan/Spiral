"""Read-only evidence validation for the Spiral formal specification.

The fixture JSON files are parsed as historical receipts, never executed.
No transaction bytes, cryptographic proof bytes, keys or node calls are used.
"""
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import quote
import hashlib
import json

HERE = Path(__file__).resolve().parent


def git_blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def load_sources(ledger):
    out = {}
    for pin in ledger["source_pins"]:
        url = "https://raw.githubusercontent.com/patrickdugan/Spiral/" + pin["ref"] + "/" + quote(pin["path"], safe="/")
        with urlopen(url, timeout=30) as response:
            data = response.read()
        if git_blob(data) != pin["blob"]:
            raise ValueError("source pin mismatch: " + pin["id"])
        out[pin["id"]] = data.decode("utf-8")
    return out


def require(ok, label):
    if not ok:
        raise ValueError(label)


def audit_circle(c):
    require(c["status"] == "success", "circle receipt status")
    require(c["real_proof_generated"] is True, "real proof fixture")
    n = c["linked_core_transitions"]
    require(n == 72 and c["consecutive_outpoint_and_spent_output_checks"] == n - 1, "stage links")
    require(c["accepted_as_expected"] + c["rejected_as_expected"] == c["total_vectors"] == 223, "verdict count")
    require(c["real_stage_vectors"] + c["isolated_binding_controls"] == c["total_vectors"], "vector scope")
    require(c["terminal_value_sats"] + n*c["fee_per_transition_sats"] == c["start_value_sats"], "fee accounting")
    require(c["maximum_initial_stack_items"] <= 1000, "initial stack ceiling")
    return {"stages": n, "links": n-1, "vectors": c["total_vectors"],
            "wrapper_script_bytes": c["sum_contract_script_bytes"]-c["compiled_upstream_verifier_bytes"],
            "initial_stack_headroom": 1000-c["maximum_initial_stack_items"],
            "aggregate_weight": c["sum_linked_transaction_weight"],
            "terminal_value_sats": c["terminal_value_sats"],
            "complete_block_replay_established": False}


def audit_iob(r):
    require(r["status"] == "passed" and r["network"] == "regtest" and r["peer_count"] == 0, "isolation")
    require(r["approval"]["verification"] == "host-M16", "verification scope")
    require(r["approval"]["consensus_policy"] == "fixed-approved-payout-and-context", "policy scope")
    require(r["served"]["proof"] == "verified", "proof status")
    require(len(r["proof_rejections"]) == r["proof_rejection_count"] == 10, "host refusals")
    require(len(r["consensus_rejections"]) == r["consensus_rejection_count"] == 16, "recorded consensus refusals")
    a = r["approval"]["approval"]
    require(r["payout_sats"] == a["payout_sats"] == r["served"]["payout"]["sats"], "payout consistency")
    require(r["approval"]["reserve_sats"] == a["payout_sats"] + a["mining_fee_sats"], "reserve conservation")
    require(r["positive_controls"]["separately_funded_copy"]["dry_run"]["allowed"] is True, "retain duplicate-approval control")
    require(r["restart_preserved"] is True and r["node_exit_codes"] == [0,0], "restart receipt")
    return {"payout_sats": r["payout_sats"], "host_refusals": 10,
            "consensus_refusals": 16, "host_m16_only": True,
            "separately_funded_copy_accepted": True,
            "global_claim_history_established": False}


def audit(ledger, sources):
    require(set(sources) == {x["id"] for x in ledger["source_pins"]}, "source inventory")
    require("The proof verifier's accepted public digest must be the same digest consumed" in sources["draft"], "proof linkage")
    require("This argument is conditional." in sources["chain"], "conditional chain")
    require("The current fixed-fee fixture contains no recovery branch." in sources["chain"], "availability boundary")
    require("There is no on-chain claim-history update" in sources["iob_readme"], "claim-history boundary")
    nova = json.loads(sources["nova"])
    require(nova["complete_l1_validity_spend_implemented"] is False, "Nova scope")
    require(nova["nova"]["status"] == "success", "native Nova receipt")
    require(ledger["gates"]["production"] == "disabled", "production gate")
    require(ledger["gates"]["circle_block_replay"] == "failed_harness", "block replay boundary")
    return {"schema":"spiral-klvm01-receipt-v1",
            "source_pins_checked":len(sources),
            "circle":audit_circle(json.loads(sources["circle"])),
            "iob":audit_iob(json.loads(sources["iob_receipt"])),
            "nova":{"native_verification_receipt":True,"integrated_l1_proof":False},
            "gates":ledger["gates"],
            "native_experiments_rerun":False,"cryptographic_soundness_proved":False}


if __name__ == "__main__":
    ledger = json.loads((HERE/"evidence-ledger.json").read_text())
    print(json.dumps(audit(ledger,load_sources(ledger)),indent=2))
