#!/usr/bin/env python3
"""Pokemon Collection Web Server — Serves the lookup app and handles API requests."""

import http.server
import json
import os
import urllib.request
import urllib.error

# Configuration
COLLECTION_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "pokemon_collection.json")
PORT = 8081
HOST = "0.0.0.0"

# Generation Data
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

def get_gen_info(n):
    for start, end, name, region in GENS:
        if start <= n <= end:
            return {"generation": name, "region": region, "gen_number": n - start + 1}
    return {}

def load_collection():
    if os.path.exists(COLLECTION_PATH):
        with open(COLLECTION_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"cards": []}

def save_collection(data):
    with open(COLLECTION_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def fetch_pokemon_data(nat_dex):
    """Fetch data from PokeAPI."""
    url = f"https://pokeapi.co/api/v2/pokemon-species/{nat_dex}/"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "PokemonCollection/1.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read())
    except Exception:
        return None

    name_zh = None
    for n in data.get("names", []):
        if n.get("language", {}).get("name") == "zh-hans":
            name_zh = n.get("name")
            break
    name_en = data.get("name", "?")
    if not name_zh: name_zh = name_en

    return {
        "nat_dex": nat_dex,
        "name_zh": name_zh,
        "name_en": name_en,
        **get_gen_info(nat_dex)
    }

def handle_add(nat_dex):
    """Add Pokemon to collection."""
    data = load_collection()
    existing = {c["nat_dex"] for c in data["cards"]}
    if nat_dex in existing:
        return {"success": False, "reason": "Already exists"}
    
    info = fetch_pokemon_data(nat_dex)
    if info:
        info["note"] = "Web App"
        data["cards"].append(info)
        data["cards"].sort(key=lambda x: x["nat_dex"])
        data["last_updated"] = "Today"
        save_collection(data)
        return {"success": True, "info": info}
    return {"success": False, "reason": "Failed to fetch data"}

def handle_check(nat_dex):
    """Check if collected and return info."""
    data = load_collection()
    collected = None
    for c in data["cards"]:
        if c["nat_dex"] == nat_dex:
            collected = c
            break
    
    info = collected
    if not info:
        info = fetch_pokemon_data(nat_dex)
    
    return {"collected": bool(collected), "info": info}

class PokeHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self.path = "/poke_app.html"
        
        # API Routes
        if self.path.startswith("/api/check/"):
            try:
                dex = int(self.path.split("/")[-1])
                self.send_json(handle_check(dex))
            except:
                self.send_json({"error": "Invalid ID"})
            return

        super().do_GET()

    def do_POST(self):
        if self.path.startswith("/api/add/"):
            try:
                dex = int(self.path.split("/")[-1])
                self.send_json(handle_add(dex))
            except:
                self.send_json({"success": False, "reason": "Invalid ID"})
        else:
            self.send_json({"error": "Not found"})

    def send_json(self, data):
        self.send_response(200)
        self.send_header("Content-type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def log_message(self, format, *args):
        pass  # Silence logs

if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    server = http.server.HTTPServer((HOST, PORT), PokeHandler)
    print(f"🚀 Server running at http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
