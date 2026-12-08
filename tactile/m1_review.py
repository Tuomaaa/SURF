"""Open the local M1 front-camera label reviewer in a browser."""

import argparse
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Lock, Timer
from urllib.parse import parse_qs, urlsplit
import webbrowser

from label_m1 import decode_episode, load_episodes, load_labels


ROOT = Path(__file__).resolve().parents[1]
ASSETS = Path(__file__).with_name("m1_review")
LABELS = ROOT / "experiments" / "m1" / "labels"
DATA = ROOT / "data" / "m1"
JAWBLOCK = "jawblock_none_1206_2202"
STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/review.css": ("review.css", "text/css; charset=utf-8"),
    "/review.js": ("review.js", "text/javascript; charset=utf-8"),
}


class ReviewData:
    def __init__(self):
        self.names = sorted(path.stem for path in LABELS.glob("*.csv")
                            if (DATA / path.stem / "meta" / "episodes").is_dir())
        self.decode_lock = Lock()

    @lru_cache(maxsize=32)
    def episodes(self, name):
        if name not in self.names:
            raise KeyError(name)
        return {episode["ep"]: episode for episode in load_episodes(DATA / name)}

    def dataset(self, name):
        episodes = self.episodes(name)
        labels = load_labels(LABELS / f"{name}.csv")
        return [{"ep": index, "length": entry["length"],
                 "source": labels.get(index, [])} for index, entry in episodes.items()]

    @lru_cache(maxsize=2)
    def _decode(self, name, index):
        return decode_episode(self.episodes(name)[index])

    def frames(self, name, index):
        with self.decode_lock:
            return self._decode(name, index)


class Handler(BaseHTTPRequestHandler):
    def reply(self, status, data, content_type, cache="no-store"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", cache)
        self.end_headers()
        self.wfile.write(data)

    def reply_json(self, data, status=200):
        self.reply(status, json.dumps(data).encode("utf-8"), "application/json")

    def log_request(self, code="-", size="-"):
        if str(code).startswith(("4", "5")):
            super().log_request(code, size)

    def do_GET(self):
        target = urlsplit(self.path)
        route = target.path
        query = {key: values[0] for key, values in parse_qs(target.query).items()}
        data = self.server.review_data
        try:
            if route in STATIC:
                filename, content_type = STATIC[route]
                self.reply(200, (ASSETS / filename).read_bytes(), content_type)
            elif route == "/api/datasets":
                self.reply_json({"datasets": data.names, "jawblock": JAWBLOCK})
            elif route == "/api/dataset":
                self.reply_json(data.dataset(query["name"]))
            elif route in {"/api/episode", "/api/frame"}:
                frames = data.frames(query["name"], int(query["ep"]))
                if route == "/api/episode":
                    self.reply_json({"frames": len(frames)})
                else:
                    index = int(query["frame"])
                    if not 0 <= index < len(frames):
                        raise IndexError(index)
                    self.reply(200, frames[index], "image/jpeg", "private, max-age=3600")
            else:
                self.reply_json({"error": "Unknown route"}, 404)
        except (KeyError, IndexError, ValueError):
            self.reply_json({"error": "Invalid dataset, episode, or frame"}, 404)
        except (BrokenPipeError, ConnectionResetError):
            return
        except Exception as error:
            self.reply_json({"error": str(error)}, 500)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        server.review_data = ReviewData()
        url = f"http://127.0.0.1:{server.server_port}/"
        print(f"M1 review: {url}", flush=True)
        if not args.no_browser:
            Timer(0.3, webbrowser.open, args=(url,)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
