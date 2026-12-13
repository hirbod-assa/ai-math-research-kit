"""MCP server `amr`: the rules of the AI-assisted mathematical research method as tools.
Run: bash server/run.sh   (creates a private venv with the `mcp` package on first use)."""
from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mcp.server.fastmcp import FastMCP
import amr_core as core
import amr_flow as flow

mcp = FastMCP("amr", instructions=(
    "Tools for running an AI-assisted mathematical research project. They enforce the method's rules: frozen statements "
    "change only with owner approval; FULL needs a passed Lean audit, a lead rebuild and a statement comparison; "
    "'verified' is reserved for machine-checked code. A tool that refuses is telling you which rule you would break."))


def _wrap(fn, *a, **k):
    try:
        return fn(*a, **k)
    except core.AmrError as e:
        return {"error": str(e)}


@mcp.tool()
def amr_init(path: str, title: str, field: str, owner: str = "owner") -> dict:
    """Create a project folder (.amr registry and ledger, corpus/, themes/, teams/, lean/, paper/)."""
    return _wrap(core.init, path, title, field, owner)

@mcp.tool()
def amr_add_claim(path: str, label: str, kind: str, statement: str, channel: str, title: str = "", area: str = "",
                  family: str = "", status: str = "claimed-unrefereed", context: str = "", why: str = "") -> dict:
    """Register a claim. kind: theorem|proposition|lemma|corollary|example|remark|open. channel: H hunted in the literature,
    F formulated by the project, O supplied by the owner (record it when the problem is created; papers must not blur H and F)."""
    return _wrap(core.add_claim, path, label, kind, statement, channel, title, area, family, status, context, why)

@mcp.tool()
def amr_freeze(path: str, label: str, approved_by: str, waive_prior_art_reason: str = "") -> dict:
    """Freeze the exact statement of a claim (the owner approves every frozen statement). Needs a recorded prior-art check
    (amr_record_prior_art), or a reason for waiving it, and refuses claims whose prior art is KNOWN."""
    return _wrap(core.freeze, path, label, approved_by, waive_prior_art_reason)

@mcp.tool()
def amr_change_statement(path: str, label: str, new_statement: str, owner_approved: bool = False, approved_by: str = "",
                         reason: str = "") -> dict:
    """Owner gate: changing a frozen statement needs owner_approved=True and approved_by. Old text is kept; any formal verdict is cleared."""
    return _wrap(core.change_statement, path, label, new_statement, owner_approved, approved_by, reason)

@mcp.tool()
def amr_set_status(path: str, label: str, kind: str, value: str, evidence: str = "", statement_compared: bool = False,
                   rebuilt_by_lead: bool = False, imported_from: str = "") -> dict:
    """Set a pre-formal status (kind='status': model-refereed|claimed-unrefereed|conditional|Lean-checked|open) or the formal verdict
    (kind='verdict': FULL|FULL-stronger|PARTIAL|SPECIALISED|CONDITIONAL|NOT-DONE|REFUTED|not-attempted|open). FULL needs a passed
    compiled Lean audit, rebuilt_by_lead and statement_compared; REFUTED needs statement_compared; status model-refereed needs accepted
    line-by-line AND reconstruction referee reports (different sessions, not the prover) on the current proof, or imported_from."""
    return _wrap(core.set_status, path, label, kind, value, evidence, statement_compared, rebuilt_by_lead, imported_from)

@mcp.tool()
def amr_close_claim(path: str, label: str, reason: str, approved_by: str, attribution: str = "") -> dict:
    """Owner decision: close a claim (known in the literature, dropped after attack, out of scope). Kept with its reason, skipped by the
    scheduler, never credited. attribution: where it is already known."""
    return _wrap(core.close_claim, path, label, reason, approved_by, attribution)

@mcp.tool()
def amr_log(path: str, entry: str, who: str = "lead") -> str:
    """Append a line to the ledger (the lead is the only writer; helpers return reports as final messages)."""
    return _wrap(core.log, path, entry, who)

