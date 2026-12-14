"""Build the fixed public RFC9496 and positive BIP340/Schnorr448 fixture file.
No private fields, signing, transaction or network interfaces.
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import gold06

f = gold06.fixtures()
assert [len(f[k]) for k in ("multiples", "invalid", "derivation", "schnorr448")] == [16, 21, 7, 2]
rows = [("G", v) for v in f["multiples"]]
rows += [("I", v) for v in f["invalid"]]
rows += [("D", *v) for v in f["derivation"]]
rows += [("S", *v) for v in f["schnorr448"]]
# Public fields only from pinned BIP340 CSV rows 0 and 1.
rows += [
 ("K", "F9308A019258C31049344F85F89D5229B531C845836F99B08601F113BCE036F9",
  "00"*32, "E907831F80848D1069A5371B402410364BDF1C5F8307B0084C55F1CE2DCA821525F66A4A85EA8B71E482A74F382D2CE5EBEEE8FDB2172F477DF4900D310536C0"),
 ("K", "DFF1D77F2A671C5F36183726DB2341BE58FEAE1DA2DECED843240F7B502BA659",
  "243F6A8885A308D313198A2E03707344A4093822299F31D0082EFA98EC4E6C89",
  "6896BD60EEAE296DB48A229FF71DFE071BDE413E6D43F917DC8DCF8C78DE33418906D11AC976ABCCB20B091292BFF4EA897EFCB639EA871CFA95F6DE339E4B0A"),
]
assert len(rows) == 48
for row in rows:
    fields = [bytes.fromhex(x) for x in row[1:]]
    assert list(map(len,fields)) == {"G":[56],"I":[56],"D":[112,56],"S":[56,32,112],"K":[32,32,64]}[row[0]]
print("\n".join(" ".join(row) for row in rows))
