"""MCP server `amr`: the rules of the AI-assisted mathematical research method as tools.
Run: bash server/run.sh   (creates a private venv with the `mcp` package on first use)."""
from __future__ import annotations
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mcp.server.fastmcp import FastMCP
import amr_core as core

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
def amr_freeze(path: str, label: str, approved_by: str) -> dict:
    """Freeze the exact statement of a claim (the owner approves every frozen statement)."""
    return _wrap(core.freeze, path, label, approved_by)

@mcp.tool()
def amr_change_statement(path: str, label: str, new_statement: str, owner_approved: bool = False, approved_by: str = "",
                         reason: str = "") -> dict:
    """Owner gate: changing a frozen statement needs owner_approved=True and approved_by. Old text is kept; any formal verdict is cleared."""
    return _wrap(core.change_statement, path, label, new_statement, owner_approved, approved_by, reason)

@mcp.tool()
def amr_set_status(path: str, label: str, kind: str, value: str, evidence: str = "", statement_compared: bool = False,
                   rebuilt_by_lead: bool = False) -> dict:
    """Set a pre-formal status (kind='status': model-refereed|claimed-unrefereed|conditional|Lean-checked|open) or the formal verdict
    (kind='verdict': FULL|FULL-stronger|PARTIAL|SPECIALISED|CONDITIONAL|NOT-DONE|REFUTED|not-attempted|open). FULL needs a passed
    compiled Lean audit, rebuilt_by_lead and statement_compared; REFUTED needs statement_compared."""
    return _wrap(core.set_status, path, label, kind, value, evidence, statement_compared, rebuilt_by_lead)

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
    return _wrap(core.brief, role, **(params or {}))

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

if __name__ == "__main__":
    mcp.run()
