"""hermestest/run.py — does an agent around the same model do better than the model alone?

    .venv/bin/python hermestest/run.py            # all 6 codetest tasks, once each (an agent run is slow)
    .venv/bin/python hermestest/run.py 1 5        # only tasks 1 and 5

Same tasks and tests as codetest/run.py, but now Hermes Agent does the work: it gets the assignment,
must write its answer into a file itself (answer.js, or answer.json for the 3-file task), and we test that file.
Safety: every task gets its own empty folder in hermestest/work/; Hermes may write only there
(HERMES_WRITE_SAFE_ROOT), and in one-shot mode it may not run shell commands (approvals deny by default).
"""
import json, os, shutil, subprocess, sys, time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "codetest"))
import run as codetest                                   # the tasks, the tests and the scorer

MODEL = os.environ.get("HERMES_MODEL", "qwen-hermes")    # qwen2.5-coder:7b with 64k context (see Modelfile)
HERMES = os.path.expanduser("~/.local/bin/hermes")
WORK = os.path.join(HERE, "work")


def attempt(n, task):
    folder = os.path.join(WORK, f"{n}")
    shutil.rmtree(folder, ignore_errors=True); os.makedirs(folder)
    out = "answer.json" if task.get("json") else "answer.js"
    prompt = (task["ask"] + f"\n\nWrite your answer into the file {out} in the current folder, "
              "containing only the code" + (" (the JSON object)" if task.get("json") else "") +
              ". Do not do anything else.")
    env = {**os.environ, "HERMES_WRITE_SAFE_ROOT": folder, "HERMES_API_TIMEOUT": "1800"}
    t = time.time()
    try:
        r = subprocess.run([HERMES, "-z", prompt, "-m", MODEL], cwd=folder, env=env,
                           capture_output=True, text=True, timeout=1800)   # 30 min at most per task
        reply, code = r.stdout.strip(), r.returncode
    except subprocess.TimeoutExpired:
        reply, code = "(timed out after 30 min)", -1
    secs = time.time() - t
    path = os.path.join(folder, out)
    if not os.path.exists(path):                            # it didn't write the file: score what it said instead
        written, body = False, codetest.code_of(reply)
    else:
        written, body = True, open(path).read()
    p, total, why = codetest.score(task, codetest.code_of(body) if "```" in body else body)
    return dict(task=task["name"], passed=p, total=total, secs=secs, wrote_file=written, exit=code, problem=why, reply=reply)


def main():
    if not os.path.exists(HERMES):
        sys.exit("Hermes is not installed yet: see hermestest/README.md")
    pick = [int(a) for a in sys.argv[1:]] or range(1, len(codetest.TASKS) + 1)
    rows = []
    for n in pick:
        task = codetest.TASKS[n - 1]
        print(f"task {n}: {task['name']} …", flush=True)
        r = attempt(n, task)
        rows.append(r)
        print(f"   {r['passed']}/{r['total']} tests, {r['secs']:.0f} s, file written: {r['wrote_file']}  {r['problem']}", flush=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    lines = [f"# Hermes Agent + {MODEL} on the codetest tasks — {stamp}", "",
             "| Task | Tests passed | Fully right | Seconds | Wrote the file itself | First problem |", "|---|---|---|---|---|---|"]
    lines += [f"| {r['task']} | {r['passed']}/{r['total']} | {'yes' if r['passed'] == r['total'] else 'no'} | {r['secs']:.0f} | "
              f"{'yes' if r['wrote_file'] else 'no'} | {r['problem'].replace('|', '/')} |" for r in rows]
    lines += ["", f"Fully right: {sum(r['passed'] == r['total'] for r in rows)}/{len(rows)} "
              f"(model alone, codetest 2026-12-06: 2/6)"]
    open(os.path.join(HERE, "results", f"{stamp}.md"), "w").write("\n".join(lines) + "\n")
    json.dump(rows, open(os.path.join(HERE, "results", f"{stamp}.json"), "w"), indent=1, ensure_ascii=False)
    print("\n" + "\n".join(lines))


if __name__ == "__main__":
    main()
