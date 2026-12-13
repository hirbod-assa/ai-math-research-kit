# Cost, tiers and the cost/accuracy trade-off

## Measure from day one
Token and time figures come from stored agent transcripts (one file per helper session plus the lead's). De-duplicate streamed blocks by message id taking the largest usage record; keep only sessions of this project; classify the **role** from the first 450 characters of the helper's prompt (so start every brief by naming the role), the **tier** from the logged model id. `scripts/usage_scan.py` does this for Claude Code transcripts. Roles that cannot be classified end in "other" (11% of cost in the case study) — fix at launch by recording the role.

## Cost model
List-price equivalent = tokens × public list price per tier (input, output, cache write = 1.25× input, cache read). It is an accounting device, not what was paid (the study ran under a usage plan). Edit `server/prices.json` to current prices (cached table of 3 Nov 2026 ships by default). Agents of other vendors that leave no token data are excluded and the paper must say so.

Case-study profile (reference only): total ≈ $3.1k list-price equivalent; lead ≈ $0.4k; helpers ≈ $2.7k; **cache writes + reads = 63%**, output 37%; large tier 75% of cost; Lean workers ≈ $0.8k, referees ≈ $0.6k, unclassified ≈ $0.3k. The main lever is therefore shorter-lived, smaller contexts, not a tier change.

## Two rules for choosing a tier
- **Escalation rule (cheap first).** Try the cheap tier first iff its success probability p exceeds the cost ratio r = (cost per attempt cheap) / (cost per attempt strong). Haiku Lean session ≈ $0.12 vs Opus ≈ $7.4 → r ≈ 2%: trying the small tier first pays almost always *in dollars*. (`amr_try_cheap_first`)
- **Tier-switch rule.** Moving a whole process to a cheaper tier saves only if tokens per task rise by less than the price ratio. Sonnet is half the large tier's price but its Lean sessions ran longer and cost about the same ($8–9 vs $7): no saving.
Dollars are not the only cost: hours and owner decisions dominate when the small tier cannot close the residual (30 small-tier tasks closed 2 claims).

## Assignment (evidence level in brackets)
| Process | Tier | Evidence |
|---|---|---|
| Lean, narrow claims | small first | observed |
| Lean, known-hard residuals | large directly | observed |
| Lean stalls | frontier only after large stalls | observed |
| Writers, bibliographic extraction | medium | used, no comparison (≈$84 potential saving) |
| Referees | pilot: medium first pass, large on survivors | none; ≤$241 candidate saving at equal tokens, equal quality |
| Lead | large for routine, frontier for audits/planning | none; ≤$65 |
| Jurors, provers, hunters | large from the start | judgement-heavy; untested alternatives |
Only the Lean phase has an observed tier comparison. Any other saving is an **upper bound** until a paired pilot (same 20 tasks, two tiers) is run.

## Five-step optimisation plan
1. Record the role at launch (kill the "other" bucket).
2. Route known-hard Lean residuals to the large tier directly.
3. Shrink contexts (cache is 63% of spend): split long sessions, narrow imports, brief only what the helper needs.
4. Paired referee pilot, medium vs large, before moving any judging role down.
5. Frontier tier only for audits and stalls — including the lead.

## Time/cost/accuracy to report in a paper
Per role and per tier: sessions, tokens (in/out/cache), list-price equivalent, wall-clock; per verdict class: tokens per claim; first-pass yield by tier; human messages per claim; faithfulness-defect rate; prior-art miss rate. State what was *not* measured (no prompt ablation was run in the case study).

## Capacity back-of-envelope
Throughput ≤ min{ S·1440/τ (compile slots), H/h (human minutes), B/b (token budget) }. Case study: ~330k tokens and ~2.5 human messages per proved claim end to end; do not extrapolate without saying so.
