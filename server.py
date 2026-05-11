#!/usr/bin/env python3
"""Simple server for PokéGen Lookup with collection API."""
import json
import os
import sys
from http.server import HTTPServer, SimpleHTTPRequestHandler

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
COLLECTION_PATH = os.path.join(BASE_DIR, "pokemon_collection.json")
POKEMON_DB_PATH = os.path.join(BASE_DIR, "pokemon_all.json")
RECENT_PATH = os.path.join(BASE_DIR, "recent_additions.json")
MAX_RECENT = 50

# Load full Pokemon database (all 1025)
_pokemon_db = None

# Recent additions list (in-memory, persisted to file)
_recent_additions = []

def load_pokemon_db():
    global _pokemon_db
    if _pokemon_db is None:
        if os.path.exists(POKEMON_DB_PATH):
            with open(POKEMON_DB_PATH, "r") as f:
                _pokemon_db = json.load(f)
        else:
            _pokemon_db = {}
    return _pokemon_db

def get_pokemon_info(nat_dex):
    """Get pokemon info from local DB."""
    db = load_pokemon_db()
    entry = db.get(str(nat_dex))
    if entry:
        return {
            "name_zh": entry.get("name_zh", ""),
            "name_en": entry.get("name_en", ""),
            "image": entry.get("image", ""),
        }
    return {"name_zh": f"宝可梦#{nat_dex}", "name_en": f"Pokemon#{nat_dex}", "image": ""}

GENS = [
    (1, 151, "Gen 1", "Kanto"),
    (152, 251, "Gen 2", "Johto"),
    (252, 386, "Gen 3", "Hoenn"),
    (387, 493, "Gen 4", "Sinnoh"),
    (494, 649, "Gen 5", "Unova"),
    (650, 721, "Gen 6", "Kalos"),
    (722, 809, "Gen 7", "Alola"),
    (810, 905, "Gen 8", "Galar"),
    (906, 1025, "Gen 9", "Paldea"),
]

def load_collection():
    if os.path.exists(COLLECTION_PATH):
        with open(COLLECTION_PATH, "r") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data.get("cards", [])
        return data
    return []

def save_collection(data):
    with open(COLLECTION_PATH, "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def load_recent():
    global _recent_additions
    if os.path.exists(RECENT_PATH):
        with open(RECENT_PATH, "r") as f:
            _recent_additions = json.load(f)
    return _recent_additions

def save_recent():
    with open(RECENT_PATH, "w") as f:
        json.dump(_recent_additions, f, indent=2, ensure_ascii=False)

def get_gen_info(n):
    for start, end, name, region in GENS:
        if start <= n <= end:
            return {"name": name, "region": region, "gen_number": n - start + 1}
    return None

class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self.path = "/poke_gen_lookup.html"

        if self.path == "/api/collection":
            data = load_collection()
            self.send_json(data)
        elif self.path == "/api/recent":
            self.send_json(load_recent())
        elif self.path == "/api/pokedex":
            db = load_pokemon_db()
            results = []
            for k, v in db.items():
                results.append({"nat_dex": int(k), "name_zh": v["name_zh"], "name_en": v["name_en"], "image": v.get("image", "")})
            self.send_json(results)
        elif self.path.startswith("/api/batch-names"):
            from urllib.parse import urlparse, parse_qs
            qs = parse_qs(urlparse(self.path).query)
            ids_str = qs.get("ids", [""])[0]
            ids = [int(x) for x in ids_str.split(",") if x.strip().isdigit()]
            results = []
            for nat_dex in ids:
                info = get_pokemon_info(nat_dex)
                results.append({"nat_dex": nat_dex, **info})
            self.send_json(results)
        elif self.path.startswith("/api/name/"):
            nat_dex = int(self.path.split("/")[3])
            info = get_pokemon_info(nat_dex)
            self.send_json(info)
        else:
            super().do_GET()

    def do_POST(self):
        global _recent_additions
        if self.path == "/api/add":
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length))
            nat_dex = body["nat_dex"]

            collection = load_collection()
            existing = {c["nat_dex"] for c in collection}
            if nat_dex in existing:
                self.send_json({"status": "duplicate"}, 409)
                return

            gen_info = get_gen_info(nat_dex)
            if not gen_info:
                self.send_json({"error": "Invalid dex number"}, 400)
                return

            poke_info = get_pokemon_info(nat_dex)

            entry = {
                "nat_dex": nat_dex,
                "name_zh": poke_info["name_zh"],
                "name_en": poke_info["name_en"],
                "generation": gen_info["name"],
                "region": gen_info["region"],
                "gen_number": gen_info["gen_number"],
                "note": body.get("note", "Web添加"),
            }
            collection.append(entry)
            collection.sort(key=lambda x: x["nat_dex"])
            save_collection(collection)

            # Track recent additions
            import time
            _recent_additions.insert(0, {
                "nat_dex": nat_dex,
                "name_zh": poke_info["name_zh"],
                "name_en": poke_info["name_en"],
                "generation": gen_info["name"],
                "region": gen_info["region"],
                "gen_number": gen_info["gen_number"],
                "note": body.get("note", "Web添加"),
                "timestamp": time.time(),
            })
            _recent_additions = _recent_additions[:MAX_RECENT]
            save_recent()

            self.send_json({"status": "ok", "entry": entry})
        else:
            self.send_json({"error": "Not found"}, 404)

    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def log_message(self, format, *args):
        pass

if __name__ == "__main__":
    load_pokemon_db()
    load_recent()
    print(f"Pokemon DB loaded: {len(_pokemon_db)} entries, recent: {len(_recent_additions)}")
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8081
    server = HTTPServer(("0.0.0.0", port), Handler)
    print(f"Server running on port {port}")
    server.serve_forever()
