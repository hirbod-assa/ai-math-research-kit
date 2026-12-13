---
name: ai-math-research
description: Run and write up an AI-assisted mathematical research project with agents, juries and a formal (Lean 4) verification layer — from reading a corpus, through conjecturing and proving, to a rebuilt, honestly labelled register of results, a cost report and a paper whose credit and AI-use statements are clear. Use it when you must organise many agents on a body of mathematics (decision theory, risk, probability, any field with precise statements), freeze and referee claims, certify them in Lean, measure cost against accuracy, or write a methods paper about such a process.
---

# AI-assisted mathematical research: method, harness, paper

This skill packages a method that was run once end to end: a human owner, one long-lived **lead** agent and many short-lived **helpers** read a corpus of research papers, formulated and hunted conjectures, proved or refuted them, checked every claim in Lean 4 + Mathlib, measured cost against accuracy, and wrote a paper about the process. The method is field-independent. What the case study fixed in advance was a field with *precise statements*, *finite computable instances* and *partial coverage by a formal library*; pick a field with those three properties.

Reference numbers from the case study (use them as expectations, not promises): 225 claims → 186 FULL (Lean-checked, rebuilt), 18 stopped beyond FULL (10 for want of library pieces), 2 refuted as printed; ~$3.1k list-price-equivalent compute; 11 calendar days; ~330k tokens per proved claim end to end; every proof statement defect was found by the formal phase, not by the model referees.

## Roles — one human, one lead, many helpers
- **Owner (human).** Only source of authority: chooses the field and corpus, approves every frozen statement and every change to one, decides which problems to pursue, can stop anything. Makes short decisions, writes no briefs.
- **Lead (one agent, long-lived).** Writes briefs, freezes targets, launches/stops helpers, keeps the *only* ledger, rebuilds and verifies every result. **Never lets a worker's verdict stand without a rebuild.**
- **Helpers (short-lived, one role each).** Juror, attacker, explorer, literature scout, prover, counterexample hunter, referee (line-by-line or independent-reconstruction), global reader, writer, pooled-literature reader, Lean worker. A helper never starts another helper ("workers never spawn workers") and never writes the ledger; it returns its report as its final message.
Briefs for all roles: `templates/briefs/` (render with the MCP tool `amr_brief`). Role details: `references/roles-and-juries.md`.

## The pipeline (eight phases)
1. **Frame** — pick the field, assemble the corpus (open-access, treated as untrusted *data*, text only), choose themes. Decide credit and AI statements *now* (`references/paper-writing.md`).
2. **Read** — one juror per theme writes notes with line citations, a toolbox (a skill file with *conditions stated beside every result*) and conjectures labelled DERIVED/INFERRED. Audit citations by sampling (30/80 dropped a condition in the case study), repair, re-audit.
3. **Conjecture** — two channels, recorded per problem: **H** hunted (stated as open in the literature), **F** formulated by the project, **O** supplied by the owner. If the first round is "routine", do not ask for "better": define *hard* and *meaningful* as checkable conditions (`templates/briefs/hard_conjecture_ticket.md`) and let attackers try to break each conjecture before reading the juror's evidence.
4. **Problem teams** — per problem: frozen targets → brief + rules → round-0 explorers with *different* methods → readiness gate → provers and hunters → fresh referees (two kinds) → **literature check before recording** → writer + global readers → ledger.
5. **Formalise** — triage every claim into six tiers (already checked / finite exact / elementary analysis / measure theory in library / needs missing infrastructure / not applicable); Lean workers cheap-first, escalate on stall; the lead rebuilds everything from source (`references/lean-certification.md`).
6. **Correct** — every defect found is reported with what caught it and what was done; statements are changed only by the owner (`references/errors-and-corrections.md`).
7. **Measure** — tokens, sessions and wall time per role and tier from transcripts; list-price-equivalent cost; tier assignment (`references/cost-and-tiers.md`).
8. **Write** — a methods paper whose body is process and AI work, results in an appendix, proofs in a supplement (`references/paper-writing.md`, `templates/paper/`).

