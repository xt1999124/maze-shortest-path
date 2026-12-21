#!/usr/bin/env python3
"""Fastest maze shortest-path solver.

For each grid maze (`.` open, `#` wall, `S` start, `E` exit) print the
fewest 4-direction steps from S to E, or -1 when E is unreachable.

Method: bitset breadth-first search. The whole grid is one Python int,
one bit per cell (cell p in reading order is bit n-1-p, the layout
int(binary_string, 2) produces). One BFS level is four shifts and a
few ANDs on that int, so a level costs a handful of C-level big-int
operations however wide the frontier is; the row-edge masks stop a
left/right step from wrapping into the neighbouring row. The open
mask is built with bytes.translate plus int(..., 2), both C loops.

Input layouts accepted: a leading T with T mazes each headed by
"R C"; a single maze headed by "R C"; or a bare grid of rows.
Output is one integer per maze, in input order.

I/O: the grader mounts one case at /input/<id>.in and reads
/output/<id>.out (MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR stand in
for the mounts outside a container). With no input directory
present the program falls back to argv files, then stdin/stdout.
"""

import os
import sys

# '#' -> '0', every other byte -> '1' (rows hold only . # S E).
_TO_BITS = bytes(48 if b == 35 else 49 for b in range(256))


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
    return -1


def _clean_row(row, c_count):
    row = row.strip()
    if len(row) != c_count:
        row = row.replace(b" ", b"").replace(b"\t", b"")
    return row[:c_count].ljust(c_count, b"#")


def _parse_mazes(raw):
    lines = [ln.strip() for ln in raw.split(b"\n")]
    while lines and not lines[-1]:
        lines.pop()
    if not lines:
        return []
    first = lines[0].split()
    mazes = []
    if len(first) == 1 and first[0].isdigit():
        # T mazes, each headed by "R C".
        pos = 1
        for _ in range(int(first[0])):
            if pos >= len(lines):
                break
            head = lines[pos].split()
            pos += 1
            if len(head) < 2:
                break
            r_count, c_count = int(head[0]), int(head[1])
            rows = [_clean_row(lines[pos + i], c_count)
                    for i in range(r_count) if pos + i < len(lines)]
            pos += r_count
            mazes.append((rows, r_count, c_count))
        return mazes
    if len(first) == 2 and first[0].isdigit() and first[1].isdigit():
        r_count, c_count = int(first[0]), int(first[1])
        rows = [_clean_row(lines[1 + i], c_count)
                for i in range(r_count) if 1 + i < len(lines)]
        return [(rows, r_count, c_count)]
    rows = [ln.replace(b" ", b"") for ln in lines if ln]
    if not rows:
        return []
    c_count = max(len(r) for r in rows)
    rows = [r.ljust(c_count, b"#") for r in rows]
    return [(rows, len(rows), c_count)]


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
