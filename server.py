#!/usr/bin/env python3
"""Simple server for PokéGen Lookup with collection API."""
import json
import os
import sys
import requests
from http.server import HTTPServer, SimpleHTTPRequestHandler

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
COLLECTION_PATH = os.path.join(BASE_DIR, "pokemon_collection.json")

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
        # Support both old (list) and new (dict with "cards" key) formats
        if isinstance(data, dict):
            return data.get("cards", [])
        return data
    return []

def save_collection(data):
    with open(COLLECTION_PATH, "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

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
        elif self.path.startswith("/api/batch-names"):
            from urllib.parse import urlparse, parse_qs
            qs = parse_qs(urlparse(self.path).query)
            ids = [int(x) for x in qs.get("ids", [])[0].split(",")]
            results = []
            for nat_dex in ids:
                try:
                    resp = requests.get(
                        f"https://pokeapi.co/api/v2/pokemon-species/{nat_dex}/",
                        headers={"Accept-Language": "zh-CN"},
                        timeout=10
                    )
                    species = resp.json()
                    name_zh = name_en = species["name"]
                    for n in species.get("names", []):
                        lang = n["language"]["name"]
                        if lang == "zh-hans":
                            name_zh = n["name"]
                        if lang == "en":
                            name_en = n["name"]
                    results.append({"nat_dex": nat_dex, "name_zh": name_zh, "name_en": name_en})
                    import time; time.sleep(0.15)
                except:
                    results.append({"nat_dex": nat_dex, "name_zh": f"宝可梦#{nat_dex}", "name_en": f"Pokemon#{nat_dex}"})
            self.send_json(results)
        elif self.path.startswith("/api/name/"):
            nat_dex = int(self.path.split("/")[3])
            try:
                resp = requests.get(
                    f"https://pokeapi.co/api/v2/pokemon-species/{nat_dex}/",
                    headers={"Accept-Language": "zh-CN"},
                    timeout=10
                )
                species = resp.json()
                name_zh = species["name"]
                name_en = species["name"]
                for n in species.get("names", []):
                    lang = n["language"]["name"]
                    if lang == "zh-hans":
                        name_zh = n["name"]
                    if lang == "en":
                        name_en = n["name"]
                self.send_json({"name_zh": name_zh, "name_en": name_en})
            except Exception as e:
                self.send_json({"error": str(e)}, 500)
        else:
            super().do_GET()

    def do_POST(self):
        if self.path == "/api/add":
            length = int(self.headers.get("Content-Length", 0))
            body = json.loads(self.rfile.read(length))
            nat_dex = body["nat_dex"]

            collection = load_collection()
            existing = {c["nat_dex"] for c in collection}
            if nat_dex in existing:
                self.send_json({"status": "duplicate"}, 409)
                return

            info = get_gen_info(nat_dex)
            if not info:
                self.send_json({"error": "Invalid dex number"}, 400)
                return

            try:
                resp = requests.get(
                    f"https://pokeapi.co/api/v2/pokemon-species/{nat_dex}/",
                    headers={"Accept-Language": "zh-CN"},
                    timeout=10
                )
                species = resp.json()
                name_zh = species["name"]
                name_en = species["name"]
                for n in species.get("names", []):
                    lang = n["language"]["name"]
                    if lang == "zh-hans":
                        name_zh = n["name"]
                    if lang == "en":
                        name_en = n["name"]
            except:
                name_zh = f"宝可梦#{nat_dex}"
                name_en = f"Pokemon#{nat_dex}"

            entry = {
                "nat_dex": nat_dex,
                "name_zh": name_zh,
                "name_en": name_en,
                "generation": info["name"],
                "region": info["region"],
                "gen_number": info["gen_number"],
                "note": body.get("note", "Web添加"),
            }
            collection.append(entry)
            collection.sort(key=lambda x: x["nat_dex"])
            save_collection(collection)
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
        pass  # Suppress logs

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8081
    server = HTTPServer(("0.0.0.0", port), Handler)
    print(f"Server running on port {port}")
    server.serve_forever()
