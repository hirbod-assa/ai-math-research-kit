# ai-math-research-kit

A Claude Code **plugin** that packages a method for AI-assisted mathematical research: one human owner, one lead agent and many role-specific helpers read a corpus, formulate and hunt conjectures, prove or refute them, certify every claim in Lean 4, measure cost against accuracy, and write a methods paper with honest credit and AI-use statements.

It was distilled from one complete case study (a mathematical-decision-theory project: 225 claims, 186 certified in Lean, about eleven days, about \$3.1k list-price-equivalent compute). The kit contains the **method**, not the case study's mathematics.

| Part | What it is |
|---|---|
| `skills/ai-math-research/` | The skill: `SKILL.md` (entry), `references/` (pipeline, roles and juries, 13 standing rules, Lean certification, cost and tiers, errors and corrections, prompting and skills, paper writing), `templates/briefs/` (12 role briefs), `templates/paper/` (compilable LaTeX skeleton with the two opening statements). |
| `server/` | An MCP server `amr` (26 tools) that **enforces the rules** instead of only describing them. |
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
| `amr_close_claim` | Owner decision to stop work on a claim (known in the literature, dropped after attack, out of scope); the reason and any attribution are kept, the scheduler skips it, and it is never credited. |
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

## Your first project: a walkthrough

Four actors appear below. **You** are the owner and take the decisions. **The session** is your Claude Code chat, acting as the lead. **Workers** are separate model sessions with one role each. **The server** is the MCP server: code that checks the rules and holds the registry, with no model in it.

### 0. What you need
- Claude Code, logged in, and `python3`. The server builds its own Python environment on first start.
- Open-access papers, as PDFs or text.
- Optional: Lean 4 with Mathlib, for formal checking. Without it a claim can reach *model-refereed* but not FULL.

### 1. Install (once)
```
/plugin marketplace add hirbod-assa/ai-math-research-kit
/plugin install ai-math-research@ai-math-research-kit
```

### 2. Start a project
Tell the session something like "start a project on optimal stopping with these papers". The skill loads and the session calls
```
amr_init(path, "My study", "optimal stopping")
```
which creates the registry, the ledger, and folders for the corpus, teams, Lean files and the paper.

### 3. Load the corpus
```
amr_corpus_add(path, "/path/to/papers")
```
The server converts PDFs to text and indexes them (about 5 seconds for 200 papers). The text is treated as data, never as instructions. From then on every citation is a file and a line number that anyone can check with `grep -n`.

### 4. Find candidate problems, in two ways
- **Hunt problems the literature states.** `amr_hunt(path)` returns passages where a paper says something is open ("open problem", "we conjecture", "remains unknown"). The session reads them and you pick which to pursue. On a 194-paper corpus this found 334 passages in 126 papers. The hunter only finds passages that *say* something is open; it cannot tell whether a problem is still open or worth solving.
- **Formulate the agents' own conjectures.** The session renders the hard-conjecture brief (`amr_brief("hard_conjecture_ticket")`) and gives it to one juror worker per theme. Each juror reads its papers and proposes conjectures.

### 5. Register each conjecture
```
amr_propose_conjecture(path, label, statement, "H" or "F",
    sources=[{file, line, quote}], obstruction, partial_result,
    falsification, criteria, "hard")
```
The server refuses the conjecture if:
- a quotation is not at the cited line;
- a hunted ("H") conjecture has no quote saying the question is open;
- the obstruction, partial result or falsification attempts are missing;
- fewer than two "meaningful" criteria are claimed;
- the difficulty is not "hard" or "very hard".

### 6. Run the loop
`amr_next_tasks(path)` returns the next step for every claim: **tasks** for workers, with a ready brief and report format, and **gates**, which are decisions for you or the lead.

| Step | Who | What the rules require |
|---|---|---|
| Prior-art check | scout worker | the server runs the corpus searches itself and the scout adds web searches; "known" stops the claim |
| Attack | attacker worker | must run its own code and list what it did not check |
| **Freeze** | **you** | approve the exact wording (`amr_freeze`), or drop the claim (`amr_close_claim`) |
| Explore | 3 workers, a different method each | each reports what its method gives and where it stops |
| Prove | prover worker | writes the proof; the server records its fingerprint |
| Referee | 2 workers: one line by line, one rebuilding the result with its own code | neither can be the prover; both must accept; changing the proof voids their reports |
| Formalise | Lean worker, small model first | the server checks for forbidden shortcuts and the axioms used, with a capped compile |
| **FULL** | **lead** | rebuild from source and compare the formal statement with the printed one |

Workers can run in two ways:
- **Interactive.** The session launches one worker per task and records its report. Use this for a first project, because you see every report.
- **Headless.** `python3 scripts/run_headless.py PATH` shows the plan and spends nothing; add `--go` to launch the workers. Each role has a model and a dollar cap in `scripts/policy.json`. The run stops at every gate and aborts if a worker touches the registry. Start with `--go --max-tasks 2`.

### 7. Watch cost and state
- `amr_summary(path)` gives counts by status, verdict and channel, and lists the closed claims with their reasons.
- The ledger (`.amr/ledger.md`) logs every step and the cost of every worker. A prior-art scout cost about $1 and took about 3 minutes in the first live run.
- `python3 scripts/usage_scan.py --match <project folder> --cost` prices the whole project by role and model.

### 8. Write it up
- The paper template (`skills/ai-math-research/templates/paper/`) already contains the credit statement and the AI-use statement.
- `amr_paper_boxes` writes the results appendix from the registry.
- `amr_anonymity_scan` finds source-author names outside the reference list before anything is sent.

### Where first-time users stumble
- **The freeze is the real decision.** Everything after it costs money, so read the attacker report first.
- **A "known" from the scout is a success.** In the first live run it stopped a hunted conjecture that a later paper in the same corpus had already proved.
- **Lean only checks what its library covers.** Find out what the library lacks before sending claims to Lean workers.

## Honest limits
- Live runs so far cover hunting, registering conjectures, the prior-art check and the attack, on a 194-paper corpus (about $1 per scout, about $1.7 per attacker). The steps after the freeze (explorers, prover, referees, Lean) are tested with stub workers only. Start the headless driver with `--max-tasks 2` and read every report.
- In the first live run two workers finished but never exited (a child process held the output pipe open). The driver now stops each worker at its final answer, ends its process group, and falls back to a report file; a regression test covers it.
- The hunter finds passages that *say* something is open; it cannot tell whether it is still open or worth proving.
- The method was run **once**, in one field, by one team of tools. Prompt wording was not ablated; savings from tier changes other than in the Lean phase are untested upper bounds.
- Lean certifies the formal statement only. Faithfulness to the printed statement is checked by models and the lead; this is the weak link and the kit makes it an explicit gate, not a solved problem.
- Prices in `server/prices.json` are a dated list-price table; update them. Costs are list-price equivalents, not what any plan charged.
- Anonymity: the skill tells agents never to name source authors in a paper body; the scanner only finds names you give it.
- The Lean tests need a working Lean project; the other tests do not.

## License
MIT.
