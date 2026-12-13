"""Corpus, hunt, conjecture contract, reports, scheduler. Run: python3 -m unittest discover -s tests -v"""
import shutil, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "server"))
import amr_core as core, amr_flow as flow

PAPER1 = """On the sum of dependent risks
Abstract. We study the worst-case value of the sum of random variables with given marginals.
Section 3. Main results. Theorem 1 gives a sharp bound when the marginals are decreasing densities.
The bound is attained by a rearrangement of the marginals in the tails of the distributions.
Open problem. It remains open whether the bound of Theorem 1 holds for marginals that are not unimodal,
and whether the extremal dependence is unique in the general case. We conjecture that uniqueness fails
for non-monotone densities with at least three components.
Section 4. Examples with numerical computation of the bounds for the Pareto family.
""" + "filler line about nothing in particular\n" * 30 + "References\n[1] A. Author. Something. 2010.\nIt remains open whether this reference line should be ignored.\n"
PAPER2 = "Elicitability of risk measures\n" + "Some text about scoring rules and their properties in decision theory.\n" * 25 + "The question is left open for future work on whether the functional admits a strictly consistent scoring rule.\n"
QUOTE = "It remains open whether the bound of Theorem 1 holds for marginals that are not unimodal"


class F(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.src = tempfile.mkdtemp()
        (Path(self.src) / "2020_paper_one.txt").write_text(PAPER1.replace("filler line about nothing in particular\n" * 30, "filler line about nothing in particular\n" * 30) + "x" * 200)
        (Path(self.src) / "2021_paper_two.txt").write_text(PAPER2 + "x" * 200)
        core.init(self.d, "demo", "toy"); flow.corpus_add(self.d, self.src)

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True); shutil.rmtree(self.src, ignore_errors=True)

    def conj(self, label="c1", channel="H", quote=QUOTE, **kw):
        a = dict(statement="The bound holds for all marginals with densities, unimodal or not.", channel=channel,
                 sources=[{"file": "2020_paper_one", "line": 5, "quote": quote}],
                 obstruction="The standard argument rearranges tails monotonically; it breaks for non-monotone densities.",
                 partial_result="Established for two components with a bimodal density by exact computation.",
                 falsification="Searched 10^4 random discrete marginals with exact LP; no violation, nearest miss 0.3%.",
                 criteria=["resolves_open_problem", "identifies_boundary"], difficulty="hard")
        a.update(kw)
        return flow.propose_conjecture(self.d, label, **a)

    def test_search_and_citation(self):
        h = flow.corpus_search(self.d, "unimodal marginals bound")["hits"]
        self.assertTrue(h and h[0]["file"] == "2020_paper_one")
        self.assertTrue(flow.verify_citation(self.d, "2020_paper_one", 5, QUOTE)["ok"])
        self.assertFalse(flow.verify_citation(self.d, "2020_paper_one", 5, "The bound holds for every marginal whatsoever without exception")["ok"])
        self.assertFalse(flow.verify_citation(self.d, "2020_paper_one", 5, "short")["ok"])

    def test_line_numbers_agree_with_grep(self):
        (Path(self.src) / "2022_formfeed.txt").write_text("title line of the paper with enough characters\n\fsecond page line one\nIt remains open whether the quick brown fox converges.\n" + "x" * 300)
        flow.corpus_add(self.d, self.src)
        n = [i for i, l in enumerate((Path(self.d) / "corpus/text/2022_formfeed.txt").read_text().split("\n"), 1) if "quick brown fox" in l][0]
        self.assertEqual(n, 3)
        self.assertTrue(flow.verify_citation(self.d, "2022_formfeed", n, "It remains open whether the quick brown fox converges")["ok"])

    def test_hunt_finds_open_problems_and_skips_references(self):
        r = flow.hunt(self.d)
        docs = {(c["doc"]) for c in r["candidates"]}
        self.assertEqual(docs, {"2020_paper_one", "2021_paper_two"})
        self.assertTrue(all(c["line"] < 30 for c in r["candidates"] if c["doc"] == "2020_paper_one"))   # reference-list line ignored
        self.assertEqual(flow.hunt(self.d)["new"], 0)                                                     # idempotent
        cid = r["candidates"][0]["id"]
        with self.assertRaises(core.AmrError):
            flow.candidate_decide(self.d, cid, "accepted")
        flow.candidate_decide(self.d, cid, "rejected", "too vague")
        self.assertEqual(len(flow.candidates(self.d, "rejected")), 1)

    def test_conjecture_contract(self):
        with self.assertRaises(core.AmrError): self.conj(quote="It remains open whether this sentence exists anywhere at all")   # fabricated
        with self.assertRaises(core.AmrError): self.conj(criteria=["resolves_open_problem"])
        with self.assertRaises(core.AmrError): self.conj(difficulty="easy")
        with self.assertRaises(core.AmrError): self.conj(obstruction="too short")
        with self.assertRaises(core.AmrError): self.conj(channel="O")
        with self.assertRaises(core.AmrError):                                                     # H needs a source that says 'open'
            self.conj(quote="Theorem 1 gives a sharp bound when the marginals are decreasing densities")
        self.conj(channel="F", quote="Theorem 1 gives a sharp bound when the marginals are decreasing densities", label="c2")
        self.conj()

    def test_full_lifecycle_through_scheduler(self):
        self.conj()
        t = flow.next_tasks(self.d)["tasks"]
        self.assertEqual([x["role"] for x in t], ["literature_scout"]); self.assertIn("```json", t[0]["brief"]); self.assertIn("2020_paper_one:5", t[0]["brief"])
        with self.assertRaises(core.AmrError): core.freeze(self.d, "c1", "owner")                  # prior art first
        flow.record_prior_art(self.d, "c1", "novel", ["unimodal marginals worst case sum"], ["worst-case sum marginals unimodal"], notes="no hit")
        self.assertEqual([x["role"] for x in flow.next_tasks(self.d)["tasks"]], ["attacker"])
        with self.assertRaises(core.AmrError): flow.submit_report(self.d, "c1", "attacker", "A1", "survives", not_checked=["n>3"])   # needs commands
        flow.submit_report(self.d, "c1", "attacker", "A1", "survives", checked=["LP n<=3"], not_checked=["n>3"], commands=["python att.py"])
        g = flow.next_tasks(self.d); self.assertEqual(g["tasks"], []); self.assertIn("freeze", g["gates"][0]["what"])
        core.freeze(self.d, "c1", "owner")
        roles = [x["role"] for x in flow.next_tasks(self.d)["tasks"]]; self.assertEqual(roles, ["explorer"] * 3)
        for i, m in enumerate(flow.EXPLORER_METHODS[:3]):
            flow.submit_report(self.d, "c1", "explorer", f"E{i}", "promising", method=m)
        self.assertEqual([x["role"] for x in flow.next_tasks(self.d)["tasks"]], ["prover"])
        pf = Path(self.d) / "proof.tex"; pf.write_text("proof v1")
        flow.attach_proof(self.d, "c1", str(pf), "P1")
        self.assertEqual({x["role"] for x in flow.next_tasks(self.d)["tasks"]}, {"referee_line", "referee_reconstruction"})
        with self.assertRaises(core.AmrError): flow.submit_report(self.d, "c1", "referee_line", "P1", "accept", not_checked=["x"])      # prover cannot referee
        with self.assertRaises(core.AmrError): flow.submit_report(self.d, "c1", "referee_line", "R1", "accept")                     # no not_checked
        with self.assertRaises(core.AmrError): flow.submit_report(self.d, "c1", "referee_line", "R1", "reject", not_checked=["x"])  # defect unnamed
        flow.submit_report(self.d, "c1", "referee_line", "R1", "accept", checked=["all steps"], not_checked=["numerics"])
        with self.assertRaises(core.AmrError): core.set_status(self.d, "c1", "status", "model-refereed")                              # only one kind so far
        r = flow.submit_report(self.d, "c1", "referee_reconstruction", "R2", "accept", not_checked=["n>4"], commands=["python rebuild.py"])
        self.assertTrue(r["refereed_ok"])
        core.set_status(self.d, "c1", "status", "model-refereed", evidence="two referees")
        self.assertEqual([x["role"] for x in flow.next_tasks(self.d)["tasks"]], ["lean_worker"])
        pf.write_text("proof v2"); flow.attach_proof(self.d, "c1", str(pf), "P1")                  # new version: reports are stale
        self.assertEqual({x["role"] for x in flow.next_tasks(self.d)["tasks"]}, {"referee_line", "referee_reconstruction"})

    def test_known_prior_art_stops_the_claim(self):
        self.conj()
        flow.record_prior_art(self.d, "c1", "known", ["unimodal marginals bound"], [], web_unavailable_reason="offline test")
        with self.assertRaises(core.AmrError): core.freeze(self.d, "c1", "owner")
        self.assertEqual(flow.next_tasks(self.d)["gates"][0]["gate"], "owner")
        with self.assertRaises(core.AmrError): core.close_claim(self.d, "c1", "known", "")
        core.close_claim(self.d, "c1", "known in the literature", "owner", attribution="corpus file 2020_paper_one")
        nt = flow.next_tasks(self.d); self.assertEqual(nt["tasks"] + nt["gates"], [])
        self.assertIn("c1", core.summary(self.d)["closed"])

    def test_attacker_proof_routes_to_referees(self):
        self.conj()
        flow.record_prior_art(self.d, "c1", "novel", ["bound"], ["bound unimodal"])
        flow.submit_report(self.d, "c1", "attacker", "A1", "proved", not_checked=["x"], commands=["python a.py"])
        g = flow.next_tasks(self.d)["gates"][0]["what"]
        self.assertIn("PROOF", g); self.assertIn("referees", g)

    def test_prior_art_needs_web_or_reason(self):
        self.conj()
        with self.assertRaises(core.AmrError): flow.record_prior_art(self.d, "c1", "novel", ["bound"], [])

if __name__ == "__main__":
    unittest.main()
