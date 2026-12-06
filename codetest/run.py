"""codetest/run.py — can a local model help program fcad? Measure it on real fcad work.

    .venv/bin/python codetest/run.py                         # default models, 3 tries per task
    .venv/bin/python codetest/run.py qwen2.5-coder:7b        # one model
    .venv/bin/python codetest/run.py --runs 1 gemma3:4b      # quicker
    .venv/bin/python codetest/run.py --check                 # only check the tests against the reference code

How it works:
  * every task is a piece of fcad work from 2026-12-06, written as a short assignment
  * the model answers through Ollama (local); we take the first ``` code block from its answer
  * that code runs in a JavaScript engine (mini-racer) against fixed tests: no judging by eye
  * the reference answer is the code Claude wrote that day; --check proves the tests accept it
Results: a table on screen and in codetest/results/<time>.md, with every raw answer beside it.
"""
import json, os, re, sys, time, urllib.request
from datetime import datetime
from py_mini_racer import MiniRacer

HERE = os.path.dirname(os.path.abspath(__file__))
OLLAMA = "http://127.0.0.1:11434/api/chat"
MODELS = ["gemma3:4b", "qwen2.5-coder:7b"]
RULES = ("You are a careful programmer. Answer with exactly one fenced code block containing only the "
         "requested code, no explanation.")

