#!/usr/bin/env python3
"""Fastest maze shortest-path solver.

For each grid maze (`.` open, `#` wall, `S` start, `E` exit) print the
fewest 4-direction steps from S to E, or -1 when E is unreachable.
Mazes in one input file are separated by a blank line.

Method: hybrid breadth-first search. The first phase is a bitset BFS:
the whole grid is one Python int, one bit per cell (cell p in reading
order is bit n-1-p, the layout int(binary_string, 2) produces). One
BFS level is four shifts and a few ANDs on that int, so a level costs
a handful of C-level big-int operations however wide the frontier is;
row-edge masks stop a left/right step wrapping into the next row. If
the search runs past a level budget (a long narrow corridor, where
levels are many and the frontier is thin), it hands over to a plain
queue BFS seeded with the current frontier, whose total work is
linear in the cells however long the path is.

I/O: the grader mounts one case at /input/<id>.in and reads
/output/<id>.out (MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR stand in
for the mounts outside a container). With no input directory
present the program falls back to argv files, then stdin/stdout.
"""

import os
import sys
from array import array

# '#' -> '0', every other byte -> '1' (rows hold only . # S E).
_TO_BITS = bytes(48 if b == 35 else 49 for b in range(256))
# byte -> its 8 bits as 0/1 bytes, for mask-to-visited conversion.
_EXPAND = [bytes(((b >> (7 - i)) & 1) for i in range(8)) for b in range(256)]
_LEVEL_BUDGET = 2500


def _queue_bfs(data, r_count, c_count, dist, queue, e_pos):
    """Plain BFS continuing from queue cells whose dist is already set."""
    n = r_count * c_count
    head = 0
    wall = 35
    while head < len(queue):
        p = queue[head]
        head += 1
        d = dist[p] + 1
        col = p % c_count
        if col:
            q = p - 1
            if dist[q] < 0 and data[q] != wall:
                if q == e_pos:
                    return d
                dist[q] = d
                queue.append(q)
        if col + 1 < c_count:
            q = p + 1
            if dist[q] < 0 and data[q] != wall:
                if q == e_pos:
                    return d
                dist[q] = d
                queue.append(q)
        q = p - c_count
        if q >= 0 and dist[q] < 0 and data[q] != wall:
            if q == e_pos:
                return d
            dist[q] = d
            queue.append(q)
        q = p + c_count
        if q < n and dist[q] < 0 and data[q] != wall:
            if q == e_pos:
                return d
            dist[q] = d
            queue.append(q)
    return -1


def _solve_grid(rows, r_count, c_count):
    data = b"".join(rows)
    n = r_count * c_count
    s_pos = data.find(b"S")
    e_pos = data.find(b"E")
    if s_pos < 0 or e_pos < 0:
        return -1
    open_mask = int(data.translate(_TO_BITS), 2)
    if c_count == 1:
        right_ok = left_ok = 0
    else:
        # Within a row of C bits, column c sits at bit C-1-c.
        right_pat = (1 << c_count) - 2      # columns 0..C-2 may step right
        left_pat = (1 << (c_count - 1)) - 1  # columns 1..C-1 may step left
        repeat = ((1 << n) - 1) // ((1 << c_count) - 1)
        right_ok = right_pat * repeat
        left_ok = left_pat * repeat
    frontier = 1 << (n - 1 - s_pos)
    target = 1 << (n - 1 - e_pos)
    unseen = open_mask ^ frontier  # open cells not yet reached
    dist = 0
    while frontier:
        frontier = (
            ((frontier & right_ok) >> 1)
            | ((frontier & left_ok) << 1)
            | (frontier >> c_count)
            | (frontier << c_count)
        ) & unseen
        dist += 1
        if frontier & target:
            return dist
        unseen ^= frontier
        if dist >= _LEVEL_BUDGET and frontier:
            break
    else:
        return -1
    if not frontier:
        return -1
    # Hand over to queue BFS: mark every reached cell, seed the frontier.
    reached = open_mask & ~unseen
    pad = (8 - n % 8) % 8
    bits = reached.to_bytes((n + 7) // 8, "big")
    visited = bytearray(b"".join(_EXPAND[b] for b in bits)[pad:pad + n])
    dist_arr = array("i", [-1]) * n
    for p in range(n):
        if visited[p]:
            dist_arr[p] = 0
    queue = []
    f = frontier
    while f:
        lsb = f & -f
        p = n - lsb.bit_length()
        dist_arr[p] = dist
        queue.append(p)
        f ^= lsb
    return _queue_bfs(data, r_count, c_count, dist_arr, queue, e_pos)


def _parse_mazes(raw):
    mazes = []
    block = []
    for ln in raw.split(b"\n"):
        ln = ln.strip()
        if ln:
            block.append(ln)
        elif block:
            mazes.append(block)
            block = []
    if block:
        mazes.append(block)
    out = []
    for rows in mazes:
        # Tolerate a leading "R C" header line inside a block.
        if rows and rows[0][:1].isdigit():
            head = rows[0].split()
            if len(head) == 2 and head[0].isdigit() and head[1].isdigit():
                rows = rows[1:]
        if not rows:
            continue
        c_count = max(len(r) for r in rows)
        rows = [r.ljust(c_count, b"#") for r in rows]
        out.append((rows, len(rows), c_count))
    return out


def solve_bytes(raw):
    answers = [_solve_grid(rows, r, c) for rows, r, c in _parse_mazes(raw)]
    return "".join("%d\n" % a for a in answers)


def _read_case():
    """Return (input_bytes, output_path_or_None)."""
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        names = [n for n in os.listdir(in_dir) if n.endswith(".in")]
    except OSError:
        names = []
    if names:
        names.sort()
        name = names[0]
        with open(os.path.join(in_dir, name), "rb") as fh:
            data = fh.read()
        stem = name[:-3]
        return data, os.path.join(out_dir, stem + ".out")
    if len(sys.argv) > 1:
        with open(sys.argv[1], "rb") as fh:
            data = fh.read()
        return data, (sys.argv[2] if len(sys.argv) > 2 else None)
    return sys.stdin.buffer.read(), None


def main():
    data, out_path = _read_case()
    out = solve_bytes(data)
    if out_path:
        with open(out_path, "w") as fh:
            fh.write(out)
    else:
        sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
