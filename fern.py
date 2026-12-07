"""fern.py — Fern in the terminal: type a thought, Fern suggests a nest, you decide.

    ai fern                  # ~/ai/bin/fern starts this, logged like ai claude / ai codex
    ai fern woordbord.json   # work in a file saved from Woordbord (or any Birdhouse-format file)

What happens:
  * your twigs live in fern.json next to this file (first time: empty — only your own twigs)
  * Fern learns your nests with the Tree (tree.py), using the local meaning model — nothing goes online
  * every thought you type becomes a twig; Fern suggests a nest and you answer:
        enter = yes   n = leave it loose   or type a nest name (new or existing)
  * if a local chat model runs (Ollama, see setup-talk.sh), Fern first says something back:
    another meaning or link, and one question. It offers; you decide. No model: Fern just sorts.
  * the fern grows a frond for every 5 twigs

Commands:  /nesten  your nests   /los  place loose twigs one by one   /stop  (or Ctrl-D)
"""
import os, sys, json, readline  # readline: arrow keys and history while typing
import urllib.request             # to talk to the local chat model (Ollama) on this laptop
os.environ.setdefault("HF_HUB_OFFLINE", "1")                 # use the downloaded model, never call home
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")
from datetime import datetime, timezone
import torch
from sentence_transformers import SentenceTransformer
import logging, warnings                                     # hush the "offline mode" notes at start
for name in ("sentence_transformers", "huggingface_hub", "transformers"): logging.getLogger(name).setLevel(logging.ERROR)
warnings.filterwarnings("ignore")
from tree import Tree, GATE_COST

HERE = os.path.dirname(os.path.abspath(__file__))
FILE = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "fern.json")
GREEN, DIM, END = "\033[32m", "\033[2m", "\033[0m"
TALK_URL = "http://127.0.0.1:11434/api/chat"                 # Ollama, only on this machine
TALK_MODEL = os.environ.get("FERN_MODEL", "gemma3:4b")
# How Fern talks: offers, never decides. Meaning stays yours.
TALK_RULES = (
    "Je bent Fern, een rustige helper in een notitieboek. De gebruiker schrijft een gedachte. "
    "Je legt de betekenis niet vast en oordeelt niet. Noem kort één of twee andere betekenissen "
    "of verbanden die erbij kunnen horen, en stel één open vraag. "
    "Antwoord in het Nederlands, hoogstens twee korte zinnen."
)
torch.manual_seed(0)


