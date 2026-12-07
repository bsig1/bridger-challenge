#!/usr/bin/env python3
"""Differential tests and reproducible stress inputs for the five .brg files.

Run: python3 testing/verify.py --interpreter /path/to/bridger [--stress]
Only the Python standard library is needed. No external submissions are made.
"""
import argparse
import json
import random
import re
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RNG = random.Random(305)
RESULTS = []


def run(binary, problem, label, data, expected, timeout=60):
    started = time.perf_counter()
    proc = subprocess.run([str(binary), '--steps', str(ROOT / (problem + '.brg'))],
                          input=data, text=True, capture_output=True, timeout=timeout)
    elapsed = time.perf_counter() - started
    assert proc.returncode == 0, (problem, label, proc.stderr)
    assert proc.stdout == expected, (problem, label, proc.stdout[:500], expected[:500])
    steps = int(re.search(r'steps: (\d+)', proc.stderr).group(1))
    row = dict(problem=problem, case=label, seconds=round(elapsed, 4), steps=steps)
    RESULTS.append(row)
    if label.startswith(('bench', 'stress', 'bound')):
        print(json.dumps(row), flush=True)


def lines(values):
    return ''.join(str(x) + '\n' for x in values)


def graph_case(n, edges, queries, credits=None):
    names = ['course_' + str(i) for i in range(n)]
    data = lines([n] + names)
    if credits is not None:
        data += ' '.join(map(str, credits)) + '\n'
    data += lines([len(edges)])
    data += ''.join(lines([names[a], names[b]]) for a, b in edges)
    data += lines([len(queries)] + [names[q] for q in queries])
    adj = [[] for _ in names]
    for a, b in edges:
        adj[a].append(b)
    answers = []
    for query in queries:
        seen, work = set(), list(adj[query])
        while work:
            v = work.pop()
            if v not in seen:
                seen.add(v)
                work.extend(adj[v])
        answers.append(sum(credits[v] for v in seen) if credits else len(seen))
    return data, lines(answers)


def ledger_case(balances, transfers):
    n = len(balances)
    data = f'{n}\n' + ' '.join(map(str, balances)) + f'\n{len(transfers)}\n'
    data += ''.join(' '.join(map(str, t)) + '\n' for t in transfers)
    balances = list(balances)
    rejected = -1
    for i, (a, b, amount) in enumerate(transfers):
        if balances[a] >= amount:
            balances[a] -= amount
            balances[b] += amount
        elif rejected == -1:
            rejected = i
    return data, lines(balances + [rejected])


