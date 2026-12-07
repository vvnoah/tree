"""fern_web.py — Fern in the phone's browser, served from this laptop.

    .venv/bin/python fern_web.py        # prints the address to open on the phone (same Wi-Fi)

Same twigs (fern.json), same Tree, same local chat model as `ai fern`: only the screen differs.
The address carries a secret key, kept in .web-key, so others on the same network can't read or write
your twigs. Nothing leaves the laptop: the phone talks to it directly over the Wi-Fi.
"""
import json, os, secrets, socket
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import fern                                    # loads fern.json and the meaning model, trains nothing yet

PORT = 8765
HERE = os.path.dirname(os.path.abspath(__file__))
KEY_FILE = os.path.join(HERE, ".web-key")      # same key every start, so a bookmark keeps working
if not os.path.exists(KEY_FILE):
    open(KEY_FILE, "w").write(secrets.token_urlsafe(12))
KEY = open(KEY_FILE).read().strip()
PAGE = open(os.path.join(HERE, "fern_web.html"), encoding="utf-8").read()
model = fern.learn()                           # the Tree, trained on the twigs placed so far


def state():
    """What the page shows: the nests (with counts) and the last 20 twigs, newest first."""
    d = fern.data
    names = {n["id"]: n["name"] for n in d["nests"]}
    return {
        "nests": [{"name": n["name"], "count": sum(t["nest"] == n["id"] for t in d["twigs"])} for n in d["nests"]],
        "twigs": [{"id": t["id"], "text": t["text"], "nest": names.get(t["nest"])} for t in d["twigs"][-20:]][::-1],
    }


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, kind="application/json"):
        data = body.encode() if isinstance(body, str) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")   # the fcad page may ask; the key still guards it
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        return parse_qs(urlparse(self.path).query).get("k", [""])[0] == KEY

    def do_OPTIONS(self):                              # the browser asks first before a cross-site POST
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Private-Network", "true")   # Chrome: public page → laptop on Wi-Fi
        self.end_headers()

    def do_GET(self):
        if not self.allowed():
            return self.send(403, "Geen toegang: open het adres dat fern_web.py liet zien.", "text/plain")
        path = urlparse(self.path).path
        if path == "/":
            return self.send(200, PAGE, "text/html")
        if path == "/api/state":
            return self.send(200, state())
        self.send(404, {"error": "niet gevonden"})

    def do_POST(self):
        global model
        if not self.allowed():
            return self.send(403, {"error": "geen toegang"})
        path = urlparse(self.path).path
        ask = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or "{}")

        if path == "/api/think":                       # a new thought: keep it, let Fern answer and suggest
            text = str(ask.get("text", "")).strip()[:1000]
            if not text:
                return self.send(400, {"error": "lege gedachte"})
            twig = {"id": os.urandom(4).hex(), "text": text, "when": fern.now(), "nest": None}
            fern.data["twigs"].append(twig); fern.save()
            tip = fern.suggest(model, text)
            return self.send(200, {"id": twig["id"], "fern": "".join(fern.reply(text)).strip(),
                                   "tip": tip["name"] if tip else None, **state()})

        if path == "/api/handover":                    # fcad's Ask Fern: a draft title + handover, nothing stored
            text = str(ask.get("text", "")).strip()[:4000]
            if not text:
                return self.send(400, {"error": "empty note"})
            out = fern.handover(text)
            return self.send(200, {**out, "model": fern.TALK_MODEL}) if out else self.send(503, {"error": "no local model (is Ollama running?)"})

        if path == "/api/place":                       # you decide: a nest name, or empty = loose
            twig = next((t for t in fern.data["twigs"] if t["id"] == ask.get("id")), None)
            if not twig:
                return self.send(404, {"error": "twig niet gevonden"})
            name = str(ask.get("nest") or "").strip()[:60]
            twig["nest"] = fern.nest_named(name)["id"] if name else None
            fern.save()
            if name:
                model = fern.learn()                   # learn again with this choice (a second or two)
            return self.send(200, state())
        self.send(404, {"error": "niet gevonden"})

    def log_message(self, *args):                      # keep the terminal quiet
        pass


def lan_address():
    """This laptop's address on the Wi-Fi (no data is sent: connecting a UDP socket only picks a route)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1)); return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


if __name__ == "__main__":
    print(f"Fern op je gsm (zelfde wifi):  http://{lan_address()}:{PORT}/?k={KEY}", flush=True)
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
