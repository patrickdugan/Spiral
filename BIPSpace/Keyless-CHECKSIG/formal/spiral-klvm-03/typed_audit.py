"""Read-only typed layout audit. Logical integers only, not Script execution."""
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import quote
from itertools import product
import hashlib
import json
import re

HERE = Path(__file__).resolve().parent
P = 2147483647
WIDTHS = {"m31": 1, "cm31": 2, "qm31": 4}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_sources(ledger):
    out = {}
    for pin in ledger["source_pins"]:
        url = "https://raw.githubusercontent.com/" + pin["repo"] + "/" + pin["ref"] + "/" + quote(pin["path"], safe="/")
        with urlopen(url, timeout=30) as f:
            raw = f.read()
        require(hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == pin["blob"],
                "source identity: " + pin["id"])
        src = raw.decode()
        require(all(a in src for a in pin["anchors"]), "source anchors: " + pin["id"])
        out[pin["id"]] = src
    return out


def source_layout(src):
    match = re.search(r"fn variables\(&self\)\s*->\s*Vec<usize>\s*\{\s*vec!\[(.*?)\]\s*\}", src, flags=re.S)
    require(match is not None, "unrecognized BVar layout")
    return [x.strip() for x in match.group(1).split(",") if x.strip()]


def encode(kind, values):
    require(kind in WIDTHS and len(values) == WIDTHS[kind], "logical width")
    require(all(type(x) is int and 0 <= x < P for x in values), "logical field range")
    return tuple(reversed(values))


def decode(kind, coordinates):
    # Same permutation is its own inverse for these specific layouts.
    # This is a logical reference model; no byte parsing is performed.
    return encode(kind, coordinates)


def layout_audit():
    cases = 0
    for kind, width in WIDTHS.items():
        seen = set()
        for values in product((0, 1, P-1), repeat=width):
            encoded = encode(kind, values)
            require(decode(kind, encoded) == values, "roundtrip")
            require(encoded not in seen, "coordinate collision")
            seen.add(encoded)
            cases += 1
    return {"logical_roundtrips": cases, "mismatches": 0}


def audit(ledger, sources):
    require(set(sources) == {x["id"] for x in ledger["source_pins"]}, "source inventory")
    layouts = {}
    for kind in WIDTHS:
        layouts[kind] = source_layout(sources[kind])
        require(layouts[kind] == ledger["logical_layout"][kind], "source layout changed")
        require(len(layouts[kind]) == WIDTHS[kind], "source width")
    require("unrestrained hint" in sources["script_plonk"], "testing boundary")
    require("TODO: Create Air instance independently." in sources["native_plonk"], "native AIR boundary")
    require("Check claimed sum against first and last instances." in sources["native_plonk"], "public boundary TODO")
    require(ledger["gate_status"]["production"] == "disabled", "production gate")
    return {"schema": "spiral-klvm03-receipt-v1", "source_pins_checked": len(sources),
            "source_anchors_checked": sum(len(x["anchors"]) for x in ledger["source_pins"]),
            "source_layout": layouts, "logical_model": layout_audit(),
            "explicit_public_boundary_limitation": True,
            "native_fixtures_rerun": False, "runtime_byte_refinement_proved": False,
            "cryptographic_soundness_proved": False, "gate_status": ledger["gate_status"]}


if __name__ == "__main__":
    ledger = json.loads((HERE / "source-ledger.json").read_text())
    print(json.dumps(audit(ledger, read_sources(ledger)), indent=2))
