# Errors: what to expect, how to catch it, how to correct it

A reliability study must report failures. Keep a register from day one (class, count, caught by, correction). Counts are lower bounds.

## Register (case-study classes; expect the same families)
| Class | What happened | Caught by | Correction |
|---|---|---|---|
| Printed statement false / vacuous / mis-transcribed / hidden hypothesis / wording (18 findings, all model-refereed beforehand) | multiplicity sentence false without a nonnegativity condition; theorem failing for one component; a descriptive phrase false; a constant rounded the wrong way; "37" in text vs 39 in data; a note claiming a Lean file that did not exist | Lean formalisation, the lead's comparison, readers of records | counterexample or corrected statement proved in Lean; lead *proposes* the edit, owner approves/declines; documents rebuilt with backups |
| Formal model unfaithful or vacuous (3) | weaker "atomless" notion; unsatisfiable continuity requirement; hypothesis stronger than needed | Lean workers failing to prove, or building a witness | model replaced by the document's own definition; hypothesis weakened; **witness now mandatory** |
| False "refuted" alarms | boundary case (weight 0), sign convention, descriptive phrase | lead comparing flagged statement with printed claim | flag withdrawn; REFUTED only after comparison |
| Prior art (2 results) | recorded as ours, already known | pooled-literature readers, after recording | attribution corrected; **literature check moved before recording** |
| Citation defects (dropped conditions) | 30/80 then 16/80 sampled | citation audits | repaired by readers; re-audit 17/17 fixed |
| Errors by the lead (5) | wrong suggested construction; asked to prove a false numerical bound; called computable evidence uncheckable; overwrote a PDF; race with a second session | workers, referees, re-reading | state them in the paper; one-writer rule |
| Infrastructure/process | OOM at 19 GB; stale compiled modules; broken path constants after copying trees; usage-limit stops; billing/balance errors | runtime, logs | memory cap, slot lock, resumable progress files, single writer |

## Report the unit of truth as the sentence, not the claim
A five-sentence claim can be true in four. Report verdicts and findings by sentence where a claim has several.

## Correction protocol for a printed statement
1. Worker reports the finding first (statement, counterexample or missing hypothesis, Lean file).
2. Lead compares with the printed claim; classifies (false / vacuous / transcription / hidden hypothesis / wording).
3. Lead proposes the corrected wording; **owner approves** (`amr_change_statement(owner_approved=True)` records the owner and the old version).
4. Dependent documents rebuilt (supplements, tables, boxes); backups kept; ledger entry.
5. Formal status re-run against the new statement.
