# Making it run: conjecture, hunt, prove, check

## The architecture, in one sentence
**The MCP server does not think; it keeps the facts that make thinking checkable, and it decides what must happen next.** Models (your Claude Code session as lead, or headless worker sessions) read, conjecture, prove and referee; the server (a) indexes the corpus, (b) refuses any citation that is not at `file:line`, (c) enforces the contract of a hard, meaningful conjecture, (d) records prior-art searches it ran itself, (e) accepts attack and referee reports only if they satisfy the rules, and (f) turns the state of every claim into the next task with a ready brief.

```
corpus ──amr_corpus_add──► index
   │                         │
   ├─ HUNT  amr_hunt ───────► candidates (passages where the literature says "open")
   │            └─ model reads, restates, cites ─► amr_propose_conjecture (channel H)  ─┐
   └─ CONJECTURE (model, with the hard-conjecture ticket) ─► amr_propose_conjecture (F) ┤  citations verified,
                                                                                         │  contract enforced
        amr_record_prior_art (corpus searched by the server + web hits) ◄───────────────┘
        └► attacker ► [owner: amr_freeze] ► explorers ×3 ► prover (amr_attach_proof)
           ► referee_line + referee_reconstruction (different sessions) ► status model-refereed
           ► lean_worker ► amr_lean_audit ► [lead: rebuild + compare] ► verdict FULL
```
`amr_next_tasks` computes the arrow you are on, for every claim at once. Gates in brackets are decisions for the owner or the lead; no tool lets a worker take them.

## Two ways to drive it
1. **Host-driven (default, free of extra setup).** In a Claude Code session: `amr_next_tasks` → for each task launch a subagent with the brief → paste its final JSON report into `amr_submit_report` / `amr_record_prior_art` / `amr_attach_proof` → repeat. Best while you are learning the loop and want to read every report.
2. **Headless (`scripts/run_headless.py`).** The same loop as a program: dry-run by default; `--go` launches one `claude -p` session per task (model and budget cap per role in `scripts/policy.json`), the driver is the single writer of the registry and aborts if any worker touched it, records reports through the same rules, and stops at owner/lead gates. It spends tokens on your Claude login; start with `--max-tasks 2`.

## What it cannot do (be honest about this)
- It cannot judge importance. The owner reads the survivors and chooses which problems to pursue.
- The hunter is a keyword heuristic: it finds passages that *say* something is open, not whether it is still open or worth proving. Prior-art search is how you find out; the web part depends on the model's search tool.
- A conjecture can pass every structural check and still be routine or wrong. The attacker and the referees are models with shared blind spots; exact computation next to them and the Lean layer are what finally decide. Keep the owner gate before freezing.
- FULL is never set by a worker or by the driver: Lean audit passes, then the lead rebuilds and compares the formal statement with the printed one, then sets the verdict.
- Lean can only certify what the library covers; `amr_next_tasks` will send a claim to a Lean worker even if the library lacks a needed theorem. Check the register of gaps first (`lean-certification.md`).

## Cost control in headless mode
Per-task `--max-budget-usd`, `--max-tasks`, `--rounds`; the Lean worker starts on the small tier (the only observed cheap-first evidence), every other role on the large tier; change a judging role's tier only after a paired pilot (`cost-and-tiers.md`). Briefs begin with `ROLE:` so `scripts/usage_scan.py` classifies the sessions and `amr_cost` prices them.

## A first run, concretely
```
amr_init(path, "My study", "my field")
amr_corpus_add(path, "/path/to/open-access-papers")
amr_hunt(path)                                   # read the top candidates; for each worth pursuing:
amr_verify_citation(path, doc, line, quote)      # then
amr_propose_conjecture(path, label, statement, "H", [{file,line,quote}], obstruction, partial_result, falsification, criteria, "hard")
amr_next_tasks(path)                             # or: python3 scripts/run_headless.py PATH --go --max-tasks 2
```
For channel F (the agents' own conjectures), render `hard_conjecture_ticket` with `amr_brief`, send it to a juror per theme, and register each surviving conjecture with sources the server can verify.
