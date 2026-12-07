# tree — decisions

**Current direction:** learn how a model really works by building a small one in a shape I can
see. First a toy task (two spirals), later Birdhouse twigs in → nest suggestion out (a home-made Fern).

## 2026-12-07 — Fern starts by itself (systemd user service, like Ollama)
"Fern could not be reached" after a restart: fern_web.py was hand-started and gone. fern-autostart.sh installs
fern-web.service (starts at login, restarts on a crash). Restart with `systemctl --user restart fern-web`.

## 2026-12-06 — Cleanup: Hermes uninstalled, qwen3:4b and qwen-hermes removed (~5 GB)
Parked and unused. hermestest/ and llamacpp/ stay as the record of what was tried; reinstall with their READMEs.
Kept: gemma3:4b (Fern) and qwen2.5-coder:7b (ai pair).

## 2026-12-06 — Local models parked: focus on building apps
I know the limits (2/6 codetest, tool calls weak on 6 GB) and have the tools (codetest, ai pair, distillation plan).
Small self-contained pieces may still go through `ai pair`, so the model learns alongside; no more model projects for now.

## 2026-12-06 — Making my model smarter: context distillation of my workflow, in this order
1. llama.cpp test (real tool calls, smaller KV cache)  2. gather 50–100 pair lessons  3. first context distillation.
Teacher with my full context (CLAUDE.md, decisions, code) → student without it learns the same answers: my world in the
weights, a small fast prompt. Style, conventions, environment go in; changing facts (paths, live branch) stay looked up.
Teacher: an open model (qwen itself, or a bigger one on a rented GPU); not Claude, whose terms forbid training other models on its output.

## 2026-12-06 — Hermes Agent + qwen2.5-coder:7b: 0/6, worse than the model alone (2/6)
qwen writes tool calls out as text ({"name": "write_file", ...}) instead of calling them, so no file got written.
Hermes also needs 64k context: 30% on CPU, ~2-6 min per task. Agent harnesses need a model with real tool calling.

## 2026-12-06 — Pair programming starts: `ai pair` with qwen2.5-coder:7b
new → qwen drafts (committed), I correct mine.* by hand, done → my fix committed + lessons.jsonl {task, draft, mine}.
My last 3 lessons go along as examples, so it copies my style right away; answers stream live and stop at 1500 tokens.

## 2026-12-06 — Local models are not my programmer (yet): codetest says 2 of 6 tasks
gemma3:4b and qwen2.5-coder:7b both got 6/18 tries right: fine at small clear functions, both missed the real bug
and the 3-file change. Claude/Codex keep doing the building; a local model is the student for pair programming.

## 2026-12-06 — Later: dual coding for drawing (sketch + my words)
Pairs of a drawing and how I describe it teach the link between picture and meaning (fits fcad: draw → walk through).
Waits for the Samsung Tab S7 (needs a factory reset first); writing and programming come first.

## 2026-12-06 — Teach my model to code my way: pair programming
The model drafts, I correct; sometimes we swap (I write, it reviews). Each draft + my fix is a lesson:
imitation (fine-tune on my version) and preference (DPO: mine over its own). Git holds the pairs (draft commit, fix commit).
Style is easy to learn, skill only a little; codetest measures before and after. Start with the best scorer of codetest.

## 2026-12-06 — Fern in the phone's browser, served from the laptop (fern_web.py)
Same twigs, Tree and model as `ai fern`, only another screen. Python standard library, no framework.
Phone and laptop on the same Wi-Fi; a secret key in the address (.web-key) keeps others on the network out.

## 2026-12-06 — Fern talks back, through a small local chat model (Ollama, gemma3:4b)
I expected an answer like claude/codex; the Tree only sorts. Fern now offers another meaning and one question,
never a definition: meaning stays mine. Runs offline on the RTX 3060; without Ollama Fern just sorts as before.

## 2026-12-06 — Fern starts empty: only my own twigs
The examples were for testing the Tree; Fern itself should only know what I give it.

## 2026-12-06 — Fern as a terminal app, next to claude and codex
`ai fern`: type a thought, the Tree suggests a nest, I decide. Offline on purpose (HF_HUB_OFFLINE),
my twigs stay in fern.json outside git. The Tree helps me sort; meaning stays mine.

## 2026-12-06 — My own meanings: a Woordbord file as input
Where I lay a word on the board is its meaning (x, y); a twig is the average place of its words.
No downloaded model: what the Tree knows is exactly what I placed.

## 2026-12-06 — Twigs enter as meaning, not letters
Letters only: 3 of 10 hidden twigs right, barely above guessing — 30 twigs can't teach what words mean.
A small local meaning model (all-MiniLM-L6-v2, 88 MB) first: 6 of 10. The Tree only learns my nests.

## 2026-12-06 — Paths flow top to bottom, one pass in order 1…10
Every path goes from the lower number to the higher, so each sphere just waits for the ones above it.
Simplest form of message passing; no rounds to tune.

## 2026-12-06 — CPU PyTorch in a project venv
200 MB instead of ~3 GB for the CUDA build, and no sudo. A model this small trains in seconds on the CPU.