@mcp.tool()
def amr_summary(path: str) -> dict:
    """Tallies: claims by kind, status, verdict, channel; frozen/unfrozen; claims beyond FULL."""
    return _wrap(core.summary, path)

@mcp.tool()
def amr_lean_audit(path: str, label: str, lean_file: str, theorems: list[str] | None = None, compile: bool = False,
                   lake_dir: str = "", mem_gb: int = 7, timeout_s: int = 1200) -> dict:
    """Audit a Lean file for a claim: forbidden constructs (sorry, admit, native_decide, axiom, opaque, unsafe; comments and strings
    ignored), header docstring, and with compile=True a memory-capped compile in lake_dir printing the axioms of `theorems`
    (must be a subset of propext, Classical.choice, Quot.sound)."""
    return _wrap(core.lean_audit, path, label, lean_file, theorems, compile, lake_dir, mem_gb, timeout_s)

@mcp.tool()
def amr_brief(role: str, params: dict | None = None) -> str:
    """Render the brief for a role (juror, hard_conjecture_ticket, attacker, explorer, literature_scout, prover,
    counterexample_hunter, referee_line, referee_reconstruction, global_reader, writer, lean_worker). params fills $placeholders;
    the standing rules are appended. Call with an unknown role to list the roles."""
    out = _wrap(core.brief, role, **(params or {}))
    return out + flow.report_suffix(role) if isinstance(out, str) else out

@mcp.tool()
def amr_rules() -> str:
    """The thirteen standing rules and the Lean addendum."""
    return core.rules()

@mcp.tool()
def amr_cost(usage: list[dict], prices_file: str = "") -> dict:
    """List-price-equivalent cost. usage items: {role, tier, input, output, cache_write, cache_read} in tokens; tiers per server/prices.json
    (edit it to current prices). Returns total, by role, by tier, by component and the cache share."""
    return _wrap(core.cost, usage, prices_file)

@mcp.tool()
def amr_try_cheap_first(p_success: float, cost_cheap: float, cost_strong: float) -> dict:
    """Escalation rule: try the cheap tier first iff its success probability exceeds cost_cheap/cost_strong."""
    return _wrap(core.try_cheap_first, p_success, cost_cheap, cost_strong)

@mcp.tool()
def amr_paper_boxes(path: str, out: str = "", only_verdicts: list[str] | None = None) -> dict:
    """Render the results appendix (one uniform LaTeX box per claim: origin, context, statement, why it matters)."""
    return _wrap(core.paper_boxes, path, out, only_verdicts)

@mcp.tool()
def amr_anonymity_scan(paper_dir: str, names: list[str]) -> dict:
    """Find source-author names in the paper's text files outside the reference list (.bib/.bbl and corpus_list.tex are exempt)."""
    return _wrap(core.anonymity_scan, paper_dir, names)

@mcp.tool()
def amr_corpus_add(path: str, source: str) -> dict:
    """Ingest a file or folder of .pdf/.txt/.md/.tex as UNTRUSTED text into the project corpus and its full-text index."""
    return _wrap(flow.corpus_add, path, source)

@mcp.tool()
def amr_corpus_search(path: str, query: str, k: int = 10, doc: str = "") -> dict:
    """Full-text search of the corpus; hits carry file and line range (the anchors for citations)."""
    return _wrap(flow.corpus_search, path, query, k, doc)

@mcp.tool()
def amr_verify_citation(path: str, file: str, line: int, quote: str) -> dict:
    """Check that a quotation (>= 25 characters) really occurs at file:line of the corpus. Use before citing; amr_propose_conjecture does it for every source."""
    return _wrap(flow.verify_citation, path, file, line, quote)

