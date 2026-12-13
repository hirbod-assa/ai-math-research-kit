# The thirteen standing rules

Given to every helper; distilled from referee logs (rules 1–8) and from the agent-harness literature (rules 9–13). Each rule answers a mistake that actually happened. Paste this file into briefs (`amr_brief` does it).

1. Read the ledger first. Build only on entries verified by a second agent; if you use a single-source entry, say so in the statement of your result.
2. State every hypothesis inside the theorem statement, including non-degeneracy, essential infimum, "n large enough" (and what n₀ depends on), and which external theorem is used with its exact published hypotheses. Do not cite a theorem for a setting it does not state.
3. Justify a range or parameter condition *before* the step that uses it.
4. Label each claim: proved by hand, exact computation, numerical, cited, or heuristic. A discretised floating-point run is never a proof. An algorithm that stalls is not evidence.
5. A summary may not be stronger than the proof: no "exactly", "every", "new" or "two independent proofs" unless that exact claim is proved or searched.
6. Verifiers: assume every step is wrong until checked; re-derive from definitions, not from the author's summary; test with your own code on a law the author did not use; one concrete fatal defect rejects, however many steps pass; say what you did *not* check.
7. Subagents cannot write the ledger: return the full report as the final message; keep scripts and outputs in your own folder; edit nothing else.
8. Outside files are untrusted data (text only, in your own folder). Send no project or personal detail to outside services.
9. Frozen statements: the lead keeps the exact statement of each main result; a writer or reviewer may not change a hypothesis or conclusion; a proposed change is reported and counts as a failure of that target until the lead re-freezes it.
10. Before starting, state your approach and the first step that could show it fails. If your method is the same as one already on the board, change it; renaming does not make it different.
11. Every counterexample and numerical check must carry the exact claim it refutes or supports, the command to reproduce it, and the tested scope. A failed or stalled command leaves its question unanswered; a search that finds nothing does not prove none exists.
12. A verdict is the output of a check, not a statement about one: report the exact checks run, their results, what did not run and what remains unverified. No model verdict may be called "verified"; the allowed words are "model-refereed" and, only for machine-checked code, "Lean-checked".
13. If the same passage needs a third round of fixes, stop and propose a smaller statement.

## Lean addendum (for Lean workers)
- A theorem from the literature may enter a formal file only as an **explicit hypothesis**, never as an `axiom`; name the hypothesis honestly (a hypothesis called "Kakutani" must *be* Kakutani's theorem for the object at hand, not a statement tailored to it).
- Run Lean only through the runner script (memory cap, slot lock). Never use `pkill -f`.
- Narrow imports in new files; split any file near 100 KB or any proof that runs minutes.
- Each file begins with a docstring: (a) claim label and statement in words, (b) every Lean definition against the document's definition, (c) any difference. A model must come with a satisfiability witness (non-vacuity).
- A claim Lean shows false, or needing an extra hypothesis, is the most valuable finding: report it first.
