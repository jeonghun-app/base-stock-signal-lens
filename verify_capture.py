"""Replay the Chainlink side of a saved NVDAc observation on Base mainnet."""
import argparse
import datetime as dt
import json
import re
import sys
from decimal import Decimal, InvalidOperation

import lens


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(capture):
    row = capture["onchain"]
    token = capture["token"]
    feed = capture["feed_address"]
    require(capture["asset"] == "NVDAc" and token["contract_address"].lower() == lens.TOKEN,
            "Observation does not identify the expected NVDAc instrument")
    require(isinstance(feed, str) and re.fullmatch(r"0x[0-9a-fA-F]{40}", feed),
            "Invalid feed address")
    require(lens.rpc("eth_chainId", []) == row["chain_id"] == "0x2105", "Unexpected chain ID")
    block = lens.rpc("eth_getBlockByNumber", [hex(row["block_number"]), False])
    require(block and block["hash"] == row["block_hash"], "Saved block hash does not match Base")
    selector = {"blockHash": block["hash"], "requireCanonical": True}
    decimals = int(lens.rpc("eth_call", [{"to": feed, "data": "0x313ce567"}, selector]), 16)
    require(decimals == row["feed_decimals"] and 0 <= decimals <= 36, "Feed decimals differ")
    raw = lens.rpc("eth_call", [{"to": feed, "data": "0xfeaf968c"}, selector])
    require(isinstance(raw, str) and re.fullmatch(r"0x[0-9a-fA-F]{320}", raw),
            "Invalid latestRoundData response")
    words = bytes.fromhex(raw[2:])
    round_id = int.from_bytes(words[:32], "big")
    answer = int.from_bytes(words[32:64], "big", signed=True)
    updated = dt.datetime.fromtimestamp(int.from_bytes(words[96:128], "big"), lens.UTC)
    require(answer > 0, "Feed answer is not positive")
    require(str(round_id) == row["round_id"], "Feed round differs")
    value = Decimal(answer).scaleb(-decimals)
    require(value == Decimal(row["nav_reference"]), "Feed value differs")
    require(updated == lens.timestamp(row["updated_at_utc"]), "Feed timestamp differs")
    observed = lens.timestamp(capture["observed_at_utc"])
    require(observed >= updated and int((observed - updated).total_seconds()) == row["age_seconds"],
            "Saved observation age is inconsistent")
    expected = lens.classify(token.get("nav_price"), token.get("nav_price_updated_at"),
                             value, updated, observed)
    require(expected == capture["status"], "Saved comparison status is inconsistent")
    return f"Base block {row['block_number']}: verified round {round_id}, NAV {value}, recorded age {row['age_seconds']}s ({expected})."


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("captures", nargs="+", metavar="CAPTURE")
    args = parser.parse_args()
    for path in args.captures:
        try:
            with open(path, encoding="utf-8") as source:
                print(verify(json.load(source)))
        except (OSError, KeyError, ValueError, TypeError, AttributeError, OverflowError, InvalidOperation) as exc:
            sys.exit(f"{path}: verification did not complete: {exc}")