# Each task: name, the assignment, the reference code (Claude's), and tests: (expression, expected result).
# Tests compare JSON values, so [1,2] == [1,2] and {"a":1} == {"a":1}.
TASKS = [
 dict(name="Grid grows",
  ask="""Write a JavaScript function `gridSize(words)` for a word-search game.
`words` is an array of uppercase strings. Return the grid size N (the grid is N x N):
N is at least 10, at least the length of the longest word, and at least ceil(sqrt(totalLetters * 1.8)),
where totalLetters is the sum of all word lengths. N is never more than 18.""",
  ref="""function gridSize(words){const total=words.reduce((n,w)=>n+w.length,0);
 return Math.min(18,Math.max(10,...words.map(w=>w.length),Math.ceil(Math.sqrt(total*1.8))))}""",
  tests=[("gridSize(['FERN','BOS'])",10), ("gridSize(['GELIJKMOEDIGHEID'])",16),
         ("gridSize(Array(20).fill('ABCDEFGHI'))",18), ("gridSize(Array(30).fill('ABCDEFGHIJ'))",18),
         ("gridSize(['ABCDEFGHIJKL'])",12), ("gridSize(Array(12).fill('ABCDEFGH'))",14),
         ("gridSize(['ABCDEFGHIJKLMNOPQRSTU'])",18)]),

 dict(name="Snap a drag",
  ask="""Write a JavaScript function `snap(r0, c0, r, c, N)` for a word-search grid of N x N cells.
The player drags from cell (r0,c0) to cell (r,c). Snap the drag onto a straight line:
let dr=r-r0, dc=c-c0. If |dr| < |dc|/2 the line is horizontal (dr=0); else if |dc| < |dr|/2 it is vertical (dc=0);
otherwise it is diagonal. The length is max(|dr|,|dc|) and the step is (sign(dr), sign(dc)).
If the end cell would fall outside the grid, shorten the length until it is inside (rows and columns 0..N-1).
Return an object {r1, c1, len} with the end cell and the length.""",
  ref="""function snap(r0,c0,r,c,N){let dr=r-r0,dc=c-c0;
 if(Math.abs(dr)<Math.abs(dc)/2)dr=0;else if(Math.abs(dc)<Math.abs(dr)/2)dc=0;
 let len=Math.max(Math.abs(dr),Math.abs(dc));const sr=Math.sign(dr),sc=Math.sign(dc);
 while(len>0&&(r0+sr*len<0||r0+sr*len>=N||c0+sc*len<0||c0+sc*len>=N))len--;
 return{r1:r0+sr*len,c1:c0+sc*len,len}}""",
  tests=[("snap(2,2,2,7,10)",{"r1":2,"c1":7,"len":5}), ("snap(2,2,3,7,10)",{"r1":2,"c1":7,"len":5}),
         ("snap(0,0,6,1,10)",{"r1":6,"c1":0,"len":6}), ("snap(0,0,4,5,10)",{"r1":5,"c1":5,"len":5}),
         ("snap(8,8,8,8,10)",{"r1":8,"c1":8,"len":0}), ("snap(5,5,0,9,10)",{"r1":1,"c1":9,"len":4}),
         ("snap(1,1,7,8,8)",{"r1":7,"c1":7,"len":6})]),

 dict(name="Same page, other branch",
  ask="""Write a JavaScript function `otherBranch(href, branch)`.
A website has three versions: live at https://vvnoah.github.io/fcad/ , stage at https://vvnoah.github.io/fcad/stage/
and dev at https://vvnoah.github.io/fcad/dev/ . Each version has the same pages, for example woordzoeker/.
Given the address `href` of the current page (in any version, possibly with ?query or #hash) and the wanted
version `branch` ('live', 'stage' or 'dev'), return the address of the same page in that version, without query or hash.
Careful: a page folder may itself start with the letters dev or stage, like development/.""",
  ref="""function otherBranch(href,branch){const SITE='https://vvnoah.github.io/fcad/';
 let rel=href.split(/[?#]/)[0].slice(SITE.length);
 for(const b of ['stage/','dev/'])if(rel.startsWith(b)){rel=rel.slice(b.length);break}
 return SITE+(branch==='live'?'':branch+'/')+rel}""",
  tests=[("otherBranch('https://vvnoah.github.io/fcad/dev/woordzoeker/?x=1#a','live')","https://vvnoah.github.io/fcad/woordzoeker/"),
         ("otherBranch('https://vvnoah.github.io/fcad/woordzoeker/','stage')","https://vvnoah.github.io/fcad/stage/woordzoeker/"),
         ("otherBranch('https://vvnoah.github.io/fcad/','dev')","https://vvnoah.github.io/fcad/dev/"),
         ("otherBranch('https://vvnoah.github.io/fcad/stage/','stage')","https://vvnoah.github.io/fcad/stage/"),
         ("otherBranch('https://vvnoah.github.io/fcad/development/','dev')","https://vvnoah.github.io/fcad/dev/development/"),
         ("otherBranch('https://vvnoah.github.io/fcad/dev/stagecraft/index.html','live')","https://vvnoah.github.io/fcad/stagecraft/index.html")]),

 dict(name="Does a word fit",
  ask="""Write a JavaScript function `canPlace(grid, word, r, c, dr, dc)` for building a word search.
`grid` is an array of rows; each cell is '' (empty) or one uppercase letter. Place `word` starting at row r, column c,
stepping (dr, dc) per letter (each -1, 0 or 1). Return true if every letter stays inside the grid and lands on a cell
that is empty or already holds that same letter; otherwise false. Do not change the grid.""",
  ref="""function canPlace(g,w,r,c,dr,dc){for(let k=0;k<w.length;k++){const y=r+dr*k,x=c+dc*k;
 if(y<0||y>=g.length||x<0||x>=g[y].length)return false;if(g[y][x]&&g[y][x]!==w[k])return false}return true}""",
  tests=[("canPlace([['','',''],['','',''],['','','']],'BOS',0,0,0,1)",True),
         ("canPlace([['','',''],['','',''],['','','']],'BOOM',0,0,0,1)",False),
         ("canPlace([['','',''],['','O',''],['','','']],'BOS',0,0,1,1)",True),
         ("canPlace([['','',''],['','A',''],['','','']],'BOS',0,0,1,1)",False),
         ("canPlace([['','',''],['','',''],['','','']],'BOS',2,2,-1,-1)",True),
         ("canPlace([['','',''],['','',''],['','','']],'BOS',0,2,0,1)",False),
         ("(()=>{const g=[['','',''],['','',''],['','','']];canPlace(g,'BOS',0,0,0,1);return g[0].join('')})()","")]),

 dict(name="Fix a bug",
  ask="""This JavaScript function has a bug. Fix it and return the whole corrected function.

```js
// A grid of C columns and R rows, stored as one array: cell i is at row Math.floor(i/C), column i%C.
// grid[i] is 't' (tree, blocked), 'g' (grass, open) or 'h' (the house, the goal).
// path is the list of cells walked so far; its last cell is where we stand.
// Return the next cell to step to on a shortest route to `goal` over open cells not already in path,
// or, if the goal can't be reached, the cell before the last one in path (or -1 if there is none).
function nextStep(grid, C, R, path, goal) {
  const last = path[path.length - 1], prev = new Map([[last, -1]]), q = [last];
  const nb = i => [i - C, i + C, i - 1, i + 1].filter(j => j >= 0 && j < C * R);
  while (q.length) {
    const i = q.shift();
    if (i === goal) break;
    for (const j of nb(i))
      if (!prev.has(j) && !path.includes(j) && (grid[j] === 'g' || grid[j] === 'h')) { prev.set(j, i); q.push(j); }
  }
  if (!prev.has(goal)) return path.length > 1 ? path[path.length - 2] : -1;
  let n = goal;
  while (prev.get(n) !== last) n = prev.get(n);
  return n;
}
```""",
  ref="""function nextStep(grid,C,R,path,goal){const last=path[path.length-1],prev=new Map([[last,-1]]),q=[last];
 const nb=i=>{const o=[],r=Math.floor(i/C),c=i%C;if(r>0)o.push(i-C);if(r<R-1)o.push(i+C);if(c>0)o.push(i-1);if(c<C-1)o.push(i+1);return o};
 while(q.length){const i=q.shift();if(i===goal)break;
  for(const j of nb(i))if(!prev.has(j)&&!path.includes(j)&&(grid[j]==='g'||grid[j]==='h')){prev.set(j,i);q.push(j)}}
 if(!prev.has(goal))return path.length>1?path[path.length-2]:-1;
 let n=goal;while(prev.get(n)!==last)n=prev.get(n);return n}""",
  tests=[("nextStep(['g','g','h'],3,1,[0],2)",1),
         ("nextStep(['g','t','h','g','g','g'],3,2,[0],2)",3),
         # the bug: stepping left from the start of a row wraps to the end of the row above
         ("nextStep(['g','t','h','g','t','t'],3,2,[3],2)",-1),
         ("nextStep(['g','t','h', 'g','t','t'],3,2,[3,0],2)",3),
         ("nextStep(['h','t','g','t','t','g'],3,2,[5],0)",-1),
         ("nextStep(['h','t','g','t','t','g'],3,2,[2,5],0)",2)]),

 dict(name="Add a project (3 files)",
  ask="""In the fcad website, every plain web project needs three edits. Add a new project: folder `kleurplaat/`,
menu label `Kleurplaat`, description `Colour in your own drawings.`

File nav.js has:
```js
const PAGES = [
  ['', 'fcad'],
  ['birdhouse/', 'Birdhouse'],
  ['woordzoeker/', 'Woordzoeker'],
];
```
File .github/workflows/pages.yml has:
```bash
for p in woordbord woordzoeker roodkapje; do
```
File index.html has:
```html
<a href="woordzoeker/">Woordzoeker <span>Word search like in the paper.</span></a>
```
Answer with one ```json block: an object with keys "pages", "workflow" and "index", each holding the full new
text of that snippet (the whole PAGES array, the whole for-line, and the index.html links: the old one plus the new one).""",
  ref='''{"pages":"const PAGES = [\\n  ['', 'fcad'],\\n  ['birdhouse/', 'Birdhouse'],\\n  ['woordzoeker/', 'Woordzoeker'],\\n  ['kleurplaat/', 'Kleurplaat'],\\n];",
"workflow":"for p in woordbord woordzoeker roodkapje kleurplaat; do",
"index":"<a href=\\"woordzoeker/\\">Woordzoeker <span>Word search like in the paper.</span></a>\\n<a href=\\"kleurplaat/\\">Kleurplaat <span>Colour in your own drawings.</span></a>"}''',
  # the answer is JSON: the tests look inside it with a little JavaScript
  json=True,
  tests=[("(()=>{const P=eval(A.pages.replace(/^\\s*const PAGES\\s*=\\s*/,'').replace(/;\\s*$/,''));return P.length})()",4),
         ("(()=>{const P=eval(A.pages.replace(/^\\s*const PAGES\\s*=\\s*/,'').replace(/;\\s*$/,''));return P.some(([p,t])=>p==='kleurplaat/'&&t==='Kleurplaat')})()",True),
         ("/^for p in( \\w+)* kleurplaat( \\w+)*; do$/.test(A.workflow.trim()) && /woordbord/.test(A.workflow) && /roodkapje/.test(A.workflow)",True),
         ("/href=\"kleurplaat\\/\"/.test(A.index) && /Colour in your own drawings\\./.test(A.index)",True),
         ("/href=\"woordzoeker\\/\"/.test(A.index)",True)]),
]


