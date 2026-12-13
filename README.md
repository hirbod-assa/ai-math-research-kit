# ai-math-research-kit

A Claude Code **plugin** that packages a method for AI-assisted mathematical research: one human owner, one lead agent and many role-specific helpers read a corpus, formulate and hunt conjectures, prove or refute them, certify every claim in Lean 4, measure cost against accuracy, and write a methods paper with honest credit and AI-use statements.

It was distilled from one complete case study (a mathematical-decision-theory project: 225 claims, 186 certified in Lean, about eleven days, about \$3.1k list-price-equivalent compute). The kit contains the **method**, not the case study's mathematics.

| Part | What it is |
|---|---|
| `skills/ai-math-research/` | The skill: `SKILL.md` (entry), `references/` (pipeline, roles and juries, 13 standing rules, Lean certification, cost and tiers, errors and corrections, prompting and skills, paper writing), `templates/briefs/` (12 role briefs), `templates/paper/` (compilable LaTeX skeleton with the two opening statements). |
| `server/` | An MCP server `amr` (25 tools) that **enforces the rules** instead of only describing them. |
| `scripts/` | `run_headless.py` (runs the scheduler's tasks as separate `claude -p` worker sessions; dry run by default; policy and budget caps in `policy.json`), `usage_scan.py` (tokens, sessions and cost per role and tier from Claude Code transcripts), `leanrun.sh` (Lean with a hard memory cap and a time limit). |
| `examples/demo-project/` | A toy end-to-end run with no model calls. |
| `tests/` | Rule-enforcement tests and an MCP end-to-end test. |

## Install

**As a plugin (skill + MCP server together):**
```
/plugin marketplace add hirbod-assa/ai-math-research-kit
/plugin install ai-math-research@ai-math-research-kit
```
The MCP server starts on demand through `server/run.sh`, which creates a private virtualenv with the `mcp` package (`mcp>=1.2,<2`) on first use. Needs `python3` (3.10+).

**Skill only:** copy `skills/ai-math-research/` to `~/.claude/skills/`.
**MCP server only (any MCP client):** `claude mcp add amr -- bash /path/to/ai-math-research-kit/server/run.sh`.
For the Lean layer you also need Lean 4 + Mathlib (`elan`, `lake`) and, for the memory cap, `systemd-run --user` (otherwise `leanrun.sh` falls back to a virtual-memory limit and warns).

## The tools (what they refuse)
| Tool | Purpose / rule enforced |
|---|---|
| `amr_init` | Create the project folder, registry and ledger. |
| `amr_add_claim` | Register a claim; **the channel is required**: H hunted in the literature, F formulated by the project, O supplied by the owner. |
| `amr_freeze` / `amr_change_statement` | Freeze a statement (needs the approver); a frozen statement changes **only** with `owner_approved` and a name; the old text is kept and any formal verdict is cleared. |
| `amr_lean_audit` | Static scan for `sorry/admit/native_decide/axiom/opaque/unsafe` (comments and strings ignored), header docstring, and with `compile=True` a memory-capped compile that prints the axioms of the named theorems (must be ⊆ propext, Classical.choice, Quot.sound). |
| `amr_set_status` | Pre-formal status and formal verdict. **FULL is refused** without a passed compiled audit, a recorded lead rebuild, a recorded statement comparison and a frozen statement; REFUTED needs the comparison; CONDITIONAL/PARTIAL/SPECIALISED need evidence; the word "verified" is rejected for model verdicts. |
| `amr_log`, `amr_summary` | Ledger (lead only) and tallies by kind, status, verdict, channel. |
| `amr_brief`, `amr_rules` | Render the brief for a role (juror, hard-conjecture ticket, attacker, explorer, literature scout, prover, counterexample hunter, two referees, global reader, writer, Lean worker) with the 13 rules appended. |
| `amr_cost`, `amr_try_cheap_first` | List-price-equivalent cost by role/tier/component (edit `server/prices.json`); the cheap-first escalation rule. |
| `amr_corpus_add`, `amr_corpus_search`, `amr_verify_citation` | Index open-access papers (PDF/text, untrusted data); full-text search with `file:line` anchors; **refuse any quotation that is not at the cited place**. |
| `amr_hunt`, `amr_candidates`, `amr_candidate_decide` | **Hunt** the corpus for passages where the literature states a question as open (clustered, reference lists skipped); keep a decision trail. |
| `amr_propose_conjecture` | **Conjecture** with the hard-and-meaningful contract: verified sources, obstruction, partial result, falsification attempts, at least two "meaningful" criteria, difficulty hard/very hard; channel H must quote the source saying it is open. |
| `amr_record_prior_art` | The server runs the corpus queries itself and stores the hits; web hits come from the host. Needed before freezing; "known" stops the claim. |
| `amr_attach_proof`, `amr_submit_report` | **Prove and check**: proof hash; attacker/referee/explorer reports that must list what was not checked, own commands, a named defect on rejection; referees cannot be the prover's session; a changed proof makes old reports stale. Two accepting referees of the two kinds give *model-refereed*. |
| `amr_next_tasks` | The **scheduler**: from each claim's state, the next worker tasks with ready briefs and report formats, and the gates that need the owner or the lead. |
| `amr_paper_boxes`, `amr_anonymity_scan` | Render the results appendix as uniform boxes; find source-author names outside the reference list. |

## Quick start
```
python3 examples/demo-project/run_demo.py                    # shows the refusals
AMR_LAKE_DIR=/path/to/lean/project python3 examples/demo-project/run_demo.py   # reaches FULL through a real compile
python3 -m unittest discover -s tests -v                     # add AMR_TEST_LAKE_DIR=... for the compile tests
```
Then, in Claude Code, ask for a project in your field: the skill tells the lead (you or an agent) the eight phases, which brief to render for each helper, and which gates are owner decisions.

## Honest limits
- The conjecture / hunt / prove / check loop is tested with stub workers and on the structure of a real corpus (194 papers indexed in seconds, hundreds of open-problem passages found); it has **not** been run end to end with live models in this kit. Start the headless driver with `--max-tasks 2` and read every report.
- The hunter finds passages that *say* something is open; it cannot tell whether it is still open or worth proving.
- The method was run **once**, in one field, by one team of tools. Prompt wording was not ablated; savings from tier changes other than in the Lean phase are untested upper bounds.
- Lean certifies the formal statement only. Faithfulness to the printed statement is checked by models and the lead; this is the weak link and the kit makes it an explicit gate, not a solved problem.
- Prices in `server/prices.json` are a dated list-price table; update them. Costs are list-price equivalents, not what any plan charged.
- Anonymity: the skill tells agents never to name source authors in a paper body; the scanner only finds names you give it.
- The Lean tests need a working Lean project; the other tests do not.

## License
MIT.
