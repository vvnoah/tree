"""tree.py — a tiny neural network shaped like the Tree of Life: 10 spheres, 22 paths.

    .venv/bin/python tree.py        # trains in seconds, writes tree.png
    (twigs.py reuses the Tree from here for Birdhouse twigs)

The idea in four lines:
  * every sphere is a small neural layer of its own (16 numbers wide)
  * a sphere may only listen to spheres joined to it by a path, coming from above
  * the input enters at 1 Crown, the answer leaves at 10 Kingdom
  * every path has a "gate" (0 = closed, 1 = open) that is learned too; a small cost on
    open gates makes the model close paths it doesn't need — so the picture shows its choice

Toy task: two spirals wound into each other. Tell which spiral a point belongs to.
A straight line can't do it, so the spheres really have to work together.
"""
import torch, math
import matplotlib.pyplot as plt

NAMES = ["", "Crown", "Wisdom", "Understanding", "Mercy", "Strength",
         "Beauty", "Victory", "Splendor", "Foundation", "Kingdom"]
PATHS = [(1, 2), (1, 3), (1, 6), (2, 3), (2, 4), (2, 6), (3, 5), (3, 6), (4, 5), (4, 6), (4, 7),
         (5, 6), (5, 8), (6, 7), (6, 8), (6, 9), (7, 8), (7, 9), (7, 10), (8, 9), (8, 10), (9, 10)]
# where each sphere sits in the picture (x, y), copied from the diagram
POS = {1: (0, 10), 2: (1, 9), 3: (-1, 9), 4: (1, 7), 5: (-1, 7), 6: (0, 6),
       7: (1, 5), 8: (-1, 5), 9: (0, 4), 10: (0, 2)}
WIDTH = 16          # numbers per sphere
GATE_COST = 0.002   # how much an open gate "costs": higher = the model closes more paths
torch.manual_seed(0)


class Tree(torch.nn.Module):
    def __init__(self, inputs=2, outputs=1):
        super().__init__()
        self.enter = torch.nn.Linear(inputs, WIDTH)               # what goes in enters at Crown
        self.sphere = torch.nn.ModuleList(torch.nn.Linear(WIDTH, WIDTH) for _ in range(11))
        self.gate = torch.nn.Parameter(torch.full((len(PATHS),), 2.0))  # sigmoid(2) ≈ 0.88: start open
        self.leave = torch.nn.Linear(WIDTH, outputs)              # Kingdom gives one score per answer

    def gates(self):
        return torch.sigmoid(self.gate)                           # squeeze to between 0 and 1

    def forward(self, x):
        h = {1: torch.tanh(self.enter(x))}
        g = self.gates()
        for j in range(2, 11):                                    # top to bottom: 2, 3, … 10
            incoming = sum(g[k] * h[a] for k, (a, b) in enumerate(PATHS) if b == j)
            h[j] = torch.tanh(self.sphere[j](incoming))
        return self.leave(h[10])


def print_paths(g):
    print("\npaths, most open first:")
    for k in g.argsort(descending=True):
        a, b = PATHS[k]
        print(f"  {g[k]:.2f}  {a:>2} {NAMES[a]:<13} → {b:>2} {NAMES[b]}")


def draw_tree(ax, g):
    """The diagram, with each path as bright and thick as its gate is open."""
    for k, (a, b) in enumerate(PATHS):
        (x0, y0), (x1, y1) = POS[a], POS[b]
        ax.plot([x0, x1], [y0, y1], color="#FDDA24", lw=1 + 6 * g[k].item(), alpha=0.15 + 0.85 * g[k].item())
    for n, (px, py) in POS.items():
        ax.scatter(px, py, s=900, color="#000", edgecolor="#fff", zorder=3)
        ax.text(px, py, f"{n}\n{NAMES[n]}", color="#fff", ha="center", va="center", fontsize=6, zorder=4)
    ax.set_xlim(-1.8, 1.8); ax.set_ylim(1.2, 10.8); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("paths the model kept open", color="#fff")


def spirals(n=400):
    t = torch.rand(n) * 3 * math.pi + 0.5                         # how far along the spiral
    label = torch.randint(0, 2, (n,)).float()                     # which spiral: 0 or 1
    angle = t + label * math.pi                                   # spiral 1 is spiral 0 turned half round
    x = torch.stack([t * torch.cos(angle), t * torch.sin(angle)], 1) / 10
    return x + 0.02 * torch.randn_like(x), label


if __name__ == "__main__":                                        # only when run, not when imported
    x, y = spirals()
    model = Tree()
    opt = torch.optim.Adam(model.parameters(), lr=0.01)
    for step in range(3001):
        guess = model(x)[:, 0]
        loss = torch.nn.functional.binary_cross_entropy_with_logits(guess, y) + GATE_COST * model.gates().sum()
        opt.zero_grad(); loss.backward(); opt.step()                  # the three lines that are "learning"
        if step % 500 == 0:
            right = ((guess > 0).float() == y).float().mean()
            print(f"step {step:4}  loss {loss.item():.3f}  right {right:.0%}")

    xt, yt = spirals()                                                # fresh points it never saw
    print(f"on new points: {((model(xt)[:, 0] > 0).float() == yt).float().mean():.0%} right")
    g = model.gates().detach()
    print_paths(g)

    # picture: left the tree (path brightness = gate), right what the Kingdom answers per spot
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(10, 6), facecolor="#141a17")
    draw_tree(ax, g)

    grid = torch.stack(torch.meshgrid(torch.linspace(-1.1, 1.1, 200), torch.linspace(-1.1, 1.1, 200), indexing="xy"), -1)
    with torch.no_grad():
        answer = torch.sigmoid(model(grid.reshape(-1, 2))[:, 0]).reshape(200, 200)
    bx.imshow(answer, extent=(-1.1, 1.1, -1.1, 1.1), origin="lower", cmap="gray", alpha=0.6)
    bx.scatter(x[:, 0], x[:, 1], c=y, cmap="autumn", s=6)
    bx.set_title("what Kingdom answers (light = yellow spiral)", color="#fff"); bx.axis("off")
    plt.tight_layout(); plt.savefig("tree.png", dpi=120)
    print("\nwrote tree.png")
