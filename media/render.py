#!/usr/bin/env python3
"""Render a 42 s, captioned, read-only Base Stock Signal Lens evidence video.

Uses only a saved web/capture.json and a local ffmpeg binary with drawtext.
No browser, market request, or trade action is performed.
"""
import datetime as dt
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAPTURE = ROOT / "web/capture.json"
OUTPUT = ROOT / "web/demo.mp4"
FFMPEG = Path(os.environ.get("FFMPEG_BIN") or shutil.which("ffmpeg") or "ffmpeg")
FONT = Path("/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf")
BOLD = Path("/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf")
W, H, FPS = 1280, 720, 24
DURATION = 7

def utc(value):
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(dt.timezone.utc)

def text_filter(tmp, name, value, x, y, size=29, color="eaf3fa", bold=False):
    path = tmp / (name + ".txt")
    path.write_text(str(value), encoding="utf-8")
    face = BOLD if bold else FONT
    return "drawtext=fontfile={}:textfile={}:fontcolor=0x{}:fontsize={}:x={}:y={}".format(
        face, path, color, size, x, y
    )

def scene(tmp, index, title, kicker, rows, caption, note):
    tmp.mkdir()
    filters = [
        "drawbox=x=0:y=0:w=1280:h=8:color=0x5ac8bf:t=fill",
        "drawbox=x=45:y=163:w=1190:h=395:color=0x142c46:t=fill",
        "drawbox=x=45:y=578:w=1190:h=89:color=0x173f53:t=fill",
        "drawbox=x=45:y=578:w=8:h=89:color=0x5ac8bf:t=fill",
        text_filter(tmp, "brand", "BASE STOCK SIGNAL LENS", 50, 35, 24, "5ac8bf", True),
        text_filter(tmp, "number", "{:02d} / 06".format(index), 1128, 35, 20, "a7bed3"),
        text_filter(tmp, "title", title, 50, 79, 43, "f1f7fb", True),
        text_filter(tmp, "kicker", kicker, 78, 190, 21, "5ac8bf", True),
    ]
    for i, row in enumerate(rows):
        content, size, color, bold = row
        filters.append(text_filter(tmp, "row{}".format(i), content, 78, 243 + i * 62, size, color, bold))
    filters.append(text_filter(tmp, "caption", caption, 78, 598, 27, "ffffff", True))
    filters.append(text_filter(tmp, "note", note, 50, 682, 17, "a7bed3"))
    target = tmp / ("scene-{:02d}.png".format(index))
    subprocess.run([
        str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", "color=c=0x0d2036:s=1280x720:r=1",
        "-frames:v", "1", "-vf", ",".join(filters), str(target)
    ], check=True)
    return target

def main():
    if not CAPTURE.exists():
        raise SystemExit("Missing observed capture: " + str(CAPTURE))
    if not FFMPEG.is_file() or not FONT.is_file() or not BOLD.is_file():
        raise SystemExit("Existing EC2 renderer or fonts unavailable")
    c = json.loads(CAPTURE.read_text())
    token, chain = c["token"], c["onchain"]
    observed = utc(c["observed_at_utc"])
    updated = utc(chain["updated_at_utc"])
    feed_updated = utc(token["nav_price_updated_at"])
    lag = observed - updated
    if lag.total_seconds() < 0 or lag.total_seconds() > 86400:
        raise SystemExit("Capture has invalid snapshot lag")
    assert token["nav_price"] == chain["nav_reference"]
    assert feed_updated == updated
    lag_label = "{}m {}s".format(int(lag.total_seconds()) // 60, int(lag.total_seconds()) % 60)
    sources = c["source_urls"]
    assert sources["documentation"][0].startswith("https://docs.base.org/")
    assert sources["token_list"].startswith("https://api.coinbase.com/")
    assert sources["base_rpc"] == "https://mainnet.base.org"

    with tempfile.TemporaryDirectory(prefix="base-lens-render-") as work:
        tmp = Path(work)
        scenes = [
            ("A read-only NAV reference", "OBSERVED BASE PROTOTYPE", [
                ("NVDAc  |  NVIDIA Corporation", 32, "ffffff", True),
                ("Captured " + observed.strftime("%d %b %Y, %H:%M:%S UTC"), 26, "b5cbda", False),
                ("One saved snapshot. No live trading view.", 27, "b5cbda", False),
            ], "Follow the evidence behind one reference value.",
             "Source: observed web/capture.json on existing EC2"),
            ("Observed reference value", "CHAINLINK NAV FEED", [
                (token["nav_price"] + "  NAV reference", 47, "ffffff", True),
                ("Feed " + c["feed_address"][:10] + "..." + c["feed_address"][-8:], 26, "b5cbda", False),
                ("Token " + token["contract_address"][:10] + "..." + token["contract_address"][-8:], 26, "b5cbda", False),
            ], "NAV is a total-return reference, not an execution price.",
             "Coinbase token list + Base on-chain feed · observed capture"),
            ("Timestamp and snapshot lag", "FRESHNESS IS VISIBLE", [
                ("Feed update  " + updated.strftime("%H:%M:%S UTC"), 33, "ffffff", True),
                ("Observed     " + observed.strftime("%H:%M:%S UTC"), 33, "ffffff", True),
                ("Snapshot lag  " + lag_label, 32, "ffcb86", True),
            ], "A last value can persist during pauses or off-hours.",
             "Timestamps are from the saved capture; no market-status claim"),
            ("On-chain provenance", "BASE MAINNET READ", [
                ("Block  {:,}".format(chain["block_number"]), 32, "ffffff", True),
                ("Round  " + chain["round_id"], 28, "ffffff", True),
                ("Chain ID  " + chain["chain_id"] + "  |  feed decimals  " + str(chain["feed_decimals"]), 26, "b5cbda", False),
            ], "Trace the reference to an observed block and feed round.",
             "On-chain source: mainnet.base.org"),
            ("Official source trail", "OPEN THE PRIMARY SOURCES", [
                ("docs.base.org  /  tokenized-stocks overview", 26, "ffffff", True),
                ("api.coinbase.com  /  tokenized-stocks", 26, "ffffff", True),
                ("mainnet.base.org  /  feed read", 26, "ffffff", True),
            ], "Check documentation, token data, and on-chain evidence.",
             "Full URLs are linked on the prototype page"),
            ("Evidence, not a signal", "READ-ONLY BOUNDARY", [
                ("NAV is not a bid, ask, or execution price.", 29, "ffffff", True),
                ("No orders, returns, or recommendations.", 29, "ffffff", True),
                ("Review the source links and capture time.", 27, "b5cbda", False),
            ], "Base Stock Signal Lens keeps context with the number.",
             "Demonstration of an observed snapshot · 4 Dec 2026"),
        ]
        frames = [
            scene(tmp / ("s" + str(i)), i, *data)
            for i, data in enumerate(scenes, 1)
        ]
        listing = tmp / "concat.txt"
        with listing.open("w") as f:
            for frame in frames:
                f.write("file '{}'\nduration {}\n".format(frame, DURATION))
            f.write("file '{}'\nduration 0.041667\n".format(frames[-1]))
        subprocess.run([
            str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(listing),
            "-t", str(DURATION * len(frames)),
            "-vf", "fps={},format=yuv420p".format(FPS),
            "-c:v", "libx264", "-preset", "medium", "-crf", "22",
            "-movflags", "+faststart", str(OUTPUT)
        ], check=True)
    print(OUTPUT)

if __name__ == "__main__":
    main()
