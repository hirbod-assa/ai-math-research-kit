import json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "server"))
import amr_core as core, amr_flow as flow
sys.path.insert(0, str(ROOT / "tests"))
from test_flow import PAPER1, QUOTE

class D(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); src = tempfile.mkdtemp(); (Path(src) / "2020_paper_one.txt").write_text(PAPER1 + "x" * 200)
        core.init(self.d, "demo", "toy"); flow.corpus_add(self.d, src)
        flow.propose_conjecture(self.d, "c1", "The bound holds for non-unimodal marginals.", "H", [{"file": "2020_paper_one", "line": 5, "quote": QUOTE}],
            "The standard argument rearranges tails monotonically; it breaks for non-monotone densities.", "Established for two components by exact computation.",
            "Searched 10^4 random discrete marginals with exact LP; no violation found at all.", ["resolves_open_problem", "identifies_boundary"], "hard")
    def run_driver(self, *extra, tamper=False):
        stub = f"{sys.executable} {ROOT/'tests'/'stub_worker.py'}" + (" TAMPER" if tamper else "")
        return subprocess.run([sys.executable, str(ROOT / "scripts" / "run_headless.py"), self.d, "--worker-cmd", stub, *extra], capture_output=True, text=True)
    def test_dry_run_spends_nothing(self):
        r = self.run_driver(); self.assertIn("DRY RUN", r.stdout); self.assertEqual(core.summary(self.d)["claims"], 1)
        self.assertIsNone(json.loads((Path(self.d) / ".amr/claims.json").read_text())["claims"]["c1"]["prior_art"])
    def test_rounds_run_until_the_owner_gate(self):
        r = self.run_driver("--go", "--rounds", "3", "--max-tasks", "5")
        self.assertIn("ok literature_scout", r.stdout); self.assertIn("ok attacker", r.stdout); self.assertIn("GATE [owner]", r.stdout)
        c = json.loads((Path(self.d) / ".amr/claims.json").read_text())["claims"]["c1"]
        self.assertEqual(c["prior_art"]["conclusion"], "novel"); self.assertEqual(c["reports"][0]["verdict"], "survives"); self.assertFalse(c["frozen"])
        core.freeze(self.d, "c1", "owner")                                                                  # the owner gate stays human
        r = self.run_driver("--go", "--rounds", "4", "--max-tasks", "5")
        self.assertIn("ok prover", r.stdout, r.stdout + r.stderr)
        c = json.loads((Path(self.d) / ".amr/claims.json").read_text())["claims"]["c1"]
        self.assertTrue(core.refereed_ok(c), r.stdout)
    def test_worker_that_never_exits_does_not_hang(self):
        import time
        t0 = time.time()
        r = subprocess.run([sys.executable, str(ROOT / "scripts" / "run_headless.py"), self.d, "--go", "--worker-cmd", f"{sys.executable} {ROOT/'tests'/'stub_hang.py'}"],
                           capture_output=True, text=True, timeout=60)
        self.assertLess(time.time() - t0, 30, r.stdout + r.stderr)
        self.assertIn("ok literature_scout", r.stdout, r.stdout + r.stderr)
        self.assertIn("ended by result event", (Path(self.d) / ".amr/ledger.md").read_text())

    def test_force_role_needs_frozen_and_runs(self):
        r = self.run_driver("--go", "--force-role", "prover", "--labels", "c1")
        self.assertNotEqual(r.returncode, 0); self.assertIn("freeze", r.stderr + r.stdout)
        flow.record_prior_art(self.d, "c1", "novel", ["bound"], ["bound"]); core.freeze(self.d, "c1", "owner")
        r = self.run_driver("--go", "--force-role", "prover", "--labels", "c1")
        self.assertIn("ok prover", r.stdout, r.stdout + r.stderr)
        self.assertIn("lead override", (Path(self.d) / ".amr/ledger.md").read_text())

    def test_tamper_aborts(self):
        r = self.run_driver("--go", tamper=True); self.assertNotEqual(r.returncode, 0); self.assertIn("ABORT", r.stderr + r.stdout)
if __name__ == "__main__":
    unittest.main()
