#!/usr/bin/env python3
"""A toy end-to-end run of the kit's rules, with no model calls.
  python3 examples/demo-project/run_demo.py [workdir]            # static audit only: shows that FULL is refused
  AMR_LAKE_DIR=/path/to/lean/project python3 examples/demo-project/run_demo.py   # also compiles and reaches FULL
"""
import os, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "server"))
import amr_core as core

d = sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="amr_demo_")
core.init(d, "Demo study", "elementary arithmetic")
core.add_claim(d, "arith:add", "theorem", r"For all natural numbers $a,b$: $a+b=b+a$.", "F", title="Commutativity of addition", area="Arithmetic",
               context="The most basic law of addition.", why="A smoke test of the pipeline.")
core.add_claim(d, "arith:open", "open", "Is every even number >2 a sum of two primes?", "H", title="A stated open question", area="Arithmetic")
core.freeze(d, "arith:add", "owner", waive_prior_art_reason="toy example")

lean = Path(d) / "lean" / "arith_add.lean"
lean.parent.mkdir(exist_ok=True)
lean.write_text("/-!\n# arith:add\nStatement in words: addition of naturals is commutative. Definitions: only Nat.add, as printed.\nNo differences from the printed claim.\n-/\n"
                "theorem arith_add (a b : Nat) : a + b = b + a := Nat.add_comm a b\n")
lake = os.environ.get("AMR_LAKE_DIR", "")
a = core.lean_audit(d, "arith:add", str(lean), theorems=["arith_add"], compile=bool(lake), lake_dir=lake)
print("audit:", a["ok"], "forbidden:", a["forbidden_found"], "axioms:", a["axioms"])
try:
    core.set_status(d, "arith:add", "verdict", "FULL", rebuilt_by_lead=True, statement_compared=True)
    print("verdict FULL recorded")
except core.AmrError as e:
    print("refused (as designed):", e)
try:
    core.change_statement(d, "arith:add", "a+b=b+a for integers")
except core.AmrError as e:
    print("refused (as designed):", e)
print(core.summary(d)["by_verdict"])
print(core.paper_boxes(d))
print("project in", d)
