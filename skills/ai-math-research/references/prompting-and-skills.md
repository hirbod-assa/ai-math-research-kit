# Prompting is crucial but one part of the process

Components, in the order we would rank them for trustworthiness: **verifier** (Lean kernel, exact computation) > **context isolation** (agents that have not seen the argument they check) > **gates and rules** (frozen targets, owner gate, rebuild) > **skills** (loadable toolbox with conditions) > **briefs** (prompts). A prompt is read once by one agent; a skill, rule, gate or check applies to every agent every time. We ran no prompt-wording ablation: this ranking is our reading of the record.

## What a brief contains (a file, not a chat message)
- **Why:** the owner's reaction to the previous round, so the agent knows what was found lacking.
- **Task and place:** deliverable, folder it may write, folders it may read.
- **Criteria stated as tests**, not adjectives ("hard" = name the standard argument and where it breaks; give an established nontrivial case; report falsification attempts including near misses).
- **Evidence the agent must produce:** what was searched in the corpus, which script ran and where it is kept.
- **Constraints of machine and rules:** one compile at a time under a memory cap, narrow imports, no internet, no document edits, never end processes by pattern, literature theorems only as explicit hypotheses.
- **Stop rule and order of work:** cheapest upgrades first; report if a claim takes ~1 hour without progress.
- **Shape of the answer:** findings first, then each claim with old/new verdict, then what is left and why.
Briefs are versioned: each wave points to the previous and states only what changes, so rules accumulate. Briefs are written by the lead, not the owner.

## Lessons
1. Turn complaints into checkable criteria ("better conjectures" changes little; a definition of hard and meaningful does).
2. Rules come from failures: each standing rule is one sentence of prompt answering a mistake.
3. Ask for honest status and for the first step that could fail.
4. Stop rules and escalation are part of the prompt — the cheapest cost control found.
5. Do not send the agent what it does not need; scrub briefs for outside agents of project and personal details.

## Failures and what resolved them (prompt alone?)
Printed statement false/hidden hypothesis → Lean + lead comparison + owner gate (no). Vacuous formal model → lead's reading + witness (partly). Citation dropped a condition → sampled audits (partly). Hypothesis named after a theorem → lead audit + real formalisation (no). Referee blind spots → context isolation + exact computation (no). OOM → runner script (no). Cost ahead of progress → tier policy + stop rules (partly).

# Skills (two senses)
**Capabilities observed** (graded by the lead, qualitative): literature absorption & toolbox distillation strong; conjecture formulation adequate; falsification with exact computation strong; proof construction strong–adequate; independent refereeing adequate (shares blind spots); prior-art search adequate (effective only before recording, generic terms); formal statement writing weak–adequate; Lean proof engineering strong at large tiers; certificates inside the kernel strong; scientific writing strong (risk: over-claiming); orchestration adequate.
**Skill files produced:** one per theme + an atlas that routes a question to a theme. Fixed structure: core objects with every symbol defined; named proof patterns with papers using them; "if you need X then result Y under conditions C"; one line per paper; decision procedure for a new problem; pitfalls. A skill is only as safe as the *conditions* it records alongside each result.
**Operational skills the pipeline needs:** freeze and manage targets; brief a helper; run a Lean worker under a cap and slot lock; rebuild and verify a worker's output; resume a stopped worker from its progress file.
