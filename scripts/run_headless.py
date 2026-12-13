#!/usr/bin/env python3
"""Headless driver: run the scheduler's tasks as separate worker sessions and record their reports. This process is the LEAD:
the only writer of the registry and ledger; workers get a brief on stdin and return a report as their final message.

  run_headless.py PROJECT                  # DRY RUN (default): print the plan, spend nothing
  run_headless.py PROJECT --go --max-tasks 4 --rounds 2 [--parallel 3] [--lake-dir DIR] [--roles prover,referee_line]

Costs real tokens (the default worker is `claude -p`, which uses your Claude Code login). Per-task budget caps are in policy.json.
It never freezes statements, never sets a verdict and never calls a claim FULL: owner and lead gates stay with you.
"""
import argparse, hashlib, json, os, queue, re, shlex, signal, subprocess, sys, threading, time, uuid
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


def run_worker(cmd_tpl, policy, task, project, env, report_file):
    """Run one worker in its own process group. With `--output-format stream-json` the worker's final answer arrives as a
    `result` event; the driver stops reading there and ends the group, so a child process that keeps the pipe open cannot hang the
    run (seen in the first live pilot). On a time-out the group is ended and the report file the brief asked for is read instead."""
    role = task["role"]
    model = policy["models"].get(role, "opus"); budget = policy["budget_usd"].get(role, 5)
    cmd = shlex.split(cmd_tpl.format(model=model, budget=budget))
    brief = task["brief"] + (f"\n\nAlso write exactly the same JSON object to this file before you finish: {report_file}\n"
                             "Do not leave background processes running when you finish.\n")
    try:
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, cwd=project,
                             env=env, start_new_session=True)
    except OSError as e:
        return {"rc": -1, "text": "", "cost": None, "err": str(e), "how": "not started"}
    p.stdin.write(brief); p.stdin.close()
    q = queue.Queue()
    threading.Thread(target=lambda: [q.put(l) for l in p.stdout] + [q.put(None)], daemon=True).start()
    deadline = time.time() + policy.get("timeout_s", 3600)
    raw, result, cost, how = [], None, None, "exited"
    while True:
        try:
            line = q.get(timeout=max(0.1, deadline - time.time()))
        except queue.Empty:
            how = "timeout"; break
        if line is None:
            break
        raw.append(line)
        try:
            ev = json.loads(line)
        except Exception:
            continue
        if isinstance(ev, dict) and ev.get("type") == "result":
            result, cost, how = ev.get("result") or "", ev.get("total_cost_usd"), "result event"
            break
        if isinstance(ev, dict) and "result" in ev and "type" not in ev:
            result, cost = ev["result"], ev.get("total_cost_usd")
    if p.poll() is None:                     # the worker's own process group only (started above)
        try:
            os.killpg(p.pid, signal.SIGTERM); p.wait(timeout=10)
        except Exception:
            try: os.killpg(p.pid, signal.SIGKILL)
            except Exception: pass
    text = result if result is not None else "".join(raw)
    if not parse_report(text) and Path(report_file).exists():
        text = "```json\n" + Path(report_file).read_text() + "\n```"; how += " + report file"
    rc = 0 if (result is not None or how.endswith("report file") or p.returncode == 0) else (p.returncode or -1)
    return {"rc": rc, "text": text, "cost": cost, "err": (p.stderr.read()[-400:] if p.stderr and how == "exited" else ""), "how": how}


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
    ap.add_argument("--force-role", default="", help="lead override: run this role on --labels now, outside the scheduler's order (logged)")
    ap.add_argument("--note-file", default="", help="with --force-role: a file whose text is appended to the brief as the lead's note")
    a = ap.parse_args()
    project = str(Path(a.project).expanduser().resolve())
    policy = json.loads(Path(a.policy).read_text())
    cmd_tpl = a.worker_cmd or policy["worker_cmd"]
    roles = set(filter(None, a.roles.split(","))); labels = list(filter(None, a.labels.split(",")))
    env = dict(os.environ, LAKE_DIR=a.lake_dir) if a.lake_dir else dict(os.environ)
    db = Path(project) / ".amr" / "claims.json"
    for rnd in range(1, a.rounds + 1):
        if a.force_role:
            if not labels:
                sys.exit("--force-role needs --labels")
            note = Path(a.note_file).read_text() if a.note_file else ""
            tasks = [flow.task_for(project, L, a.force_role, "lead override of the scheduler order", note) for L in labels][: a.max_tasks]
            plan = {"tasks": tasks, "n_tasks": len(tasks), "gates": []}
            if a.go:
                core.log(project, f"lead override: {a.force_role} on {', '.join(labels)} outside the scheduler order", who="driver")
        else:
            plan = flow.next_tasks(project, 200, labels or None)
            tasks = [t for t in plan["tasks"] if not roles or t["role"] in roles][: a.max_tasks]
        print(f"\n== round {rnd}: {len(tasks)} task(s) of {plan['n_tasks']}; {len(plan['gates'])} gate(s) for you")
        for g in plan["gates"]:
            print(f"   GATE [{g['gate']}] {g['label']}: {g['what']}")
        for t in tasks:
            print(f"   TASK {t['label']:20s} {t['role']:24s} model={policy['models'].get(t['role'],'opus'):7s} budget<=${policy['budget_usd'].get(t['role'],5)}  {t['why']}")
        if a.force_role and rnd > 1:
            break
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
        rfile = lambda t: str(Path(project) / "teams" / re.sub(r"[^A-Za-z0-9_.-]", "_", t["label"]) / f"REPORT-{sessions[id(t)]}.json")
        with ThreadPoolExecutor(max_workers=a.parallel) as ex:
            results = list(ex.map(lambda t: run_worker(cmd_tpl, policy, t, project, env, rfile(t)), tasks))
        if hashlib.sha256(db.read_bytes()).hexdigest() != before:
            sys.exit("ABORT: a worker modified .amr/claims.json (only the lead writes the registry). Nothing was recorded; inspect the folders.")
        for t, r in zip(tasks, results):          # sequential: this process is the single writer
            s = sessions[id(t)]
            core.log(project, f"worker {s} ({t['role']} on {t['label']}) rc={r['rc']} cost={r['cost']} ended by {r['how']}", who="driver")
            rep = parse_report(r["text"]) if r["rc"] == 0 else None
            if rep is None:
                print(f"   ! {s}: no usable report (rc={r['rc']}) {r['err']}"); continue
            try:
                print(f"   ok {s}: {json.dumps(apply(project, t, s, rep, a.lake_dir), default=str)[:200]}")
            except (core.AmrError, KeyError) as e:
                print(f"   ! {s}: report refused by the rules: {e}")
                core.log(project, f"report of {s} refused: {e}", who="driver")


main()
