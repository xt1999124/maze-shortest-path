# Maze Shortest Path

A fast Python maze solver: for each grid maze (`.` open, `#` wall,
`S` start, `E` exit) it prints the fewest 4-direction steps from S
to E, or -1 when E is unreachable.

The search is a hybrid breadth-first search. It starts as a bitset
BFS: the whole grid is one Python integer, one bit per cell, so one
BFS level is four shifts and a few ANDs on that integer: a handful
of C-level big-int operations however wide the frontier is.
Row-edge masks stop a left/right step from wrapping into the
neighbouring row, and the open-cell mask is built with
`bytes.translate` plus `int(..., 2)`, both C loops. If the search
runs past a level budget (a long narrow corridor), it hands over
to a plain queue BFS seeded with the current frontier, whose work
is linear in the cells however long the path is. Mazes in one
input file are separated by a blank line. Standard library only.

Run it with a case mounted at `/input/<id>.in`; the answer is
written to `/output/<id>.out`. Outside a container,
`MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR` stand in for the mounts,
and with no input directory present it falls back to argv files,
then stdin/stdout.

![make.fun](https://make.fun/badge.svg)