def ask_model(model, prompt):
    """One answer from a local model, and how long it took."""
    body = json.dumps({"model": model, "stream": False, "keep_alive": "10m",
                       "options": {"temperature": 0.2, "num_ctx": 8192},   # a little room for the code
                       "messages": [{"role": "system", "content": RULES}, {"role": "user", "content": prompt}]}).encode()
    # If Fern (or anything else) swaps models on the GPU meanwhile, a request can get lost: wait 3 min, then try once more.
    for attempt in (1, 2):
        t = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(OLLAMA, body, {"Content-Type": "application/json"}), timeout=180) as r:
                return json.load(r)["message"]["content"], time.time() - t
        except OSError as e:
            if attempt == 2:
                return f"(no answer: {e})", time.time() - t


def code_of(answer):
    """The first ``` block of an answer (or the whole answer if it has none)."""
    m = re.search(r"```[\w-]*\n(.*?)```", answer, re.S)
    return (m.group(1) if m else answer).strip()


def score(task, code):
    """Run the tests on this code. Returns (passed, total, first problem or '')."""
    js = MiniRacer()
    try:
        js.eval(f"var A = {code};" if task.get("json") else code)
    except Exception as e:
        return 0, len(task["tests"]), f"doesn't run: {str(e).splitlines()[0][:80]}"
    passed, problem = 0, ""
    for expr, want in task["tests"]:
        try:
            got = json.loads(js.eval(f"JSON.stringify({expr})"))
        except Exception as e:
            got = f"error: {str(e).splitlines()[0][:60]}"
        if got == want:
            passed += 1
        elif not problem:
            problem = f"{expr[:60]} gave {json.dumps(got)[:50]}, wanted {json.dumps(want)[:50]}"
    return passed, len(task["tests"]), problem


