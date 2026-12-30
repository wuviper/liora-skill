"""Check the page's first and second choices against the local router."""
import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parents[1] / "liora-skill" / "scripts"))
from suggest import Router

file = Path(sys.argv[2]) if len(sys.argv) > 2 else root / "regression.json"
prior = json.loads(file.read_text(encoding="utf-8"))
web = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["heldout"]
router = Router()
if len(web) != len(prior) or not web:
    raise SystemExit("Incomplete replay")
top1 = top2 = words = 0
for i, (a, b) in enumerate(zip(prior, web), 1):
    actual = [b["guide"], b["second"]]
    local = (router.rank(a["request"]) + ["none", "none"])[:2]
    if a["request"] != b["request"] or a["expected"] != b["expected"]:
        raise SystemExit("Input mismatch at row " + str(i))
    if actual != local:
        raise SystemExit("Guide mismatch at row " + str(i))
    label = a["expected"]
    top1 += actual[0] == label
    top2 += actual[0] == label or (label != "none" and label == actual[1])
    words += b["words"]
print(f"{file.name} | {len(prior)} matching routes | Top one {top1} | Top two {top2} | Words {words}")
if file.name == "regression.json" and (len(prior), top1) != (658, 658):
    raise SystemExit("First guide changed in regression set")
