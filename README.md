# tree

A tiny neural network shaped like the Tree of Life: 10 spheres, 22 paths.
Input enters at 1 Crown, the answer leaves at 10 Kingdom; each path has a learned gate,
so the picture shows which paths the model chose to use.

    python3 -m venv --system-site-packages .venv
    .venv/bin/pip install torch --index-url https://download.pytorch.org/whl/cpu
    .venv/bin/python tree.py        # ~10 s, prints progress, writes tree.png

The names are labels on a map, not powers: the shape makes the model visible, not wiser.
