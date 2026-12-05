#!/usr/bin/env python3
"""Render one saved lens.py JSON observation as a dependency-free static page."""
import argparse
import html
import json
from pathlib import Path
from string import Template


HERE = Path(__file__).resolve().parent


def esc(value):
    if value is None or value == "":
        return "Not supplied"
    return html.escape(str(value), quote=True)


def lag(seconds):
    if seconds is None:
        return "Not available"
    try:
        total = int(seconds)
    except (TypeError, ValueError):
        return "Not available"
    if total < 0:
        return "Not available"
    days, rem = divmod(total, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, secs = divmod(rem, 60)
    parts = []
    for amount, unit in ((days, "d"), (hours, "h"), (minutes, "m"), (secs, "s")):
        if amount or (unit == "s" and not parts):
            parts.append(f"{amount}{unit}")
    return " ".join(parts) + f" ({total:,} seconds)"


def render(data):
    if not isinstance(data, dict):
        raise ValueError("Capture root must be an object")
    token = data.get("token") or {}
    chain = data.get("onchain") or {}
    if not isinstance(token, dict) or not isinstance(chain, dict):
        raise ValueError("token and onchain must be objects")
    status = str(data.get("status") or "unavailable")
    status_labels = {
        "recent_reference": "Feed age ≤ 24 hours at capture",
        "aged_reference": "Feed age > 24 hours at capture",
        "source_mismatch": "API and feed references differ",
        "comparison_unavailable": "API comparison unavailable",
        "unavailable": "Observation unavailable",
    }
    label = status_labels.get(status, status.replace("_", " ").capitalize())
    tone = "warn" if status in ("aged_reference", "source_mismatch", "comparison_unavailable", "unavailable") else "plain"
    observed = esc(data.get("observed_at_utc"))
    feed_time = esc(chain.get("updated_at_utc"))
    nav = esc(chain.get("nav_reference"))
    api_nav = esc(token.get("nav_price"))
    feed = esc(data.get("feed_address"))
    contract = esc(token.get("contract_address"))
    is_observed = bool(chain.get("nav_reference") is not None)
    chain_text = "8453 / 0x2105 — verified in capture" if chain.get("chain_id") == "0x2105" else "Base 8453 target — not verified in capture"
    alert = (
        "This is a saved observation. Values and lag are fixed at the capture time; "
        "the page does not refresh or indicate current market status."
    )
    if not is_observed:
        alert = (
            "This saved observation did not obtain an onchain NAV. No reference value "
            "is inferred; inspect the capture for the recorded error."
        )
    if status == "source_mismatch":
        alert += " The API and onchain values or timestamps differ."
    detail = esc(data.get("error")) if data.get("error") else "The read-only probe recorded no error."
    template = Template("""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light">
  <meta name="description" content="A saved, read-only view of tokenized stock NAV reference data on Base.">
  <title>Base Stock Signal Lens · Saved observation</title>
  <link rel="stylesheet" href="./styles.css">
</head>
<body>
<a class="skip" href="#main">Skip to observation</a>
<header class="mast"><div class="shell mast-inner"><div class="brand"><span class="mark" aria-hidden="true"></span>Base Stock Signal Lens</div><div class="mast-note">Research concept / saved snapshot</div></div></header>
<main id="main" class="shell">
  <div class="hero">
    <div><p class="eyebrow">Reference data, with context</p><h1>See the signal.<br>Read the timestamp.</h1><p class="intro">A focused view of the $asset tokenized stock NAV reference on Base, pairing the public API value with the mapped onchain feed. Every number below belongs to one saved observation.</p></div>
    <aside class="hero-aside"><strong>What this lens is for</strong><p>Check the value, its source, and its age together. A NAV reference is not a bid, ask, execution price, or trading recommendation.</p></aside>
  </div>
  <div class="notice $alert_class" role="note">$alert</div>
  <div class="grid">
    <section class="panel" aria-labelledby="observation-title">
      <p class="panel-kicker">01 / Onchain NAV reference</p><h2 id="observation-title">$asset at capture</h2>
      <div class="main-value">$nav <small>USD reference</small></div>
      <p class="subtle">Chainlink total-return NAV reference from the mapped feed; not an executable market price.</p>
      <div class="measure"><dl class="facts">
        <dt>Observed at</dt><dd>$observed</dd>
        <dt>Feed updated at</dt><dd>$feed_time</dd>
        <dt>Lag at capture</dt><dd>$lag</dd>
        <dt>Observation label</dt><dd><span class="status $tone">$status_label</span></dd>
      </dl></div>
    </section>
    <section class="panel" aria-labelledby="context-title">
      <p class="panel-kicker">02 / Capture context</p><h2 id="context-title">Know what was read</h2>
      <dl class="facts">
        <dt>Network</dt><dd>$chain_text</dd>
        <dt>Token contract</dt><dd class="code">$contract</dd>
        <dt>Mapped NAV feed</dt><dd class="code">$feed</dd>
        <dt>Base block number</dt><dd>$block_number</dd>
        <dt>Base block hash</dt><dd class="code">$block_hash</dd>
        <dt>Feed round ID</dt><dd class="code">$round_id</dd>
        <dt>Feed decimals</dt><dd>$decimals</dd>
      </dl>
      <p class="subtle measure">The official token list supplies the token record; the official NAV feed map supplies the feed address. The Base RPC returned the chain ID and feed call results.</p>
    </section>
  </div>
  <section class="section" aria-labelledby="compare-title">
    <div class="section-head"><div><p class="eyebrow">Two sources / one capture</p><h2 id="compare-title">Compare the recorded references</h2></div><p>These values may differ in update time. Neither is a trading quote. An empty value means the observation did not supply it.</p></div>
    <div class="compare">
      <article class="panel"><p class="source-name">Coinbase public API</p><div class="source-value">$api_nav</div><dl class="facts"><dt>API update timestamp</dt><dd>$api_time</dd></dl><footer>Source: <a href="https://api.coinbase.com/v1/tokenized-stocks?page_size=500">tokenized stock list</a></footer></article>
      <article class="panel"><p class="source-name">Base onchain feed</p><div class="source-value">$nav</div><dl class="facts"><dt>Feed update timestamp</dt><dd>$feed_time</dd></dl><footer>Source: <a href="https://mainnet.base.org">Base public RPC</a> / mapped Chainlink feed</footer></article>
    </div>
  </section>
  <section class="section" aria-labelledby="path-title">
    <div class="section-head"><div><p class="eyebrow">Evidence path</p><h2 id="path-title">From record to reference</h2></div></div>
    <div class="provenance">
      <div class="step"><span class="step-num">STEP 01</span><strong>Identify the token</strong><p>Match the captured $asset contract against the Coinbase tokenized stock list.</p></div>
      <div class="step"><span class="step-num">STEP 02</span><strong>Map the NAV feed</strong><p>Read the official feed map for that contract and retain its feed address.</p></div>
      <div class="step"><span class="step-num">STEP 03</span><strong>Read Base onchain</strong><p>Verify chain ID 8453, then call <span class="code">decimals()</span> and <span class="code">latestRoundData()</span> with <span class="code">eth_call</span> at the recorded block number.</p></div>
    </div>
    <div class="method"><strong>Interpretation boundary</strong><p>“Recent” only describes the feed timestamp's age at capture. The feed can retain its last value outside US equity hours or during corporate actions. This snapshot does not detect market hours, feed pauses, token availability, or price suitability. $detail</p></div>
  </section>
  <section class="section" aria-labelledby="files-title">
    <p class="eyebrow">Inspect the evidence</p><h2 id="files-title">Source and saved data</h2>
    <p class="muted">Open the raw capture or the source archive to review this exact observation and its read-only probe.</p>
    <nav class="resources" aria-label="Evidence and documentation"><a href="./demo.mp4">Watch the walkthrough</a><a href="./capture.json">Download capture JSON</a><a href="./source.zip">Download source ZIP</a><a href="https://docs.base.org/sdks/tokenized-stocks/overview.md">Official API overview</a><a href="https://docs.base.org/build-on-base/integrate-defi/list-tokenized-stocks.md">Official integration guide</a></nav>
  </section>
</main>
<footer class="site"><div class="shell foot-inner"><span>Base Stock Signal Lens · bounded research concept</span><span>Read-only snapshot · no wallet or order flow</span></div></footer>
</body>
</html>
""")
    return template.substitute(
        asset=esc(data.get("asset") or token.get("symbol") or "Token"),
        alert_class="warn" if status in ("source_mismatch", "unavailable") else "",
        alert=esc(alert), nav=nav, observed=observed, feed_time=feed_time,
        lag=esc(lag(chain.get("age_seconds"))), tone=tone, status_label=esc(label),
        chain_text=esc(chain_text), contract=contract, feed=feed,
        block_number=esc(chain.get("block_number")), block_hash=esc(chain.get("block_hash")),
        round_id=esc(chain.get("round_id")), decimals=esc(chain.get("feed_decimals")),
        api_nav=api_nav, api_time=esc(token.get("nav_price_updated_at")),
        detail=detail
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", nargs="?", type=Path, default=HERE / "capture.json")
    parser.add_argument("--output", type=Path, default=HERE / "index.html")
    args = parser.parse_args()
    data = json.loads(args.capture.read_text(encoding="utf-8"))
    page = render(data)
    args.output.write_text(page, encoding="utf-8")
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()
