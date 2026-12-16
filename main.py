"""Fastest multi-source shortest paths over weighted directed road maps.

Input (the only file in /input): T maps, each 'N M S', a line of S hub
nodes, then M lines 'u v w' (one-way, 0 <= w <= 10^6).  For each map the
answer line is '<reachable count> <sum of shortest distances from the
nearest hub>', written to /output/<id>.out.

Speed notes (CPU time is the score, one fresh run per test case):
  * Every integer is parsed in bulk with map(int, data.split()).
  * Roads are packed into single ints (v << 20 | w) in per-node lists, so
    building and relaxing them touches one small int per road instead of a
    tuple.  Heap entries are packed too (distance << 13 | node, nodes are
    < 5000 < 8192), so heap comparisons are plain int comparisons.
  * heappush/heappop come from _heapq, the C accelerator behind heapq:
    importing heapq itself would compile heapq.py afresh on every run
    (the sandbox filesystem is read-only), which the rules price at about
    0.01 s of CPU per case.
  * All hubs enter the heap at distance 0 at once (one Dijkstra per map,
    not one per hub), stale heap entries are skipped by comparing against
    the settled distance array, and the search stops as soon as every
    node is settled.
  * Degenerate maps are answered without building anything: no roads
    means only the hubs are reachable, and if every node is a hub every
    distance is 0.
  * Maps whose roads are all tiny (length <= 5, detected by sampling the
    first weights and confirming with a C-speed max over the rest) use
    Dial's bucket Dijkstra instead of a heap: pending distances always
    lie within [current, current + 5], so six circular buckets suffice
    and pushes/pops are plain list append/pop.
"""

import os
from _heapq import heappop, heappush

INF = 1 << 62


def solve(data):
    """Return the answer text for one test case's raw input bytes."""
    a = list(map(int, data.split()))
    if not a:
        return ""
    t = a[0]
    p = 1
    out = []
    append_out = out.append
    for _ in range(t):
        n = a[p]
        m = a[p + 1]
        s = a[p + 2]
        p += 3
        hubs = a[p:p + s]
        p += s
        if m == 0:
            append_out(f"{s} 0")
            continue
        if s == n:
            # Every node is a hub: all distances are 0, roads irrelevant.
            p += 3 * m
            append_out(f"{n} 0")
            continue

        end = p + 3 * m
        # Tiny-weight maps get Dial's buckets (see module docstring).  The
        # sample keeps the check near-free on ordinary maps: only when the
        # first weights are all tiny is the full max confirmed, in C.
        max_w = -1
        if max(a[p + 2:p + 2 + 3 * (m if m < 64 else 64):3]) <= 5:
            max_w = max(a[p + 2:end:3])

        # Build packed adjacency: code = (v << 20) | w  (w <= 10^6 < 2^20).
        adj = [[] for _ in range(n)]
        it = iter(a[p:end])
        for u in it:
            adj[u].append((next(it) << 20) | next(it))
        p = end

        dist = [INF] * n
        count = 0
        total = 0
        if 0 <= max_w <= 5:
            width = max_w + 1
            buckets = [[] for _ in range(width)]
            for h in hubs:
                dist[h] = 0
                buckets[0].append(h)
            pending = s
            cur = 0
            while pending:
                bucket = buckets[cur % width]
                if not bucket:
                    # Jump to the next non-empty bucket; pending distances
                    # lie within max_w of cur, so one is at most max_w on.
                    for step in range(1, width):
                        if buckets[(cur + step) % width]:
                            cur += step
                            break
                    continue
                u = bucket.pop()
                pending -= 1
                if dist[u] != cur:
                    continue
                count += 1
                total += cur
                if count == n:
                    break
                for code in adj[u]:
                    v = code >> 20
                    nd = cur + (code & 1048575)
                    if nd < dist[v]:
                        dist[v] = nd
                        buckets[nd % width].append(v)
                        pending += 1
        else:
            heap = []
            push = heappush
            pop = heappop
            for h in hubs:
                dist[h] = 0
                push(heap, h)  # packed entry: distance 0, node h
            while heap:
                e = pop(heap)
                u = e & 8191
                d = e >> 13
                if d != dist[u]:
                    continue
                count += 1
                total += d
                if count == n:
                    break
                for code in adj[u]:
                    v = code >> 20
                    nd = d + (code & 1048575)
                    if nd < dist[v]:
                        dist[v] = nd
                        push(heap, (nd << 13) | v)
        append_out(f"{count} {total}")
    return "\n".join(out) + "\n"


def main():
    try:
        names = os.listdir("/input")
    except OSError:
        names = []
    if names:
        name = names[0]
        with open("/input/" + name, "rb") as f:
            data = f.read()
        answer = solve(data)
        out_name = name.rsplit(".", 1)[0] + ".out"
        with open("/output/" + out_name, "w") as f:
            f.write(answer)
    else:
        # Local convenience only: the grader always mounts /input.
        import sys

        sys.stdout.write(solve(sys.stdin.buffer.read()))


if __name__ == "__main__":
    main()
