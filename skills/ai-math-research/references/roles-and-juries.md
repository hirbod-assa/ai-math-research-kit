# Roles and juries

Roles are defined by what the helper may and must do, not by the model behind it. One role per helper session.

| Role | Task and constraints |
|---|---|
| Juror (reader) | Reads one theme; writes notes with line citations, a toolbox (skill) and conjectures labelled DERIVED/INFERRED; every factual claim has a citation or an honest label. |
| Attacker | Tries to break, trivialise or pre-empt each conjecture of one juror; restates it first, attacks *before* reading the evidence, with its own code. |
| Explorer | Round 0 of a problem team; each uses a different method. A method that duplicates one on the board must be changed; renaming does not count. |
| Literature scout | Searches the pooled corpus and the open web with **generic mathematical terms only**, before a result is recorded as new. |
| Prover | Complete argument for a frozen target; every step labelled: by hand / exact computation / numerical / cited / heuristic. |
| Counterexample hunter | Each counterexample carries the claim refuted, the reproducing command and the scope tested (sizes, laws, precision). A search that finds nothing is not a proof. |
| Referee | Fresh context, adversarial, assumes every step wrong until checked. *Line-by-line* checks each step; *independent-reconstruction* rebuilds the result from definitions with its own code on laws the author did not use. One concrete fatal defect rejects. Every report lists what was **not** checked. |
| Global reader | Reads a whole note for gaps, inconsistencies, over-claims. |
| Writer / typesetter | Turns refereed material into a note against the frozen targets; may not change a hypothesis or conclusion. |
| Pooled-literature reader | Reads outside papers to build the prior-art base. |
| Lean worker | Formalises a claim, writes a header setting each Lean definition against the printed one, reports a verdict. Counts only after the lead's rebuild. |

## The seven juries (a "jury" is any group of agents judging a body of work)
1. **Reading jury** — one juror per theme.
2. **Verification juries** — fresh verifiers: re-derive headlines with exact code; citation audits (80 sampled each); check repairs.
3. **Attack jury** — one fresh attacker per juror.
4. **Pooled-literature jury** — readers on outside papers: prior art and interface questions. Found two recorded results that were already known → the literature check moved before recording.
5. **Problem-level referees** — two kinds, several per problem.
6. **Global readers** — fresh readers per note.
7. **Formal verification** — the Lean kernel plus the lead's rebuild and statement comparison. The only jury not made of models.

## Independence of referees
Obtained by **context isolation**, not model diversity: a referee sees only the written argument, never the prover's reasoning, and is told to distrust it. Provers and referees were often the same tier, so blind spots shared by the model family remain a risk. Reduce it with (a) two kinds of referee, (b) exact computation next to the model referee, (c) the formal layer for anything that can reach it. A different model family is a different resource, not a better one: the GPT-class agent was fast on finite certificate files and poor on long developments and faithful statement reading.

## What a referee report must contain
Verdict; the exact steps checked; the commands run and their output; the first step that could fail and what was done about it; what was *not* checked; any hypothesis found missing from the theorem statement.

## Anti-patterns
- A helper that spawns helpers.
- A helper that edits the ledger or another helper's folder.
- A writer who "tidies" a hypothesis.
- A referee who reads the prover's summary instead of the proof.
- Calling a model referee's pass "verified".