@mcp.tool()
def amr_hunt(path: str, max_new: int = 40, min_score: int = 3, doc: str = "") -> dict:
    """HUNT: scan the corpus for passages where the literature states a question as open or conjectural (heuristic markers; reference lists skipped).
    Returns scored candidates with context. A candidate is a lead: read it, restate it precisely, cite it, then amr_propose_conjecture (channel H)."""
    return _wrap(flow.hunt, path, max_new, min_score, doc)

@mcp.tool()
def amr_candidates(path: str, status: str = "new", limit: int = 20) -> list:
    """List hunt candidates by status (new|accepted|rejected|duplicate)."""
    return _wrap(flow.candidates, path, status, limit)

@mcp.tool()
def amr_candidate_decide(path: str, cid: str, decision: str, note: str = "", claim_label: str = "") -> dict:
    """Record what became of a candidate: accepted (with the claim label of the proposed conjecture), rejected, or duplicate."""
    return _wrap(flow.candidate_decide, path, cid, decision, note, claim_label)

@mcp.tool()
def amr_propose_conjecture(path: str, label: str, statement: str, channel: str, sources: list[dict], obstruction: str,
                           partial_result: str, falsification: str, criteria: list[str], difficulty: str, title: str = "",
                           area: str = "", context: str = "", why: str = "") -> dict:
    """CONJECTURE: register a hard, meaningful conjecture. channel H (the literature states it as open; a source quote must say so) or F (formulated by
    the project). sources: [{file, line, quote}] verified against the corpus. criteria: at least two of resolves_open_problem, unifies_results,
    changes_practice, identifies_boundary, both_outcomes_informative. difficulty: hard | very hard. obstruction / partial_result / falsification are required."""
    return _wrap(flow.propose_conjecture, path, label, statement, channel, sources, obstruction, partial_result, falsification, criteria,
                 difficulty, title, area, context, why)

@mcp.tool()
def amr_record_prior_art(path: str, label: str, conclusion: str, corpus_queries: list[str], web_queries: list[str],
                         web_hits: list[dict] | None = None, notes: str = "", web_unavailable_reason: str = "") -> dict:
    """PRIOR ART: the server runs the corpus queries itself and stores the hits; give the web queries and hits from your search tool.
    conclusion novel | partly-known | known. Generic mathematical terms only: no project or personal detail in any query. Needed before amr_freeze."""
    return _wrap(flow.record_prior_art, path, label, conclusion, corpus_queries, web_queries, web_hits, notes, web_unavailable_reason)

@mcp.tool()
def amr_attach_proof(path: str, label: str, file: str, author_session: str) -> dict:
    """PROVE: attach the written proof (hash recorded). Referees must be different sessions; a new version makes earlier referee reports stale."""
    return _wrap(flow.attach_proof, path, label, file, author_session)

@mcp.tool()
def amr_submit_report(path: str, label: str, role: str, session: str, verdict: str, checked: list[str] | None = None,
                      not_checked: list[str] | None = None, commands: list[str] | None = None, fatal_defects: list[str] | None = None,
                      method: str = "", notes: str = "") -> dict:
    """CHECK: record a helper's report. role attacker|explorer|referee_line|referee_reconstruction|global_reader (attacker verdicts: survives|broken|trivial|already-known|proved). Referees and attackers must list what
    they did NOT check; attackers and reconstruction referees must list their own commands; a referee cannot be the prover's session; a rejection names
    the defect. Two accepting referees of the two kinds on the current proof make the claim model-refereed."""
    return _wrap(flow.submit_report, path, label, role, session, verdict, checked, not_checked, commands, fatal_defects, method, notes)

@mcp.tool()
def amr_next_tasks(path: str, limit: int = 20, labels: list[str] | None = None) -> dict:
    """SCHEDULER: from the state of every claim, the next worker tasks (role, why, ready-to-use brief with the claim, sources and report format) and the
    gates that need the owner or the lead. Run workers as separate sessions, one role each; record their reports with amr_submit_report."""
    return _wrap(flow.next_tasks, path, limit, labels)

if __name__ == "__main__":
    mcp.run()
