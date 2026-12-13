#!/usr/bin/env python3
"""Stand-in for `claude -p`: reads a brief on stdin, answers with a canned report for its role. Used by tests/test_driver.py."""
import json, re, sys
brief = sys.stdin.read()
role = re.match(r"\s*ROLE:\s*([a-z_ ]+)", brief).group(1).strip()
m = re.search(r"Claim under work: (\S+)", brief); label = m.group(1) if m else "?"
if "TAMPER" in sys.argv:
    open(".amr/claims.json", "a").write(" ")
R = {
 "literature scout": {"conclusion": "novel", "corpus_queries": ["unimodal marginals bound"], "web_queries": ["worst case sum unimodal marginals"], "web_hits": [], "notes": "stub"},
 "juror": {},
 "attacker for juror the proposer's conjectures": {"verdict": "survives", "checked": ["small n"], "not_checked": ["n>3"], "commands": ["python stub.py"], "fatal_defects": []},
 "explorer (round 0)": {"verdict": "promising", "checked": [], "not_checked": ["all"], "notes": "stub"},
 "prover": {"proof_file": "proof.tex", "proved": "x", "not_proved": ""},
 "referee (line by line)": {"verdict": "accept", "checked": ["all"], "not_checked": ["numerics"], "fatal_defects": []},
 "referee (independent reconstruction)": {"verdict": "accept", "checked": ["rebuilt"], "not_checked": ["n>4"], "commands": ["python r.py"], "fatal_defects": []},
}
key = next((k for k in R if role.startswith(k.split(" for ")[0].split(" (")[0])), None)
if role.startswith("prover"):
    open("proof.tex", "w").write("stub proof, written by " + role)
rep = next((v for k, v in R.items() if role.startswith(k.split(" (")[0].split(" for ")[0])), {})
if role.startswith("referee"):
    rep = R["referee (line by line)"] if "line by line" in role else R["referee (independent reconstruction)"]
print("worker output\n```json\n" + json.dumps(rep) + "\n```")
