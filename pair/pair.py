"""pair.py — pair programming with a local model: it drafts, you correct, it learns from both.

    ai pair new "a script that ..."  [file ...]   # qwen writes a draft; files you name are given as context
    ai pair done                                  # you finished correcting: save the lesson
    ai pair list                                  # all lessons so far

How a round goes:
  1. `new` makes a folder pair/lessons/NNN-<name>/ with task.md, draft.<ext> (qwen's) and mine.<ext> (a copy).
     The draft is committed to git: "qwen draft".
  2. You edit mine.<ext> by hand until it is how YOU want it. Your hand, your style: that is the lesson.
  3. `done` commits your version ("my fix") and adds the pair to lessons.jsonl:
     {task, draft, mine} = what it did itself, and what you made of it.
Learning right away: every new draft gets your last 3 finished lessons as examples (task + your version),
so qwen copies your style before any real training. Later the same lessons.jsonl feeds a training run.
"""
import json, os, re, subprocess, sys, urllib.request
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
LESSONS = os.path.join(HERE, "lessons")
LOG = os.path.join(HERE, "lessons.jsonl")
MODEL = os.environ.get("PAIR_MODEL", "qwen2.5-coder:7b")
OLLAMA = "http://127.0.0.1:11434/api/chat"
EXT = {"bash": "sh", "sh": "sh", "shell": "sh", "python": "py", "py": "py",
       "javascript": "js", "js": "js", "html": "html", "css": "css", "gdscript": "gd"}
RULES = ("You are the driver in pair programming; the user will correct your draft. "
         "Write the smallest thing that works. Comment it so it reads as a lesson. "
         "Answer with exactly one fenced code block (with its language), no text outside it.")


def git(*args):
    """Run git in this repo, quietly; the result goes in the lesson history."""
    subprocess.run(["git", "-C", HERE, *args], check=True, stdout=subprocess.DEVNULL)


def push():
    """Send the lesson to GitHub, so the Werkplaats page shows it. No internet? It goes along next time."""
    if subprocess.run(["git", "-C", HERE, "push", "-q"], capture_output=True).returncode:
        print("(nog niet naar GitHub: geen verbinding? volgende keer gaat het mee)")


def lessons():
    return [json.loads(l) for l in open(LOG, encoding="utf-8")] if os.path.exists(LOG) else []


def ask(task, context):
    """qwen's draft, with your last 3 lessons as examples of how you want it."""
    msgs = [{"role": "system", "content": RULES}]
    for l in lessons()[-3:]:                                 # learn from you, right away
        msgs += [{"role": "user", "content": l["task"]},
                 {"role": "assistant", "content": f"```{l['lang']}\n{l['mine']}\n```"}]
    msgs.append({"role": "user", "content": task + context})
    body = json.dumps({"model": MODEL, "stream": True, "keep_alive": "10m",
                       # num_predict: stop after ~1500 tokens, so a model stuck repeating itself can't run forever
                       # num_ctx 6144: enough for a file or two, and it all fits on the 6 GB graphics card
                       "options": {"temperature": 0.3, "num_ctx": 6144, "num_predict": 1500}, "messages": msgs}).encode()
    req = urllib.request.Request(OLLAMA, body, {"Content-Type": "application/json"})
    answer = ""
    with urllib.request.urlopen(req, timeout=120) as r:      # 120 s without a single word = something is wrong
        for line in r:                                        # show it live, piece by piece
            piece = json.loads(line).get("message", {}).get("content", "")
            print(piece, end="", flush=True); answer += piece
    print()
    m = re.search(r"```([\w+-]*)\n(.*?)```", answer, re.S)
    return (m.group(1).lower() or "txt", m.group(2)) if m else ("txt", answer)


def new(task, files):
    context = "".join(f"\n\nFile {f}:\n```\n{open(f, encoding='utf-8').read()}\n```" for f in files)
    print(f"{MODEL} schrijft een eerste versie…", flush=True)
    lang, code = ask(task, context)
    ext = EXT.get(lang, lang or "txt")
    n = len(os.listdir(LESSONS)) + 1 if os.path.isdir(LESSONS) else 1
    name = re.sub(r"[^a-z0-9]+", "-", task.lower())[:40].strip("-")
    d = os.path.join(LESSONS, f"{n:03d}-{name}")
    os.makedirs(d)
    open(os.path.join(d, "task.md"), "w").write(f"# {task}\n\nlang: {lang}\nfiles: {', '.join(files) or '-'}\n")
    for f in (f"draft.{ext}", f"mine.{ext}"):
        open(os.path.join(d, f), "w").write(code)
        if ext in ("sh", "py"):
            os.chmod(os.path.join(d, f), 0o755)               # a script: make it runnable
    git("add", d); git("commit", "-m", f"pair {n:03d}: qwen draft — {task[:60]}", "--", d)   # only this lesson
    push()
    print(f"\nVerbeter nu:  {os.path.join(d, f'mine.{ext}')}\nKlaar?        ai pair done")


def done():
    if not os.path.isdir(LESSONS) or not os.listdir(LESSONS):
        sys.exit("nog geen les: begin met  ai pair new \"…\"")
    d = os.path.join(LESSONS, sorted(os.listdir(LESSONS))[-1])   # the newest lesson
    if any(l["dir"] == os.path.basename(d) for l in lessons()):
        sys.exit(f"{os.path.basename(d)} is al afgerond: begin een nieuwe met  ai pair new \"…\"")
    draft = next(f for f in os.listdir(d) if f.startswith("draft."))
    ext = draft.split(".", 1)[1]
    a = open(os.path.join(d, draft)).read()
    b = open(os.path.join(d, f"mine.{ext}")).read()
    head = open(os.path.join(d, "task.md")).read().splitlines()
    lesson = {"dir": os.path.basename(d), "when": datetime.now().isoformat(timespec="seconds"),
              "task": head[0].lstrip("# "), "lang": head[2].split(": ", 1)[1], "model": MODEL,
              "draft": a, "mine": b, "changed": a != b}
    open(LOG, "a", encoding="utf-8").write(json.dumps(lesson, ensure_ascii=False) + "\n")
    git("add", d, LOG); git("commit", "-m", f"pair {lesson['dir'][:3]}: my fix" + ("" if a != b else " (accepted as is)"), "--", d, LOG)
    push()
    # how much did you change? (git's own count of lines removed and added)
    stat = subprocess.run(["git", "-C", HERE, "diff", "--no-index", "--shortstat", os.path.join(d, draft),
                           os.path.join(d, f"mine.{ext}")], capture_output=True, text=True).stdout.strip()
    print(f"les {lesson['dir']} bewaard. {stat or 'Niets veranderd: goed gedaan, qwen.'}")
    print(f"{len(lessons())} lessen in totaal.")


def show():
    for l in lessons():
        print(f"{l['dir']:<48} {'verbeterd' if l['changed'] else 'goed zo'}")
    open_ = [d for d in sorted(os.listdir(LESSONS))] if os.path.isdir(LESSONS) else []
    done_ = {l["dir"] for l in lessons()}
    for d in open_:
        if d not in done_:
            print(f"{d:<48} open: verbeter mine.* en dan  ai pair done")


if __name__ == "__main__":
    cmd, rest = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("list", [])
    if cmd == "new" and rest:
        new(rest[0], rest[1:])
    elif cmd == "done":
        done()
    elif cmd == "list":
        show()
    else:
        print(__doc__)
