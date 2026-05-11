#!/usr/bin/env python3
"""Pokemon Collection Manager — 按全国编号自动记录卡片到数据库。

用法:
  python add_pokemon.py <编号> [编号...] [--note "Page 8"]
  python add_pokemon.py 210 213 215 --note "Page 8"
  python add_pokemon.py --show          显示当前收藏统计
  python add_pokemon.py --missing       显示已录入的编号列表
"""

import json
import sys
import os
import urllib.request
import urllib.error

COLLECTION_PATH = os.path.join(os.path.dirname(__file__), "pokemon_collection.json")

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


def get_gen_info(n: int) -> dict:
    for start, end, gen_name, region in GENS:
        if start <= n <= end:
            return {"generation": gen_name, "region": region, "gen_number": n - start + 1}
    return {}


def fetch_pokemon_data(nat_dex: int):
    """从 PokeAPI 获取宝可梦数据。"""
    url = f"https://pokeapi.co/api/v2/pokemon-species/{nat_dex}/"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "PokemonCollection/1.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read())
    except (urllib.error.URLError, urllib.error.HTTPError, Exception) as e:
        print(f"⚠️  无法获取 #{nat_dex} 的数据: {e}")
        return None

    # 中文名
    name_zh = None
    for n in data.get("names", []):
        if n.get("language", {}).get("name") == "zh-hans":
            name_zh = n.get("name")
            break
    if not name_zh:
        name_zh = data.get("name", "?")

    # 英文名
    name_en = None
    for n in data.get("names", []):
        if n.get("language", {}).get("name") == "en":
            name_en = n.get("name")
            break
    if not name_en:
        name_en = data.get("name", "?")

    gen_info = get_gen_info(nat_dex)

    return {
        "nat_dex": nat_dex,
        "name_zh": name_zh,
        "name_en": name_en,
        **gen_info,
    }


def load_collection() -> dict:
    if os.path.exists(COLLECTION_PATH):
        with open(COLLECTION_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"version": 2, "last_updated": "", "cards": []}


def save_collection(data: dict):
    with open(COLLECTION_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def add_pokemon(nat_dex: int, note: str, existing: set):
    if nat_dex in existing:
        print(f"⏭️  #{nat_dex} 已存在，跳过")
        return None

    print(f"🔍 查询 #{nat_dex}...", end=" ")
    info = fetch_pokemon_data(nat_dex)
    if info is None:
        return None

    info["note"] = note
    print(f"✓ {info['name_zh']} ({info['name_en']}) [{info.get('generation', '?')} #{info.get('gen_number', '?')}]")
    return info


def show_stats(data: dict):
    cards = data["cards"]
    print(f"\n📊 收藏统计: 共 {len(cards)} 张\n")
    gen_counts = {}
    for c in cards:
        g = c.get("generation", "Unknown")
        gen_counts[g] = gen_counts.get(g, 0) + 1

    total = 1025
    pct = len(cards) / total * 100

    for g in sorted(gen_counts.keys()):
        count = gen_counts[g]
        bar = "█" * (count // 2) + "░" * (30 - count // 2)
        print(f"  {g:<10} {count:>3}张  {bar} {count/total*100:.1f}%")

    print(f"  {'':<10} {'─' * 30}")
    print(f"  {'总计':<10} {len(cards):>3}张  {'':<30} {pct:.1f}%")


if __name__ == "__main__":
    args = sys.argv[1:]

    if not args:
        print(__doc__)
        sys.exit(0)

    if "--show" in args:
        show_stats(load_collection())
        sys.exit(0)

    if "--missing" in args:
        data = load_collection()
        nums = sorted(c["nat_dex"] for c in data["cards"])
        print(f"\n已录入编号 ({len(nums)} 个):")
        print(", ".join(str(n) for n in nums))
        sys.exit(0)

    # Parse arguments
    note = "Unknown"
    if "--note" in args:
        idx = args.index("--note")
        if idx + 1 < len(args):
            note = args[idx + 1]
            args = args[:idx] + args[idx + 2:]

    data = load_collection()
    existing = {c["nat_dex"] for c in data["cards"]}
    new_cards = []

    for arg in args:
        try:
            n = int(arg)
        except ValueError:
            print(f"❌ {arg} — 不是有效编号")
            continue

        card = add_pokemon(n, note, existing)
        if card:
            new_cards.append(card)
            existing.add(n)

    if new_cards:
        data["cards"].extend(new_cards)
        data["cards"].sort(key=lambda x: x["nat_dex"])
        data["last_updated"] = "2026-05-10"
        save_collection(data)
        print(f"\n✅ 新增 {len(new_cards)} 张，当前总计 {len(data['cards'])} 张")
    else:
        print("\n⚠️ 没有新增卡片")
