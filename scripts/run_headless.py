#!/usr/bin/env python3
"""Headless driver: run the scheduler's tasks as separate worker sessions and record their reports. This process is the LEAD:
the only writer of the registry and ledger; workers get a brief on stdin and return a report as their final message.

  run_headless.py PROJECT                  # DRY RUN (default): print the plan, spend nothing
  run_headless.py PROJECT --go --max-tasks 4 --rounds 2 [--parallel 3] [--lake-dir DIR] [--roles prover,referee_line]

Costs real tokens (the default worker is `claude -p`, which uses your Claude Code login). Per-task budget caps are in policy.json.
It never freezes statements, never sets a verdict and never calls a claim FULL: owner and lead gates stay with you.
"""
import argparse, hashlib, json, os, re, shlex, subprocess, sys, uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "server"))
import amr_core as core, amr_flow as flow


def parse_report(text: str):
    blocks = re.findall(r"```json\s*(\{.*?\})\s*```", text, re.S)
    for b in reversed(blocks):
        try:
            return json.loads(b)
        except Exception:
            continue
    return None


def run_worker(cmd_tpl, policy, task, project, env):
    role = task["role"]
    model = policy["models"].get(role, "opus"); budget = policy["budget_usd"].get(role, 5)
    cmd = shlex.split(cmd_tpl.format(model=model, budget=budget))
    p = subprocess.run(cmd, input=task["brief"], capture_output=True, text=True, cwd=project, env=env, timeout=policy.get("timeout_s", 3600))
    out, cost = p.stdout, None
    try:
        j = json.loads(out)
        if isinstance(j, dict) and "result" in j:
            out, cost = j["result"], j.get("total_cost_usd")
    except Exception:
        pass
    return {"rc": p.returncode, "text": out, "cost": cost, "err": p.stderr[-400:]}


def apply(project, task, session, rep, lake_dir):
    L, role = task["label"], task["role"]
    if role == "literature_scout":
        return flow.record_prior_art(project, L, rep["conclusion"], rep.get("corpus_queries") or ["(none given)"], rep.get("web_queries") or [],
                                     rep.get("web_hits"), rep.get("notes", ""), "" if rep.get("web_queries") else "worker gave no web query")
    if role in flow.ROLES:
        return flow.submit_report(project, L, role, session, rep["verdict"], rep.get("checked"), rep.get("not_checked"), rep.get("commands"),
                                  rep.get("fatal_defects"), task.get("method", rep.get("method", "")), rep.get("notes", ""))
    if role == "prover":
        pf = Path(rep["proof_file"]); pf = pf if pf.is_absolute() else Path(project) / pf
        return flow.attach_proof(project, L, str(pf), session)
    if role == "lean_worker":
        if not (lake_dir and rep.get("lean_file") and rep.get("theorems")):
            return {"note": "lean report stored in ledger only (no --lake-dir, file or theorems): audit by hand"}
        lf = Path(rep["lean_file"]); lf = lf if lf.is_absolute() else Path(project) / lf
        return core.lean_audit(project, L, str(lf), rep["theorems"], compile=True, lake_dir=lake_dir)
    raise core.AmrError(f"no handler for role {role}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project"); ap.add_argument("--go", action="store_true", help="actually launch workers (default: dry run)")
    ap.add_argument("--max-tasks", type=int, default=4); ap.add_argument("--rounds", type=int, default=1); ap.add_argument("--parallel", type=int, default=2)
    ap.add_argument("--roles", default="", help="only these roles (comma-separated)"); ap.add_argument("--labels", default="")
    ap.add_argument("--policy", default=str(HERE / "policy.json")); ap.add_argument("--worker-cmd", default="", help="override the worker command template ({model},{budget})")
    ap.add_argument("--lake-dir", default="", help="Lean project dir: lean_worker reports are audited with a capped compile")
    a = ap.parse_args()
    project = str(Path(a.project).expanduser().resolve())
    policy = json.loads(Path(a.policy).read_text())
    cmd_tpl = a.worker_cmd or policy["worker_cmd"]
    roles = set(filter(None, a.roles.split(","))); labels = list(filter(None, a.labels.split(",")))
    env = dict(os.environ, LAKE_DIR=a.lake_dir) if a.lake_dir else dict(os.environ)
    db = Path(project) / ".amr" / "claims.json"
    for rnd in range(1, a.rounds + 1):
        plan = flow.next_tasks(project, 200, labels or None)
        tasks = [t for t in plan["tasks"] if not roles or t["role"] in roles][: a.max_tasks]
        print(f"\n== round {rnd}: {len(tasks)} task(s) of {plan['n_tasks']}; {len(plan['gates'])} gate(s) for you")
        for g in plan["gates"]:
            print(f"   GATE [{g['gate']}] {g['label']}: {g['what']}")
        for t in tasks:
            print(f"   TASK {t['label']:20s} {t['role']:24s} model={policy['models'].get(t['role'],'opus'):7s} budget<=${policy['budget_usd'].get(t['role'],5)}  {t['why']}")
        if not tasks or not a.go:
            if not a.go:
                print("\nDRY RUN: nothing launched. Add --go to run these workers (spends tokens on your Claude login).")
            break
        before = hashlib.sha256(db.read_bytes()).hexdigest()
        sessions = {}
        for t in tasks:
            s = f"{t['role']}-{re.sub(r'[^A-Za-z0-9]', '', t['label'])[:12]}-{uuid.uuid4().hex[:6]}"
            sessions[id(t)] = s
            bf = Path(project) / "teams" / re.sub(r"[^A-Za-z0-9_.-]", "_", t["label"]) / f"BRIEF-{s}.md"
            bf.parent.mkdir(parents=True, exist_ok=True); bf.write_text(t["brief"])
        with ThreadPoolExecutor(max_workers=a.parallel) as ex:
            results = list(ex.map(lambda t: run_worker(cmd_tpl, policy, t, project, env), tasks))
        if hashlib.sha256(db.read_bytes()).hexdigest() != before:
            sys.exit("ABORT: a worker modified .amr/claims.json (only the lead writes the registry). Nothing was recorded; inspect the folders.")
        for t, r in zip(tasks, results):          # sequential: this process is the single writer
            s = sessions[id(t)]
            core.log(project, f"worker {s} ({t['role']} on {t['label']}) rc={r['rc']} cost={r['cost']}", who="driver")
            rep = parse_report(r["text"]) if r["rc"] == 0 else None
            if rep is None:
                print(f"   ! {s}: no usable report (rc={r['rc']}) {r['err']}"); continue
            try:
                print(f"   ok {s}: {json.dumps(apply(project, t, s, rep, a.lake_dir), default=str)[:200]}")
            except (core.AmrError, KeyError) as e:
                print(f"   ! {s}: report refused by the rules: {e}")
                core.log(project, f"report of {s} refused: {e}", who="driver")


main()