def scheduler_case(quantum, work):
    # Independent oracle: completion order is stable by required round count.
    order = sorted(range(len(work)), key=lambda i: (work[i] + quantum - 1) // quantum)
    return f'{quantum} {len(work)}\n' + ' '.join(map(str, work)) + '\n', lines(order)


def wrap(n):
    return (n + (1 << 63)) % (1 << 64) - (1 << 63)


def expr_case(tree):
    # Independent bottom-up normalizer, applying all possible child rewrites.
    def normalize(e):
        if isinstance(e, (int, str)):
            return e
        op, a, b = e
        a, b = normalize(a), normalize(b)
        if isinstance(a, int) and isinstance(b, int):
            return wrap(a + b if op == 'add' else a * b)
        if op == 'add':
            return b if a == 0 else a if b == 0 else (op, a, b)
        return 0 if a == 0 or b == 0 else b if a == 1 else a if b == 1 else (op, a, b)

    def tokens(e):
        if isinstance(e, tuple):
            return [e[0]] + tokens(e[1]) + tokens(e[2])
        return [e]

    def display(e):
        if isinstance(e, int):
            return f'Lit({e})'
        if e == 'x':
            return 'X'
        return f'{e[0].title()}({display(e[1])}, {display(e[2])})'

    return lines(tokens(tree)), display(normalize(tree)) + '\n'


def random_expr(depth):
    if depth == 0 or RNG.random() < 0.3:
        return RNG.choice(['x', 0, 1, 2, 3, 4, 5])
    return (RNG.choice(['add', 'mul']), random_expr(depth - 1), random_expr(depth - 1))


def correctness(binary):
    for problem, expected in [
        ('prereqs', '4\n2\n0\n'), ('planner', '14\n7\n0\n'),
        ('simplify', 'Add(X, Lit(5))\n'), ('scheduler', '1\n3\n0\n2\n'),
        ('ledger', '20\n5\n45\n1\n')]:
        run(binary, problem, 'official-example', (ROOT / 'testing' / (problem + '.in')).read_text(), expected)
    for trial in range(30):
        n = RNG.randint(1, 20)
        order = list(range(n))
        RNG.shuffle(order)
        edges = [(order[a], order[b]) for a in range(n) for b in range(a)
                 if RNG.random() < 0.16]
        queries = [RNG.randrange(n) for _ in range(10)]
        for problem, credits in [('prereqs', None), ('planner', [RNG.randint(1, 5) for _ in range(n)])]:
            run(binary, problem, f'random-{trial}', *graph_case(n, edges, queries, credits))
        n = RNG.randint(2, 25)
        transfers = []
        for _ in range(RNG.randint(0, 80)):
            a, b = RNG.sample(range(n), 2)
            transfers.append((a, b, RNG.randint(1, 60)))
        run(binary, 'ledger', f'random-{trial}',
            *ledger_case([RNG.randint(0, 100) for _ in range(n)], transfers))
        run(binary, 'scheduler', f'random-{trial}',
            *scheduler_case(RNG.randint(1, 20), [RNG.randint(1, 20) for _ in range(RNG.randint(1, 100))]))
        run(binary, 'simplify', f'random-{trial}', *expr_case(random_expr(6)))
    for tree in ['x', 0, 5, ('mul', 0, ('add', 'x', 5)),
                 ('add', ('add', 'x', 1), 2), ('mul', ('add', 0, 'x'), 1)]:
        run(binary, 'simplify', 'edge', *expr_case(tree))
    overflow_tree = 5
    for _ in range(99):
        overflow_tree = ('mul', 5, overflow_tree)
    run(binary, 'simplify', 'integer-wrap', *expr_case(overflow_tree))
    for problem in ['prereqs', 'planner']:
        run(binary, problem, 'singleton', *graph_case(1, [], [0], [5] if problem == 'planner' else None))
        run(binary, problem, 'diamond', *graph_case(4, [(3, 2), (3, 1), (2, 0), (1, 0)],
                                                   [3, 0, 3], [1, 2, 3, 4] if problem == 'planner' else None))
    run(binary, 'ledger', 'no-transfers', *ledger_case([0, 100], []))
    run(binary, 'ledger', 'all-accepted', *ledger_case([60, 0], [(0, 1, 60), (1, 0, 60)]))
    run(binary, 'ledger', 'all-rejected', *ledger_case([0, 0], [(0, 1, 1), (1, 0, 1)]))
    run(binary, 'scheduler', 'singleton', *scheduler_case(1, [20]))
    print(f'Correctness: {len(RESULTS)} cases passed.', flush=True)


def benchmark(binary):
    # Constant q lets the graph results show scaling in n and m.
    for n in [100, 200, 400]:
        edges = [(a, b) for a in range(n) for b in range(max(0, a - 3), a)]
        for problem in ['prereqs', 'planner']:
            run(binary, problem, f'bench-n={n},q=3',
                *graph_case(n, edges, [n-1]*3, [i % 5 + 1 for i in range(n)] if problem == 'planner' else None))
    for n in [500, 1000, 2000]:
        run(binary, 'scheduler', f'bench-n={n},q=1,work=20', *scheduler_case(1, [20]*n))
        transfers = [(i % n, (i + 1) % n, 1) for i in range(n)]
        run(binary, 'ledger', f'bench-n=t={n}', *ledger_case([100]*n, transfers))
        # Right-skewed constant tree: one bottommost fold per root restart.
        nodes = n if n % 2 else n-1
        depth = (nodes - 1) // 2
        run(binary, 'simplify', f'bench-nodes={nodes}', 'add\n1\n'*depth + '1\n', f'Lit({depth+1})\n')


def stress(binary):
    for problem in ['prereqs', 'planner']:
        for n, q, label in [(400, 50, 'bound'), (2000, 50, 'stress')]:
            edges = [(a, b) for a in range(n) for b in range(max(0, a-3), a)]
            run(binary, problem, f'{label}-n={n},q={q}',
                *graph_case(n, edges, [n-1]*q, [1]*n if problem == 'planner' else None), timeout=180)
        run(binary, problem, 'stress-star-n=2000,q=50',
            *graph_case(2000, [(1999, i) for i in range(1999)], [1999]*50,
                        [5]*2000 if problem == 'planner' else None), timeout=180)
    run(binary, 'scheduler', 'bound-n=3000,q=1,work=20', *scheduler_case(1, [20]*3000), timeout=180)
    run(binary, 'ledger', 'bound-n=500,t=3000',
        *ledger_case([100]*500, [(i % 500, (i+1) % 500, 1) for i in range(3000)]), timeout=180)
    run(binary, 'ledger', 'stress-n=2000,t=3000',
        *ledger_case([100]*2000, [(i % 2000, (i+1) % 2000, 1) for i in range(3000)]), timeout=180)
    run(binary, 'simplify', 'bound-nodes=2999', 'add\n1\n'*1499 + '1\n', 'Lit(1500)\n', timeout=180)
    # Deep irreducible output exercises parsing, traversal and canonical printing.
    run(binary, 'simplify', 'bound-irreducible-nodes=2999', 'add\nx\n'*1499 + 'x\n',
        'Add(X, '*1499 + 'X' + ')'*1499 + '\n', timeout=180)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--interpreter', type=Path, default=ROOT / 'testing' / 'bridger')
    parser.add_argument('--stress', action='store_true')
    args = parser.parse_args()
    correctness(args.interpreter.resolve())
    benchmark(args.interpreter.resolve())
    if args.stress:
        stress(args.interpreter.resolve())
    (ROOT / 'testing' / 'results.json').write_text(json.dumps(RESULTS, indent=2) + '\n')
    print(f'All {len(RESULTS)} cases passed.', flush=True)