def plant(twigs):
    """A fern: one frond per 5 twigs (at most 8), widest at the bottom, on a little stem."""
    fronds = max(1, min(8, twigs // 5))
    lines = [" " * (8 - w) + "\\" * w + "|" + "/" * w for w in range(1, fronds + 1)]
    return GREEN + "\n".join(lines + [" " * 8 + "|"] * 2) + END


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


if not os.path.exists(FILE):
    json.dump({"twigs": [], "nests": []}, open(FILE, "w"))
data = json.load(open(FILE))
meaning = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")


def save():
    json.dump(data, open(FILE, "w"), indent=1, ensure_ascii=False)


def fingerprint(text):
    return torch.tensor(meaning.encode(text, normalize_embeddings=True))


def reply(text):
    """Ask the local chat model to say something back; yields the answer piece by piece.
    Yields nothing if Ollama isn't running."""
    nests = ", ".join(n["name"] for n in data["nests"]) or "nog geen"
    body = json.dumps({
        "model": TALK_MODEL, "stream": True, "keep_alive": "30m",   # stay loaded between thoughts
        "messages": [{"role": "system", "content": TALK_RULES + f" Bestaande nesten: {nests}."},
                     {"role": "user", "content": text}],
    }).encode()
    req = urllib.request.Request(TALK_URL, body, {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as answer:   # first load can take a minute
            for line in answer:                                     # one JSON line per piece of text
                yield json.loads(line).get("message", {}).get("content", "").replace("\n", " ")
    except OSError:
        return                                               # no Ollama: Fern only sorts, like before


HANDOVER_RULES = (
    "You help someone pick up their own note later. "
    "Give JSON with three keys, in this order: \"language\" (the language the note is written in, "
    "e.g. Dutch; English loanwords inside it don't count), \"title\" (at most 6 words) and \"handover\" "
    "(2 to 4 short sentences: what the note is about and a possible next step). Write title and handover "
    "in that language. Only use what the note says: add no facts, "
    "no judgement. The meaning stays the writer's; you only offer a draft they will edit."
)


def handover(text):
    """A suggested title + short handover for one note, in the note's language.
    Returns {"title", "handover"}, or None if Ollama isn't running. Nothing is stored."""
    body = json.dumps({
        "model": TALK_MODEL, "stream": False, "keep_alive": "30m", "format": "json",
        "messages": [{"role": "system", "content": HANDOVER_RULES},
                     {"role": "user", "content": text}],
    }).encode()
    req = urllib.request.Request(TALK_URL, body, {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as answer:
            out = json.loads(json.loads(answer.read())["message"]["content"])
        return {"title": str(out.get("title", "")).strip(), "handover": str(out.get("handover", "")).strip()}
    except (OSError, ValueError, KeyError):
        return None


def talk(text):
    """Print Fern's answer as it comes in (terminal)."""
    first = True
    for piece in reply(text):
        if first:
            print(GREEN + "  Fern: " + END, end="", flush=True); first = False
        print(piece, end="", flush=True)
    if not first:
        print()


def learn():
    """Train a fresh Tree on every placed twig. Small data: a second or two."""
    nests = data["nests"]
    index = {n["id"]: i for i, n in enumerate(nests)}
    placed = [t for t in data["twigs"] if t["nest"] in index]
    if len(nests) < 2 or not placed:
        return None                                          # nothing to choose between yet
    model = Tree(inputs=384, outputs=len(nests))
    opt = torch.optim.Adam(model.parameters(), lr=0.01)
    x = torch.stack([fingerprint(t["text"]) for t in placed])
    y = torch.tensor([index[t["nest"]] for t in placed])
    for _ in range(400):
        loss = torch.nn.functional.cross_entropy(model(x), y) + GATE_COST * model.gates().sum()
        opt.zero_grad(); loss.backward(); opt.step()
    return model


def suggest(model, text):
    if model is None:
        return None
    with torch.no_grad():
        return data["nests"][model(fingerprint(text)[None]).argmax().item()]


def nest_named(name):
    """An existing nest with this name (any capitals), or a new one."""
    for n in data["nests"]:
        if n["name"].lower() == name.lower():
            return n
    n = {"id": os.urandom(4).hex(), "name": name, "when": now()}
    data["nests"].append(n)
    return n


class Stop(Exception):
    """Typed a /command while Fern was asking: stop placing."""


def place(twig, model):
    """Ask where a twig goes. Returns True if a nest changed (so Fern learns again)."""
    tip = suggest(model, twig["text"])
    ask = f"  Fern: {tip['name']}? [enter = ja, n = los, of een nestnaam] " if tip else "  Welk nest? [typ een naam, nieuw mag; enter of n = los] "
    answer = input(ask).strip()
    if answer.startswith("/"):                               # a command, not a nest name: stop asking
        raise Stop
    if answer.lower() == "n" or (not answer and not tip):
        twig["nest"] = None
        print(DIM + "  los gelaten" + END)
        return False
    chosen = tip if not answer else nest_named(answer)
    twig["nest"] = chosen["id"]
    print(DIM + f"  → {chosen['name']}" + END)
    return True


def main():
    print(plant(len(data["twigs"])))
    print(f"Fern — {len(data['twigs'])} twigs, {len(data['nests'])} nesten  {DIM}({FILE}){END}")
    print(DIM + "Typ een gedachte. /nesten  /los  /stop" + END)
    model = learn()
    while True:
        try:
            text = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print(); break
        if not text:
            continue
        if text == "/stop":
            break
        if text == "/nesten":
            for n in data["nests"]:
                print(f"  {n['name']:<15} {sum(t['nest'] == n['id'] for t in data['twigs'])}")
            continue
        if text == "/los":
            loose = [t for t in data["twigs"] if not t["nest"]]
            print(DIM + f"  {len(loose)} los" + END)
            try:
                for t in loose:
                    print("  " + t["text"])
                    if place(t, model):
                        save(); model = learn()
            except Stop:
                print(DIM + "  gestopt met plaatsen" + END)
            except EOFError:
                break
            continue
        twig = {"id": os.urandom(4).hex(), "text": text, "when": now(), "nest": None}
        data["twigs"].append(twig)
        talk(text)
        try:
            changed = place(twig, model)
        except (Stop, EOFError):                                 # stays a loose twig
            changed = False
        save()
        if changed:
            model = learn()
        if len(data["twigs"]) % 5 == 0:
            print(plant(len(data["twigs"])) + "\n" + DIM + "  er groeit een blad bij" + END)
    print(DIM + f"bewaard in {FILE}" + END)


if __name__ == "__main__":
    main()
