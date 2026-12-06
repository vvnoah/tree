"""twigs.py — the Tree learns your nests, then suggests a nest for each loose twig.

    .venv/bin/python twigs.py                    # uses example-twigs.json
    .venv/bin/python twigs.py my-twigs.json      # a real Birdhouse export, same format
    .venv/bin/python twigs.py --letters          # the first try: letters only, to compare
    .venv/bin/python twigs.py woordbord.json     # your own meanings, from the Woordbord page

How a twig becomes numbers the Tree can take in — two ways:
  meaning (default)  a small pretrained model (all-MiniLM-L6-v2, 88 MB, runs locally) turns a twig
                     into 384 numbers; twigs that mean similar things get similar numbers,
                     so "energy bill" lands near "heating" without sharing a letter
  --letters          cut the text into words and 3-letter pieces, count them in 256 drawers
                     (crc32 checksum picks the drawer). Only knows letters it has seen before:
                     with ~30 twigs that's barely better than guessing — the lesson of the first try
  woordbord          a file saved from fcad/woordbord: you placed the words yourself, and a twig's
                     fingerprint is the average place (x, y) of its words on your board
Kingdom gives one score per nest; the highest score is the suggestion.

A suggestion is only a suggestion: like Fern, it never moves a twig. You tap.
"""
import json, re, sys, zlib
import torch
import matplotlib.pyplot as plt
from tree import Tree, draw_tree, print_paths, GATE_COST

DRAWERS = 256
LETTERS = "--letters" in sys.argv
args = [a for a in sys.argv[1:] if not a.startswith("--")]
torch.manual_seed(0)
data = json.load(open(args[0] if args else "example-twigs.json"))
BOARD = data.get("places")                                 # only a Woordbord file has places

if BOARD:
    SIZE = 2
elif not LETTERS:
    from sentence_transformers import SentenceTransformer
    meaning = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")   # downloads once to ~/.cache
    SIZE = 384
else:
    SIZE = DRAWERS


def words(text):                                          # same rule as the Woordbord page
    return [w for w in re.split(r"[^\w]+", text.lower()) if w in BOARD]


def fingerprint(text):
    if BOARD:
        return torch.tensor([BOARD[w] for w in words(text)]).mean(0)
    if not LETTERS:
        return torch.tensor(meaning.encode(text, normalize_embeddings=True))
    text = text.lower()
    pieces = text.split() + [text[i:i + 3] for i in range(len(text) - 2)]
    v = torch.zeros(DRAWERS)
    for p in pieces:
        v[zlib.crc32(p.encode()) % DRAWERS] += 1
    return v / v.norm()                                   # long and short twigs weigh the same


def train(texts, labels, nests, steps=400):
    model = Tree(inputs=SIZE, outputs=len(nests))
    opt = torch.optim.Adam(model.parameters(), lr=0.01)
    x = torch.stack([fingerprint(t) for t in texts])
    for _ in range(steps):
        loss = torch.nn.functional.cross_entropy(model(x), labels) + GATE_COST * model.gates().sum()
        opt.zero_grad(); loss.backward(); opt.step()
    return model


def suggest(model, text):
    with torch.no_grad():
        chance = torch.softmax(model(fingerprint(text)[None]), -1)[0]   # scores → chances that add up to 1
    best = chance.argmax().item()
    return best, chance[best].item()


nests = data["nests"]
if BOARD:                                                  # a twig with no word on the board has no place yet
    data["twigs"] = [t for t in data["twigs"] if words(t["text"])]
index = {n["id"]: i for i, n in enumerate(nests)}
placed = [t for t in data["twigs"] if t["nest"] in index]
loose = [t for t in data["twigs"] if not t["nest"]]
print(f"{'your board' if BOARD else 'letters' if LETTERS else 'meaning'}: {len(placed)} twigs in {len(nests)} nests, {len(loose)} loose")

# Honest check first: hide every 4th placed twig, train on the rest, see if it guesses the hidden ones.
test = placed[::4]
learn = [t for t in placed if t not in test]
model = train([t["text"] for t in learn], torch.tensor([index[t["nest"]] for t in learn]), nests)
right = sum(suggest(model, t["text"])[0] == index[t["nest"]] for t in test)
print(f"check: {right} of {len(test)} hidden twigs put back in the right nest (guessing would get ~{len(test) // len(nests)})")

# Then learn from all placed twigs and suggest for the loose ones.
model = train([t["text"] for t in placed], torch.tensor([index[t["nest"]] for t in placed]), nests)
print("\nsuggestions for loose twigs (you decide):")
lines = []
for t in loose:
    best, sure = suggest(model, t["text"])
    lines.append(f"{nests[best]['name']:<13} {sure:4.0%}  {t['text']}")
    print("  " + lines[-1])
g = model.gates().detach()
print_paths(g)

fig, (ax, bx) = plt.subplots(1, 2, figsize=(11, 6), facecolor="#141a17", gridspec_kw={"width_ratios": [1, 1.4]})
draw_tree(ax, g)
bx.axis("off"); bx.set_title("suggestions for loose twigs (you decide)", color="#fff")
for i, line in enumerate(lines):
    bx.text(0, 0.9 - i * 0.12, line, color="#fff", family="monospace", fontsize=9, transform=bx.transAxes)
plt.tight_layout(); plt.savefig("twigs.png", dpi=120)
print("\nwrote twigs.png")
