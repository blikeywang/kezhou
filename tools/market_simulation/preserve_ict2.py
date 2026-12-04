"""Copy a previously published ICT-2 snapshot; never execute or reset its ledger."""

import argparse
import json
import math
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

URLS = (
    "https://traderhome-histroy.xyz/market-simulation/data/ict2.json",
    "https://blikeywang.github.io/kezhou/market-simulation/data/ict2.json",
)
MAX_BYTES = 20_000_000


def validated_timestamp(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError("snapshot too large")
    obj = json.loads(raw)
    if not isinstance(obj, dict) or obj.get("schema") != "traderhome-ict2-v1" or not isinstance(obj.get("trades"), list):
        raise ValueError("invalid snapshot schema")
    for key in ("cash", "updated", "started"):
        n = obj.get(key)
        if type(n) not in (int, float) or not math.isfinite(n):
            raise ValueError("invalid snapshot field: " + key)
    if not 0 < obj["started"] <= obj["updated"]:
        raise ValueError("invalid snapshot timestamps")
    return obj["updated"]


def read(url):
    request = Request(url, headers={"Accept": "application/json", "Cache-Control": "no-cache"}, method="GET")
    with urlopen(request, timeout=12) as response:
        return response.read(MAX_BYTES + 1)


def preserve(output, fetch=read):
    candidates = []
    for url in URLS:
        try:
            raw = fetch(url)
            candidates.append((validated_timestamp(raw), raw))
        except (URLError, TimeoutError, OSError, ValueError, RecursionError, OverflowError):
            continue
    if not candidates:
        raise RuntimeError("No validated published ICT-2 snapshot; existing deployment retained")
    updated, raw = max(candidates, key=lambda row: row[0])
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_suffix(".tmp")
    temp.write_bytes(raw)
    temp.replace(output)
    return updated


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print("Preserved read-only ICT-2 snapshot timestamp:", preserve(args.output))
