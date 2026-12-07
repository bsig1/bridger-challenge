# Simple Bridger challenge solutions

Each `.brg` file is standalone and uses the required filename.

## Prerequisites: graph traversal

Number the courses in input order. Store each course's direct prerequisites
in an adjacency list. For each query, start a fresh depth-first search using
a list as a stack and an array of visited flags. Count a prerequisite only
the first time it is discovered. Mark the queried course visited initially,
so it never counts toward its own answer.

The visited array prevents double-counting shared prerequisites: a diamond
in the graph must count its shared ancestor once, not once per path.

The search takes O(n + m) time per query and O(n) extra space. Course names
are converted to numbers with a simple linear search because Bridger has no
built-in string dictionary. Including these lookups, setup is O(n*m), query
name lookup is O(n), and total time is O(n*m + q*(n+m)). Building adjacency
lists after finding the numbers takes O(n+m), using constant-time cons (`::`).

## Simplify: bottom-up recursion

Parse the prefix input into the specified Expr data type. To simplify a
node, first simplify its two children. Then apply the matching arithmetic
or identity rule to their results. Literals and X stay unchanged.

One pass suffices: the children already contain no reducible expression,
and a rewrite either produces a literal or returns an already-simplified
child. Keeping an Add or Mul means none of its root rules apply.

Time is O(N) for N tree nodes; recursive call depth is O(h) for tree height h,
and the result tree takes O(N) space. Arithmetic uses Bridger's signed
64-bit wrapping behavior.

## Scheduler: repeated sweeps

Store remaining work in an array. Repeatedly sweep jobs from 0 through n-1,
skipping finished jobs. Give each active job one quantum. If its remaining
work becomes nonpositive, print its number and decrease the unfinished count.

Each sweep is one round of the queue: surviving jobs retain their original
relative order. A finished job is printed exactly once because later sweeps
skip it. No explicit queue or sorting is needed.

Time is O(n*R), with R = max ceil(work/quantum), and space is O(n).
Here R is at most 20, so this is linear in n under the problem's bounds.

## Ledger: direct array updates

Keep balances in an array indexed by account number. For each transfer,
check the source balance. If sufficient, subtract from the source and add
to the destination. Otherwise leave both unchanged and remember the transfer
position if it is the first rejection. Print the array and that position.

Time is O(n+t) for t transfers; space is O(n). Input is processed in order,
so every decision uses balances after all previous accepted transfers.

## Planner: weighted graph traversal

Use exactly the Prerequisites algorithm. Replace `count += 1` with
`hours += credits[prerequisite]` when a course is first discovered.
The visited flags still ensure each course contributes once. Complexity
is the same as Prerequisites, plus an O(n) credit array.

## Running

Use the reference command-line interpreter for large cases:

```sh
bridger --steps prereqs.brg < testing/prereqs.in
bridger --steps simplify.brg < testing/simplify.in
bridger --steps scheduler.brg < testing/scheduler.in
bridger --steps ledger.brg < testing/ledger.in
bridger --steps planner.brg < testing/planner.in
```

The course provides platform-specific interpreter downloads here:
https://www.cs.montana.edu/users/murphy/courses/csci305/fall26/challenge/index.html

The browser playground is useful for small examples, but the course documents
an approximately 400-call recursion limit there. Deep Simplify inputs should
use the command-line interpreter, whose limit is much higher.

## Validation

All five programs passed 196 checks against the course's reference interpreter:
official examples, deterministic random cases checked against independent
Python implementations, edge cases, published upper-bound cases, and larger
stress cases. Inputs include shared graph ancestors, repeated queries,
rejected transfers, ties in job completion, wrapping arithmetic, random
expression trees, and deeply skewed expression trees.

Run the included verification script with Python 3:

```sh
python3 testing/verify.py --interpreter /path/to/bridger --stress
```

The interpreter binary is not included. Exact measurements for every test
are in `testing/results.json`. Wall-clock timings depend on the machine;
they are not a guarantee about the autograder's time limit.

| Program | Representative large input | Seconds | Interpreter steps |
|---|---|---:|---:|
| prereqs | 2,000 courses, 5,994 edges, 50 queries | 3.4788 | 127,573,522 |
| planner | 2,000 courses, 5,994 edges, 50 queries | 3.5131 | 127,793,484 |
| simplify | 2,999 nodes, skewed constant expression | 0.0199 | 103,456 |
| scheduler | 3,000 jobs, quantum 1, work 20 | 0.0286 | 1,506,211 |
| ledger | 2,000 accounts, 3,000 transfers | 0.0073 | 149,043 |
