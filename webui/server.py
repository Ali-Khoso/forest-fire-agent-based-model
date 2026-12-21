"""Web interface for the forest fire model.  Usage: python webui/server.py"""
import json
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from forestfire.model import ForestFireModel  # noqa: E402

LIMITS = {"density": (0.1, 0.95), "wind_speed": (0, 10), "wind_dir": (0, 359),
          "humidity": (0, 0.8), "firefighters": (0, 40), "delay": (0, 40), "embers": (0, 0.2)}
lock = threading.Lock()
model = None


def new_model(data):
    clean = {k: min(hi, max(lo, float(data[k]))) for k, (lo, hi) in LIMITS.items() if k in data}
    for k in ("firefighters", "delay"):
        if k in clean:
            clean[k] = int(clean[k])
    if "seed" in data:
        clean["seed"] = int(data["seed"])
    clean["mixed_species"] = bool(data.get("mixed_species"))
    clean["strategy"] = "head" if data.get("strategy") == "head" else "nearest"
    if data.get("ignition") in ("center", "left", "random"):
        clean["ignition"] = data["ignition"]
    return ForestFireModel(**clean)


def snapshot():
    total = max(1, len(model.trees))
    species = ["0"] * (model.width * model.height)
    for t in model.trees:
        species[t.pos[1] * model.width + t.pos[0]] = {"standard": "0", "pine": "1", "oak": "2"}[t.species]
    return {"width": model.width, "height": model.height, "step": model.steps,
            "running": model.running, "trees": len(model.trees),
            "cells": "".join(map(str, model.state_grid.T.ravel().tolist())),
            "species": "".join(species),
            "firefighters": [{"id": f.unique_id, "x": f.pos[0], "y": f.pos[1], "status": f.status,
                              "extinguished": f.extinguished} for f in model.firefighters],
            "healthy": model.count("healthy"), "burning": len(model.burning),
            "burnt": model.count("burnt"), "saved": model.count("saved"),
            "burnt_pct": 100 * model.count("burnt") / total,
            "peak": model.peak_burning, "ember_fires": model.ember_fires,
            "p_down": model.spread_probability(1, 0) if model.wind[0] > 0.9 else None,
            "events": model.events[-30:]}


def inspect(x, y):
    """Attributes of the agent at a cell, for the inspector panel."""
    for f in model.firefighters:
        if f.pos == (x, y):
            return {"agent": f"Firefighter #{f.unique_id}", "position": f"({x}, {y})", "status": f.status,
                    "strategy": f.strategy, "speed": f"{f.speed} cells/step", "success chance": f.success,
                    "trees extinguished": f.extinguished, "cells travelled": f.distance_moved}
    tree = model.tree_at.get((x, y))
    if tree is None:
        return {"agent": "Empty cell", "position": f"({x}, {y})"}
    around = [model.tree_at.get((x + i, y + j)) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j]
    return {"agent": f"Tree #{tree.unique_id}", "position": f"({x}, {y})", "state": tree.state,
            "species": tree.species, "ignited at step": "-" if tree.ignited_at is None else tree.ignited_at,
            "tree neighbours": sum(t is not None for t in around),
            "burning neighbours": sum(t is not None and t.state == "burning" for t in around)}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, body, kind="application/json", code=200):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?")[0] == "/":
            self.reply((HERE / "index.html").read_bytes(), "text/html; charset=utf-8")
        else:
            self.reply(b"Not found", "text/plain", 404)

    def do_POST(self):
        global model
        # JSON only: other web pages cannot send this type here without permission
        if self.headers.get("Content-Type") != "application/json":
            return self.reply(b"Bad request", "text/plain", 400)
        try:
            data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            if self.path == "/api/run":  # one independent run for the experiment tab
                return self.reply(json.dumps(new_model(data).run()).encode())
            with lock:
                if self.path == "/api/new":
                    model = new_model(data)
                elif model is None:
                    return self.reply(b"No model", "text/plain", 409)
                elif self.path == "/api/step":
                    if model.running:
                        model.step()
                elif self.path == "/api/inspect":
                    return self.reply(json.dumps(inspect(int(data["x"]), int(data["y"]))).encode())
                elif self.path == "/api/tool":
                    x, y = int(data["x"]), int(data["y"])
                    if not (0 <= x < model.width and 0 <= y < model.height):
                        raise ValueError("outside the grid")
                    if data["tool"] == "ignite":
                        model.ignite(x, y)
                    elif data["tool"] == "firebreak":
                        for dx in (0, 1):
                            for dy in (0, 1):
                                model.add_firebreak(x + dx, y + dy)
                    elif data["tool"] == "firefighter" and len(model.firefighters) < 60:
                        model.add_firefighter(x, y)
                else:
                    return self.reply(b"Not found", "text/plain", 404)
                body = json.dumps(snapshot()).encode()
        except (ValueError, KeyError, TypeError):
            return self.reply(b"Bad request", "text/plain", 400)
        self.reply(body)


def main(port=8765, open_browser=True):
    for candidate in range(port, port + 10):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", candidate), Handler)
            break
        except OSError:
            continue
    else:
        sys.exit("No free port found")
    url = f"http://127.0.0.1:{server.server_address[1]}"
    print(f"Forest fire simulation running at {url}  (press Ctrl+C to stop)", flush=True)
    if open_browser:
        threading.Timer(0.6, webbrowser.open, [url]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main(open_browser="--no-browser" not in sys.argv)
