# Base Stock Signal Lens — bounded feasibility probe

A dependency-free, read-only CLI for the official NVDAc tokenized-stock record and Chainlink NAV/reference feed on Base. It does not provide trade execution, recommendations, market price, wallet access, or eligibility determination.

Public captured demo: https://main.dldj6uf3f3wqm.amplifyapp.com/

Run a fresh check: `python3 lens.py` (Python 3.9+, no keys). For offline decision tests run `python3 -m unittest -q`.

The CLI reads the public Coinbase token list and feed mapping, verifies Base chain ID 8453 at the official public RPC, then calls `decimals()` and `latestRoundData()` on the mapped feed at the same numbered Base block. The report includes the observed block number/hash and the feed round. It prints the observation time, source URLs, feed update time and age. `recent_reference` means the feed timestamp is at most 24 hours old; it does **not** mean a market is open, a token is tradable, or the reference is suitable for execution. `aged_reference`, `source_mismatch`, and `unavailable` require caution. A reference with a missing API value or timestamp is marked `comparison_unavailable`. A difference in API and feed value or timestamp is marked `source_mismatch`. The API and the chain are not observed atomically; a mismatch is a reason to recheck, not evidence that either source is incorrect. The API's NAV and the onchain NAV are reference values, not bid/ask prices. The official feed can hold its last value outside US equity hours or during corporate actions. No rate-limit or access restrictions are bypassed.

Official sources: [API overview](https://docs.base.org/sdks/tokenized-stocks/overview.md), [integration/feeds](https://docs.base.org/build-on-base/integrate-defi/list-tokenized-stocks.md). API base URL: https://api.coinbase.com/v1/tokenized-stocks. RPC: https://mainnet.base.org.

No wallet, broker, credentials, or trade. The static web view replays only the timestamped sample. It does not detect whether the NYSE or Nasdaq is currently open, determine corporate action status, or estimate an executable price.

Probe scope: one asset and one invocation; this is not a final product entry. The token list is requested with page size 500 and the CLI reports unavailable if the chosen token is absent from that page.
