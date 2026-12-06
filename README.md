# tree

A tiny neural network shaped like the Tree of Life: 10 spheres, 22 paths.
Input enters at 1 Crown, the answer leaves at 10 Kingdom; each path has a learned gate,
so the picture shows which paths the model chose to use.

    python3 -m venv --system-site-packages .venv
    .venv/bin/pip install torch --index-url https://download.pytorch.org/whl/cpu
    .venv/bin/python tree.py        # ~10 s, prints progress, writes tree.png

The names are labels on a map, not powers: the shape makes the model visible, not wiser.

## Twigs

    .venv/bin/pip install sentence-transformers --extra-index-url https://download.pytorch.org/whl/cpu
    .venv/bin/python twigs.py                 # learns the nests in example-twigs.json, suggests for loose twigs
    .venv/bin/python twigs.py --letters       # the first try, letters only, to compare
    .venv/bin/python twigs.py woordbord.json  # your own meanings, saved from the Woordbord page

`example-twigs.json` is made-up thoughts in Birdhouse's format (`twigs` + `nests`); a real export can replace it.
Suggestions never move a twig: you decide.

## Fern in the terminal

    ai fern                  # type a thought, Fern suggests a nest, you decide (enter / n / a nest name)

To let Fern talk back (offline, on this laptop):

    ./setup-talk.sh          # installs Ollama in ~/.local (no sudo), downloads gemma3:4b once

Fern on the phone (same Wi-Fi):

    .venv/bin/python fern_web.py   # prints the address to open, with its secret key

Your twigs live in `fern.json` (not in git: they're yours). The fern grows a frond for every 5 twigs.
