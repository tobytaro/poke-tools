#!/usr/bin/env python3
"""Pokemon National Dex Number → Generation + In-Generation Number Lookup Tool."""

import sys

# Generation ranges: (start, end, gen_name, region)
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


def lookup(nat_dex: int) -> dict:
    for start, end, gen, region in GENS:
        if start <= nat_dex <= end:
            return {
                "nat_dex": nat_dex,
                "generation": gen,
                "region": region,
                "gen_number": nat_dex - start + 1,
                "gen_range": f"#{start}-#{end}",
            }
    return None


def print_result(info: dict):
    pad = 5
    print(f"  全国编号: #{info['nat_dex']:0>4}")
    print(f"  世代    : {info['generation']} ({info['region']})")
    print(f"  世代编号: #{info['gen_number']:0>3}")
    print(f"  世代范围: {info['gen_range']}")


def print_table():
    """Print full generation overview table."""
    print(f"{'世代':<10} {'地区':<10} {'编号范围':<16} {'数量'}")
    print("-" * 42)
    for start, end, gen, region in GENS:
        count = end - start + 1
        print(f"{gen:<10} {region:<10} #{start:0>3}-#{end:0>4}    {count}")
    print(f"{'':22} {'合计':<10} {'':<16} {1025}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python poke_gen_lookup.py <编号> [编号...]")
        print("      python poke_gen_lookup.py --table    显示全世代总览")
        print()
        print_table()
        sys.exit(0)

    if sys.argv[1] == "--table":
        print_table()
        sys.exit(0)

    for arg in sys.argv[1:]:
        try:
            n = int(arg)
        except ValueError:
            print(f"❌ {arg} — 不是有效数字")
            continue

        info = lookup(n)
        if info:
            print_result(info)
        else:
            if n < 1:
                print(f"❌ #{n} — 编号无效（最小为 #1）")
            else:
                print(f"⚠️  #{n} — 超出当前已知范围（最大 #1025，Gen 9）")
        print()
