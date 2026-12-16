# Verification

Entry: `main.py` (multi-source Dijkstra; Dial buckets for short roads,
parallel-road collapsing for dense small maps, stack reachability for
all-zero roads, binary heap otherwise). This file was added in a second
commit with `main.py` byte-identical to the entry commit.

Checks run before entering:

- Public examples `ex1-brief`, `ex2-edges`, `p1-practice`: exact match with
  the kit reference outputs, both via stdin and via the grader contract
  (`MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR`, `python3 -P -s main.py`).
  `grade-local --driver process` could not run on the build machine (no
  Python 3.13 / docker there); the env-dir runs above mirror its contract.
- Listing sample: `5 11` as expected.
- 300 randomized fuzz cases (1–6 maps each, weight caps 0/1/5/16/17/100/10^6,
  parallel and self roads, unreachable nodes) against a naive heapq
  Dijkstra oracle: all exact.
- Synthetic hidden-regime benchmarks (largest map 5,000 nodes / 25,000 roads
  plus a near-largest map, 32 small-weight maps, dense parallel-road maps,
  chains with shortcuts, grids, zero/tiny weights, long roads, sparse maps):
  all exact; interleaved timing against the naive oracle ranged from parity
  on large-weight maps to about 1.6x faster on 32 small-weight maps.
