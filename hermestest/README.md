# hermestest — Hermes Agent around the same local model, on the codetest tasks

Does an agent (it reads, writes files itself) make qwen2.5-coder:7b better at fcad work? codetest gave the model alone 2/6.

1. Install Hermes (you run this yourself; the installer was read first: no sudo here, it sends nothing itself):

       bash /tmp/claude-1000/s/454843367621/scratchpad/hermes-dl/install.sh --non-interactive --skip-browser --skip-computer-use

   or the official way: `curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash -s -- --non-interactive --skip-browser --skip-computer-use`
2. `ollama create qwen-hermes -f Modelfile`  (done once: 64k context, Hermes requires it)
3. `./configure.sh`  (local Ollama only, ask before commands)
4. `../.venv/bin/python run.py`  (results in results/)
