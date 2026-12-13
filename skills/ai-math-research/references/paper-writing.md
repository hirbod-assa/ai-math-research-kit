# Writing the methods paper

## Audience and framing
Write for researchers who might run such a pipeline, not for specialists in the case-study field. The paper is **about the process and the AI work**; the mathematics is the case study. Results go in an appendix (one uniform box per claim), proofs in supplements. Before every piece you produce for someone else, say who it is for.

## The two opening statements (decide first, state early, in a box)
**Credit statement.** The study is about the mathematics of <field>; the whole field is the case study. Correct results are part of the literature, but the aim was not to take credit for problems the community may want to solve; the credit is mainly for *the way AI is used*, not for the individual results, and the results are stated as already proved. A claim is credited to the project only if its content was not found in the literature read; known parts are said to be known. The literature check cannot exclude prior work outside what was read.
**AI statement.** The results were obtained with heavy help of AI, stated clearly: which agents and models, what the humans did (field knowledge, approving and stopping, decisions that agents may not take), what was written by agents (briefs, scripts, Lean files). The aim is to show how this can help progress mathematics projects and how mathematics could be industrialised. Name the products as accessible tools; say what is not claimed (that every user has the same quota or tiers).

## Anonymisation (hard rule)
Describe what was done ("the corpus", "an outside economic paper", "the owner's list"); **never name source authors in the body, appendices or supplements, nor in chat about the paper**; they appear in the reference list only. Scan before every send: `amr_anonymity_scan`. Keep PDF metadata empty. Do not mention private matters (such as errata registers on published papers). The user's email and affiliation details go on the title only if the owner asks.

## Skeleton (templates/paper/sections/)
1 Introduction (statements, contributions, accessibility) · 2 Related work (agent harnesses, AI for mathematics, formal proof) · 3 Design of the case study (why the field; corpus; claim = unit of account; timeline and scale) · 4 The agent system (owner/lead/helpers; roles; models and assignment; accessible by design; harness; **prompting — crucial but one part of the process**; juries; machine-checking; **where the formal library ran out**; one problem step by step) · 5 Problems and their origin (**hunted vs formulated vs owner-supplied**, per area, per outcome) · 6 Results overview (labels, distribution of outcomes; examples; what stopped beyond FULL and why) · 7 Errors and corrections · 8 Lessons (grouped: statement, verification, process, cost) · 9 Skills identified (capabilities graded honestly; skill files produced; operational skills) · 10 Cost and the trade-off (measurement; list-price equivalent; tier optimisation; trade-off stated) · 11 Towards industrialisation (production line; what scales and what does not; **Lean has to grow**; design; capacity; risks) · 12 Limitations · Appendices: supplement description, standing rules, method of measurement, claim ledger, catalogue, notes on references, **results as boxes**.

## Figures to make (visualise the process)
Architecture of owner/lead/helpers; the production line with the faithfulness gate; the day-by-day process (sessions by kind, human messages); outcome distribution by area; cost by role and tier; tier-assignment matrix.

## Honest-limits checklist
Prompt wording not ablated; channels of some problems unverified (say which); cost savings are upper bounds unless paired; shared blind spots between prover and referee; context/why-it-matters texts drafted by agents and only script-checked; bibliography metadata agent-extracted (flag uncertain entries); the paper is a case study of one field and one team of tools.

## Results appendix: uniform boxes
Each claim: label, title, area, verdict, **Origin** (H/F/O wording), **Context**, **Statement** (verbatim from the frozen registry), **Why it matters**. `amr_paper_boxes` renders these from `.amr/claims.json` (fields `context`, `why`, `title`, `area`). Number statements; cross-reference with `\hyperref`.

## Build discipline
Every number in the text comes from a generated macro file (`numbers*.tex`) built from data files by scripts; hand counts live in `manual_numbers.tex` only. One build script regenerates data → tables → figures → PDF; the build must end with 0 errors and 0 undefined references. Do not edit generated files by hand.
