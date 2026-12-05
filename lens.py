#!/usr/bin/env python3
"""Read-only NVDAc reference-data lens using official public endpoints."""
import datetime as dt
import json
import re
import sys
import urllib.error
import urllib.request
from decimal import Decimal, InvalidOperation

DOCS = "https://docs.base.org/sdks/tokenized-stocks/overview.md"
INTEGRATION = "https://docs.base.org/build-on-base/integrate-defi/list-tokenized-stocks.md"
LIST = "https://api.coinbase.com/v1/tokenized-stocks?page_size=500"
FEEDS = "https://api.coinbase.com/v1/tokenized-stocks/nav-feeds"
RPC = "https://mainnet.base.org"
TOKEN = "0xb20000000000000000000078ee7ce2fe4908108c"
HEADERS = {"User-Agent": "BaseStockSignalLens/0.1"}
UTC = dt.timezone.utc

def get_json(url, payload=None):
    headers = dict(HEADERS)
    if payload is not None:
        headers["Content-Type"] = "application/json"
        payload = json.dumps(payload).encode()
    request = urllib.request.Request(url, data=payload, headers=headers)
    with urllib.request.urlopen(request, timeout=12) as response:
        return json.load(response, parse_float=str)

def rpc(method, params):
    data = get_json(RPC, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params})
    if "error" in data or "result" not in data:
        raise ValueError("RPC " + str(data.get("error", "missing result")))
    return data["result"]

def timestamp(value):
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))

def classify(api_price, api_time, reference, updated, observed):
    """A 24-hour descriptive window, compared only at the same feed update."""
    if not api_time or api_price is None:
        return "comparison_unavailable"
    if timestamp(api_time) != updated:
        return "source_mismatch"
    if Decimal(str(api_price)) != reference:
        return "source_mismatch"
    return "recent_reference" if (observed-updated).total_seconds() <= 86400 else "aged_reference"

def result():
    observed = dt.datetime.now(UTC)
    output = {"asset": "NVDAc", "observed_at_utc": observed.isoformat(),
              "status": "unavailable", "source_urls": {
                  "documentation": [DOCS, INTEGRATION],
                  "token_list": LIST, "feed_map": FEEDS, "base_rpc": RPC},
              "limits": "NAV is a Chainlink total-return reference, not a bid, ask, execution price, or trading signal. Off-hours and corporate-action pauses can hold the last value."}
    try:
        records = get_json(LIST).get("tokens", [])
        token = next((x for x in records if x.get("contract_address", "").lower() == TOKEN), None)
        if token is None:
            raise ValueError("NVDAc contract absent from current first page; pagination/availability must be checked")
        output["token"] = {k: token.get(k) for k in
                           ("contract_address", "symbol", "name", "total_supply", "multiplier",
                            "nav_price", "nav_price_updated_at")}
        feeds = get_json(FEEDS).get("nav_feeds", [])
        feed = next((x.get("nav_feed_address") for x in feeds
                     if x.get("contract_address", "").lower() == TOKEN), None)
        if not isinstance(feed, str) or not re.fullmatch("0x[0-9a-fA-F]{40}", feed):
            raise ValueError("No current official NAV feed mapping for NVDAc")
        output["feed_address"] = feed
        chain = rpc("eth_chainId", [])
        if chain != "0x2105":
            raise ValueError("Unexpected chain ID: " + str(chain))
        block = rpc("eth_getBlockByNumber", ["latest", False])
        tag = block["number"]
        block_hash = block["hash"]
        if not re.fullmatch(r"0x[0-9a-fA-F]+", tag) or not re.fullmatch(r"0x[0-9a-fA-F]{64}", block_hash):
            raise ValueError("Invalid Base block metadata")
        decimals = int(rpc("eth_call", [{"to": feed, "data": "0x313ce567"}, tag]), 16)
        if not 0 <= decimals <= 36:
            raise ValueError("Implausible feed decimals")
        raw = rpc("eth_call", [{"to": feed, "data": "0xfeaf968c"}, tag])
        if not isinstance(raw, str) or not raw.startswith("0x") or len(raw) != 322:
            raise ValueError("Malformed latestRoundData response")
        words = [int(raw[i:i+64], 16) for i in range(2, 322, 64)]
        answer = words[1] if words[1] < 2**255 else words[1] - 2**256
        updated = dt.datetime.fromtimestamp(words[3], UTC)
        if answer <= 0 or updated > observed or words[3] == 0:
            raise ValueError("Invalid feed answer or timestamp")
        observed = dt.datetime.now(UTC)
        output["observed_at_utc"] = observed.isoformat()
        age = int((observed - updated).total_seconds())
        output["onchain"] = {"chain_id": chain, "block_number": int(tag, 16), "block_hash": block_hash, "feed_decimals": decimals,
                             "round_id": str(words[0]),
                             "nav_reference": str(Decimal(answer) / Decimal(10) ** decimals),
                             "updated_at_utc": updated.isoformat(), "age_seconds": age}
        output["status"] = classify(token.get("nav_price"), token.get("nav_price_updated_at"),
                                    Decimal(output["onchain"]["nav_reference"]), updated, observed)
        if output["status"] == "source_mismatch":
            output["limits"] += " The two references differ in value or timestamp. Source updates may be asynchronous."
        elif output["status"] == "comparison_unavailable":
            output["limits"] += " The API lacks a comparable value or timestamp."
        return output
    except (OSError, ValueError, KeyError, TypeError, AttributeError, InvalidOperation, OverflowError, StopIteration) as exc:
        output["status"] = "unavailable"
        output["error"] = type(exc).__name__ + ": " + str(exc)
        return output

if __name__ == "__main__":
    value = result()
    print(json.dumps(value, indent=2, ensure_ascii=False))
    sys.exit(0 if value["status"] != "unavailable" else 1)