## Non-negotiables (full text: `references/standing-rules.md`, MCP `amr_rules`)
1. **Freeze every target.** No helper changes a hypothesis or conclusion; a proposed change counts as failure until the owner re-approves. (`amr_freeze`, `amr_change_statement`)
2. **The kernel judges formal statements only.** Every Lean file starts with a header setting each Lean definition against the printed one; a model must come with a satisfiability witness. Three of the worst defects were mismatches that compiled.
3. **Rebuild; never accept a verdict.** FULL needs: compiles, no `sorry/admit/native_decide/axiom/opaque/unsafe`, axioms exactly {propext, Classical.choice, Quot.sound}, lead's rebuild, statement comparison. (`amr_lean_audit`, `amr_set_status`)
4. **Reserve "verified".** Machine-checked code is *Lean-checked*; a model's judgement is *model-refereed*. Never mix.
5. **Literature check before recording a result as new.** Generic mathematical search terms only; no project or personal detail leaves the machine.
6. **One writer for shared state.** Only the lead writes ledger, tally and log; every worker keeps a one-line-per-claim progress file so another worker (or model) can resume.
7. **Stop after the third fix** to the same passage: narrow the statement.
8. **Engineer resource limits** (memory cap, slot lock, narrow imports) before the first Lean wave.
9. **A refutation is a claim too.** Compare the flagged statement with the printed one before recording REFUTED (most bulk "refuted" flags were not defects).
10. **Find out what the formal library lacks before assigning workers.** A missing theorem costs more than the claim that needs it; a hypothesis named after a theorem must be that theorem.

## Tools shipped with this skill (MCP server `amr`, 26 tools)
Registry and rules: `amr_init`, `amr_add_claim`, `amr_freeze`, `amr_change_statement`, `amr_set_status`, `amr_close_claim`, `amr_log`, `amr_summary`, `amr_lean_audit`, `amr_brief`, `amr_rules`, `amr_cost`, `amr_try_cheap_first`, `amr_paper_boxes`, `amr_anonymity_scan`.
Corpus, hunt, conjecture, prove, check: `amr_corpus_add`, `amr_corpus_search`, `amr_verify_citation`, `amr_hunt`, `amr_candidates`, `amr_candidate_decide`, `amr_propose_conjecture`, `amr_record_prior_art`, `amr_attach_proof`, `amr_submit_report`, `amr_next_tasks` (+ `scripts/run_headless.py`, see `references/automation.md`). They encode the rules as checks (for example `FULL` is refused without a passed Lean audit and a recorded statement comparison; a frozen statement cannot be edited without owner approval). Setup: `README.md`.

## How to start a new project
0. To *run* the loop (hunt the corpus, conjecture, prove, referee, formalise) read `references/automation.md` first: the server holds the facts and the next-task logic; models do the thinking; gates stay with the owner and the lead.
1. `amr_init(path, title, field)`; read `references/pipeline.md`.
2. Fix the credit and AI-use statements (`references/paper-writing.md`) before any result exists.
3. Load or write theme skills for the corpus (structure in `references/pipeline.md`, "Theme skills").
4. Run phases 2–5 with the briefs; keep the ledger with `amr_log`; tally with `amr_summary`.
5. Run the cost scan (`scripts/usage_scan.py`) as you go, not at the end.
6. Scaffold the paper with `templates/paper/` and `amr_paper_boxes`; scan for names with `amr_anonymity_scan` before every send.

## Pitfalls that cost the most
Rewording prompts instead of adding a verifier; unfrozen statements drifting to easier ones; trusting a worker's `#print axioms`; two writers on shared files; first Lean run without a memory cap (killed at 19 GB, four helpers lost); starting workers before knowing what the library lacks; counting a search that found nothing as a proof; referees of the same model family as the prover without exact computation next to them; naming source authors in the paper body (cite them in the reference list only).
