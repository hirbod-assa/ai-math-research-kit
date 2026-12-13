"""Rule enforcement tests (no MCP needed). Run: python3 -m unittest discover -s tests -v"""
import json, os, shutil, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "server"))
import amr_core as core

LAKE = os.environ.get("AMR_TEST_LAKE_DIR", "")   # a Lean project dir enables the compile tests
GOOD = '/-!\n# claim t1\nThe statement in words; every Lean definition against the printed one: none, only Nat.\n-/\ntheorem t1 : 1 + 1 = 2 := by decide\n'
BAD = '/-!\n# header header header header header header header header\n-/\ntheorem t2 : 1 = 1 := by sorry\n'
TRICK = '/-!\n# header header header header header header header header\n-/\n-- sorry is only in a comment\ntheorem t3 : 2 = 2 := by decide\n/- axiom nothing -/\ndef s := "native_decide"\n'


class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        core.init(self.d, "demo", "toy field")
        core.add_claim(self.d, "a:t1", "theorem", "1+1=2", "F", title="Sum", area="Arithmetic")

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def lean(self, name, src):
        p = Path(self.d) / name
        p.write_text(src)
        return str(p)

    def test_channel_required(self):
        with self.assertRaises(core.AmrError):
            core.add_claim(self.d, "x", "lemma", "s", "Z")

    def test_frozen_statement_needs_owner(self):
        core.freeze(self.d, "a:t1", "owner", waive_prior_art_reason="toy")
        with self.assertRaises(core.AmrError):
            core.change_statement(self.d, "a:t1", "1+1=3")
        with self.assertRaises(core.AmrError):
            core.change_statement(self.d, "a:t1", "1+1=3", owner_approved=True)       # no name
        core.change_statement(self.d, "a:t1", "1+1=2 (n>=0)", owner_approved=True, approved_by="owner", reason="hypothesis made explicit")
        db = json.loads((Path(self.d) / ".amr/claims.json").read_text())
        self.assertEqual(len(db["claims"]["a:t1"]["versions"]), 2)

    def test_static_scan_ignores_comments_and_strings(self):
        r = core.lean_audit(self.d, "a:t1", self.lean("t3.lean", TRICK))
        self.assertEqual(r["forbidden_found"], [])
        r = core.lean_audit(self.d, "a:t1", self.lean("t2.lean", BAD))
        self.assertEqual(r["forbidden_found"], ["sorry"])
        self.assertFalse(r["ok"])

    def test_full_refused_without_audit(self):
        core.freeze(self.d, "a:t1", "owner", waive_prior_art_reason="toy")
        with self.assertRaises(core.AmrError):
            core.set_status(self.d, "a:t1", "verdict", "FULL", rebuilt_by_lead=True, statement_compared=True)

    def test_static_only_never_reaches_full(self):
        core.freeze(self.d, "a:t1", "owner", waive_prior_art_reason="toy")
        core.lean_audit(self.d, "a:t1", self.lean("t1.lean", GOOD))            # compile=False: ok stays False
        with self.assertRaises(core.AmrError):
            core.set_status(self.d, "a:t1", "verdict", "FULL", rebuilt_by_lead=True, statement_compared=True)

    @unittest.skipUnless(LAKE, "set AMR_TEST_LAKE_DIR to a Lean project to run compile tests")
    def test_full_path_with_compile(self):
        core.freeze(self.d, "a:t1", "owner", waive_prior_art_reason="toy")
        r = core.lean_audit(self.d, "a:t1", self.lean("t1.lean", GOOD), theorems=["t1"], compile=True, lake_dir=LAKE)
        self.assertTrue(r["ok"], r)
        with self.assertRaises(core.AmrError):
            core.set_status(self.d, "a:t1", "verdict", "FULL", rebuilt_by_lead=True)                  # no comparison
        with self.assertRaises(core.AmrError):
            core.set_status(self.d, "a:t1", "verdict", "FULL", statement_compared=True)               # no rebuild
        core.set_status(self.d, "a:t1", "verdict", "FULL", rebuilt_by_lead=True, statement_compared=True)
        # a change after freeze clears the verdict
        core.change_statement(self.d, "a:t1", "1+1=2 and 2+2=4", owner_approved=True, approved_by="owner")
        self.assertIsNone(core.summary(self.d)["by_verdict"].get("FULL"))

    @unittest.skipUnless(LAKE, "set AMR_TEST_LAKE_DIR to a Lean project to run compile tests")
    def test_sorry_compiles_but_fails_audit(self):
        r = core.lean_audit(self.d, "a:t1", self.lean("t2.lean", BAD), theorems=["t2"], compile=True, lake_dir=LAKE)
        self.assertFalse(r["ok"]); self.assertEqual(r["forbidden_found"], ["sorry"])

    def test_refuted_and_verified_word(self):
        with self.assertRaises(core.AmrError):
            core.set_status(self.d, "a:t1", "verdict", "REFUTED")
        with self.assertRaises(core.AmrError):
            core.set_status(self.d, "a:t1", "status", "model-refereed", evidence="verified by two referees")
        with self.assertRaises(core.AmrError):
            core.set_status(self.d, "a:t1", "verdict", "CONDITIONAL")                                  # needs the hypothesis

    def test_cost_and_cheap_first(self):
        c = core.cost([{"role": "lean", "tier": "opus-5-5", "input": 1_000_000, "output": 1_000_000, "cache_write": 1_000_000, "cache_read": 10_000_000}])
        self.assertAlmostEqual(c["total_usd"], 4 + 20 + 5 + 2, places=2)
        self.assertTrue(core.try_cheap_first(0.05, 0.12, 7.4)["cheap_first_pays"])
        self.assertFalse(core.try_cheap_first(0.5, 5.0, 7.4)["cheap_first_pays"] is False and False)  # r=0.68 > p? 0.5<0.68 -> not pays
        self.assertFalse(core.try_cheap_first(0.5, 5.0, 7.4)["cheap_first_pays"])

    def test_briefs_and_boxes_and_scan(self):
        b = core.brief("referee_line", document="note.tex", problem="P1")
        self.assertIn("ROLE: referee (line by line)", b); self.assertIn("13. If the same passage", b)
        self.assertEqual(len(core.briefs_available()), 12)
        r = core.paper_boxes(self.d)
        self.assertEqual(r["boxes"], 1)
        (Path(self.d) / "paper" / "x.tex").write_text("As Smith showed, ...\n")
        (Path(self.d) / "paper" / "refs.bib").write_text("@article{k, author={Smith}}\n")
        s = core.anonymity_scan(str(Path(self.d) / "paper"), ["Smith"])
        self.assertEqual(s["n_hits"], 1); self.assertEqual(s["hits"][0]["file"], "x.tex")

    def test_summary(self):
        s = core.summary(self.d)
        self.assertEqual(s["claims"], 1); self.assertEqual(s["frozen"], 0)

if __name__ == "__main__":
    unittest.main()
