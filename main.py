"""Fastest multi-source shortest paths for up to 32 directed road maps.

One pass over the input bytes (split + map(int, ...) in C), then per map:
  * all-zero roads  -> plain stack reachability (every distance is 0)
  * small weights   -> Dial's bucket Dijkstra (circular buckets, no heap)
  * dense small map -> parallel roads collapsed to their minimum first
  * otherwise       -> binary-heap Dijkstra from all hubs at once

Roads are stored as (node, length) tuples in per-node lists, built by
grouping the flat integer stream three at a time.  _heapq is the C
accelerator behind heapq; importing it directly skips compiling heapq.py
on every run, and os/sys are already loaded by the interpreter.
"""

from os import environ, listdir
from sys import stdin, stdout

from _heapq import heapify, heappop, heappush
from itertools import islice

INF = 1 << 62


def solve(data):
    nums = list(map(int, data.split()))
    if not nums:
        return ""
    out = []
    pos = 1
    for _ in range(nums[0]):
        n, m, s = nums[pos], nums[pos + 1], nums[pos + 2]
        pos += 3
        hubs = nums[pos:pos + s]
        pos += s
        end = pos + 3 * m
        if m == 0 or s == n:
            # No roads, or every node is a hub: only hubs, all at 0.
            out.append(f"{s} 0" if m == 0 else f"{n} 0")
            pos = end
            continue

        # A quick sample decides whether the exact largest road length is
        # worth computing: it only matters for the bucket/zero paths.
        sample = nums[pos + 2:pos + 2 + 3 * min(m, 128):3]
        maxw = max(nums[pos + 2:end:3]) if max(sample) <= 1024 else -1

        if maxw == 0:
            adj = [[] for _ in range(n)]
            it = islice(nums, pos, end)
            for u, v, _w in zip(it, it, it):
                adj[u].append(v)
            seen = bytearray(n)
            stack = []
            for h in hubs:
                seen[h] = 1
                stack.append(h)
            count = 0
            while stack:
                u = stack.pop()
                count += 1
                for v in adj[u]:
                    if not seen[v]:
                        seen[v] = 1
                        stack.append(v)
            out.append(f"{count} 0")
            pos = end
            continue

        if m > 2 * n * n:
            # Dense small map: most roads run beside a parallel road, so
            # keep only the shortest road for each ordered pair first.
            best = [INF] * (n * n)
            it = islice(nums, pos, end)
            for u, v, w in zip(it, it, it):
                i = u * n + v
                if w < best[i]:
                    best[i] = w
            adj = [
                [(v, w) for v, w in enumerate(best[u * n:(u + 1) * n])
                 if w != INF and v != u]
                for u in range(n)
            ]
        else:
            adj = [[] for _ in range(n)]
            it = islice(nums, pos, end)
            for u, v, w in zip(it, it, it):
                if u != v:  # a road back to its own node never helps
                    adj[u].append((v, w))
        pos = end

        dist = [INF] * n
        count = 0
        total = 0
        # Dial's algorithm scans one bucket per distance unit, so use it
        # only where roads are short and plentiful enough that the scan
        # stays well below the heap work it replaces.
        if maxw > 0 and (maxw <= 128 and m >= 2 * n
                         or maxw <= 1024 and m > 4 * n):
            size = maxw + 1
            buckets = [[] for _ in range(size)]
            queued = 0
            for h in hubs:
                dist[h] = 0
                buckets[0].append(h)
                queued += 1
            cur = 0
            idx = 0
            while queued:
                bucket = buckets[idx]
                while bucket:
                    u = bucket.pop()
                    queued -= 1
                    if dist[u] != cur:
                        continue  # stale: settled via a shorter road
                    count += 1
                    total += cur
                    for v, w in adj[u]:
                        nd = cur + w
                        if nd < dist[v]:
                            dist[v] = nd
                            buckets[nd % size].append(v)
                            queued += 1
                if count == n:
                    break
                cur += 1
                idx += 1
                if idx == size:
                    idx = 0
        else:
            heap = [(0, h) for h in hubs]
            for h in hubs:
                dist[h] = 0
            heapify(heap)
            while heap:
                d, u = heappop(heap)
                if d != dist[u]:
                    continue  # stale heap entry
                count += 1
                total += d
                if count == n:
                    break
                for v, w in adj[u]:
                    nd = d + w
                    if nd < dist[v]:
                        dist[v] = nd
                        heappush(heap, (nd, v))
        out.append(f"{count} {total}")
    return "\n".join(out) + "\n"


def main():
    in_dir = environ.get("MAKEFUN_INPUT_DIR", "/input")
    try:
        names = [name for name in listdir(in_dir) if name.endswith(".in")]
    except OSError:
        names = []
    if names:
        name = names[0]
        with open(f"{in_dir}/{name}", "rb") as fh:
            data = fh.read()
        out_dir = environ.get("MAKEFUN_OUTPUT_DIR", "/output")
        with open(f"{out_dir}/{name[:-3]}.out", "w") as fh:
            fh.write(solve(data))
    else:
        # No mounted input (the listing's sample check): stdin -> stdout.
        stdout.write(solve(stdin.buffer.read()))


main()