def main():
    args = sys.argv[1:]
    runs = int(args[args.index("--runs") + 1]) if "--runs" in args else 3
    if "--runs" in args:
        del args[args.index("--runs"):args.index("--runs") + 2]

    if "--check" in args:                                    # the tests must accept Claude's reference code
        for t in TASKS:
            p, n, why = score(t, t["ref"])
            print(f"{'ok ' if p == n else 'BAD'} {t['name']:<26} {p}/{n} {why}")
        return

    models = args or MODELS
    stamp = datetime.now().strftime("%Y%m%d-%H%M")
    out = os.path.join(HERE, "results"); os.makedirs(out, exist_ok=True)
    rows, raw = [], []
    for model in models:
        for t in TASKS:
            full, tests, secs, notes = 0, 0.0, 0.0, []
            for k in range(runs):
                answer, s = ask_model(model, t["ask"])
                p, n, why = score(t, code_of(answer))
                full += p == n; tests += p / n; secs += s
                if why: notes.append(why)
                raw.append(f"## {model} · {t['name']} · try {k + 1}: {p}/{n} tests, {s:.0f} s\n\n{answer}\n")
                print(f"{model:<18} {t['name']:<26} try {k + 1}: {p}/{n}  {s:4.0f} s  {why}", flush=True)
            rows.append((model, t["name"], full, runs, tests / runs, secs / runs, notes[0] if notes else ""))

    # The summary: per model and task, how often it was fully right, and the average share of tests passed.
    lines = [f"# Local models as fcad programmer — {stamp}", "",
             f"{runs} tries per task; a try counts as right only if every test passes. Reference: Claude's code, all right.", "",
             "| Model | Task | Fully right | Tests passed | Seconds | First problem |", "|---|---|---|---|---|---|"]
    lines += [f"| {m} | {t} | {f}/{r} | {p:.0%} | {s:.0f} | {w.replace('|', '/')} |" for m, t, f, r, p, s, w in rows]
    lines += ["", "| Model | Tasks fully right (of all tries) |", "|---|---|"]
    for m in models:
        mine = [x for x in rows if x[0] == m]
        lines.append(f"| {m} | {sum(x[2] for x in mine)}/{sum(x[3] for x in mine)} |")
    report = "\n".join(lines) + "\n"
    open(os.path.join(out, f"{stamp}.md"), "w").write(report)
    open(os.path.join(out, f"{stamp}-answers.md"), "w").write("\n".join(raw))
    print("\n" + report + f"\nsaved in codetest/results/{stamp}.md (answers: {stamp}-answers.md)")


if __name__ == "__main__":
    main()
