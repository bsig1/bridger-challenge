# prereqs.brg

## Solution

This solution uses the imperative style of Bridger: arrays, loops, and mutable
references. It reads the courses, their direct prerequisite relationships, and
the queries, then prints the number of distinct prerequisites for each query.

The course names go into an array, and each course's position becomes its ID.
`course_id` searches that array to turn a name into an ID. Each relationship
takes two lines: the course first, then the course it requires. For example,
`compilers` followed by `pl` means that compilers requires pl.

The graph is stored as an `Array<[Int]>`: an array with a list of direct
prerequisite IDs at each position. For each query, `count_before` runs a
depth-first search. A list acts as the stack, a Boolean array records which
courses have been seen, and a counter tracks how many have been found. A course
is marked when it is pushed, so another path to it cannot add it again. The
queried course is marked at the start so it cannot count toward its own answer.

The visited array matters when courses share prerequisites. If both algorithms
and pl require data structures, data structures still counts only once.

## Alternative

A declarative version could store the input as facts in a `requires` relation
and use rules to derive a `before` relation. In pseudocode:

```text
before(course, prerequisite) if requires(course, prerequisite)
before(course, prerequisite) if requires(course, middle)
                               and before(middle, prerequisite)
```

The first rule covers direct prerequisites, and the second covers indirect
ones. For each query, collect the facts whose first course matches the query
and count them. Bridger relations contain distinct facts, so reaching the same
prerequisite through two paths does not produce two answers.

This states the prerequisite relationship directly and leaves traversal and
duplicate handling to the rule engine. These rules compute prerequisites for
every course. A more selective version could add a relation for the requested
courses and derive only the reachability needed for those queries.

## Comparison

I chose the explicit search because its state is easy to follow: the stack is
what remains to be searched, and `seen` is what has already been counted. The
main correctness detail is marking a course before pushing it. Once that is
right, shared prerequisites do not need any special treatment.

Let n be the number of courses, m the number of direct relationships, and q
the number of queries. Each search takes O(n + m), including creating the
visited array. The whole program also pays for name lookups. Each relationship
needs two linear searches through the names, making setup O(n + nm). The total
is O(n + nm + q(n + m)), with O(n + m) graph storage and O(n) extra working
space per query.

For these measurements, each course requires up to the three courses
immediately before it, giving m = 3n - 6. Each input asks about the last course
three times.

| Courses | Direct relationships | Queries | Steps |
|---:|---:|---:|---:|
| 100 | 294 | 3 | 335,263 |
| 200 | 594 | 3 | 1,270,863 |
| 400 | 1,194 | 3 | 4,942,063 |

Doubling the courses nearly quadruples the count here. With the queries fixed
and m growing with n, that matches the quadratic setup cost of searching for
names. The traversal itself is linear per query.

The relational version has a shorter core and avoids converting names to
array IDs. It also handles duplicate paths without an explicit visited array.
In return, the simple rules may build more results than a few queries need:
there can be O(n²) reachable course pairs even with only O(n) direct edges.
Selective rules could avoid much of that work. I prefer the explicit search
for how directly I can trace it, but these measurements do not establish that
it beats a relational implementation. That would need both programs run on
the same reference engine.

# simplify.brg

## Solution

This solution uses an algebraic data type, recursion, and pattern matching.
`Expr` represents a literal, x, addition, or multiplication. `read_expr` reads
the prefix input recursively. An `add` or `mul` token is followed by two
complete expressions, which become its children.

`simplify_expr` simplifies both children before checking the parent. Its match
arms apply constant folding and the zero and one rules. For example,
`Mul(X, Lit(1))` becomes `X`, and `Add(Lit(2), Lit(3))` becomes `Lit(5)`.
If no rule applies, it rebuilds the node with its simplified children.

One bottom-up pass is enough for these rules. A replacement is either a literal
or a child that has already been simplified. A node that is kept has simplified
children and matches none of the rules at its root. This also explains why
`Add(Add(X, Lit(1)), Lit(2))` stays as it is: combining the constants would
require regrouping, which is outside the given rules.

## Alternative

An imperative version could keep a current expression and repeatedly search
for a place to rewrite it:

```text
current = input expression
while a rewrite is possible:
    walk from the root to the first matching subexpression
    replace that subexpression
    restart the search from the root
print current
```

The search could use a stack to remember its position and rebuild the parents
after a replacement. This follows the instruction to keep applying rules until
none applies, but needs extra bookkeeping to locate and replace a subtree.

## Comparison

The recursive version fits the input's shape. Each constructor has a matching
case, and each arithmetic rule is visible in a small pattern. I can check a
case by assuming its children are already simplified, rather than tracking
where a loop is in the tree.

For N nodes, parsing and simplification take O(N) time, with O(h) recursive
depth for a tree of height h and O(N) space for the expression. The restart
alternative can take O(N²): in a long chain of additions, it can walk nearly
the whole chain to fold the bottom pair, restart, and repeat. An imperative
postorder traversal could also be linear, but would have to manage the
unfinished parents explicitly.

The measured inputs are chains of additions of the literal 1. They are deeply
nested even though the final result is just one literal.

| Expression nodes | Steps |
|---:|---:|
| 499 | 17,206 |
| 999 | 34,456 |
| 1,999 | 68,956 |

The count roughly doubles with the input size, as expected for one pass.
Recursion has a practical limit: a skewed tree needs deep calls, so the
command-line interpreter is appropriate for the large cases. If new rules
could create expressions that needed another pass, the one-pass argument would
need checking again. Repeated rewriting would be easier to adapt to that kind
of change, provided the new rules still terminate.

# scheduler.brg

## Solution

This solution uses an array of remaining work and repeated loops over the job
IDs. Each pass gives every unfinished job one quantum, in its original order.
When a job's remaining work becomes nonpositive, the program prints its ID and
decreases `unfinished`. Later passes skip it.

A pass has the same effect as one round of the queue. Jobs that survive a
round keep their relative order, so visiting them in increasing ID order on
the next pass gives the right turns. The program does not need to move jobs
around to preserve that order.

## Alternative

A functional version could represent the queue as a list of `(job, work)`
pairs and recursively process it:

```text
run([]) = done
run((job, work) :: rest):
    left = work - quantum
    if left <= 0:
        print job
        run(rest)
    else:
        run(rest with (job, left) added at the back)
```

This follows the queue description closely. However, adding to the back with
list concatenation walks the current queue. A better functional queue would
use two lists: one for the front and one for jobs added at the back, reversing
the back list when the front runs out. That gives amortized constant-time
queue operations.

## Comparison

I chose repeated passes because there is less queue code to get right. The
array keeps each job's remaining work in one place, and the unfinished count
makes the stopping condition clear. Checking for positive work also ensures
each job is printed only once.

Let R be the largest number of turns any job needs, or
max ceil(work / quantum). The program scans n entries for each of R rounds,
so it takes O(nR) time and O(n) space. Under the problem's bounds, work is at
most 20 and the quantum is at least 1, so R is at most 20.

For these measurements, every job needs 20 units and the quantum is 1, so all
jobs stay active for all 20 rounds.

| Jobs | Quantum | Work per job | Steps |
|---:|---:|---:|---:|
| 500 | 1 | 20 | 251,211 |
| 1,000 | 1 | 20 | 502,211 |
| 2,000 | 1 | 20 | 1,004,211 |

With the rounds fixed, doubling the jobs roughly doubles the steps. The
tradeoff is that each pass still checks finished jobs. A two-list queue would
process only active jobs, taking O(n + T) time for T actual turns. If work
amounts could be much larger or jobs could arrive while the scheduler was
running, I would favor a real queue. For the small, fixed workload bound,
the array passes are a simpler implementation.

# ledger.brg

## Solution

This solution uses a mutable array indexed by account number. Transfers are
read and applied in order. If the source has enough money, the program
subtracts the amount from it and adds the amount to the destination. Otherwise,
both balances stay the same.

`first_rejected` starts at -1 and changes only when a rejection occurs while
it is still -1. That preserves the first rejection's position while allowing
later transfers to keep processing. At the end, the program prints every
balance and then that position.

Processing in order matters. An incoming transfer can give an account enough
money for a later outgoing transfer, so checking every transfer against the
opening balances would produce the wrong result.

## Alternative

A functional version could represent balances as an immutable list and fold
over the transfers. Its accumulated state would contain the balances and the
first rejection position:

```text
apply((balances, first_rejected), (position, from, to, amount)):
    if balance_at(balances, from) < amount:
        keep balances and record position if this is the first rejection
    else:
        return a rebuilt balance list with from debited and to credited,
        keeping first_rejected
```

Each step returns the state for the next transfer. List traversal finds the
source balance, and a recursive rebuild replaces the two affected entries.
The fold uses the accumulated balances so it respects transfer order.

## Comparison

I chose arrays because the input already supplies integer account IDs. There
is no name conversion or search: an ID directly selects its balance. The
successful-transfer case is a check and two updates, which closely matches
what a transfer does.

For n accounts and t transfers, the program takes O(n + t) time and O(n)
space. Reading and printing balances costs O(n), and each transfer costs
O(1). The list-based fold would take O(n) per transfer in the worst case to
find and rebuild entries, giving O(n + nt) overall.

The measured inputs start every account at 100 and make n transfers of 1
unit, each to the next account, wrapping around at the end.

| Accounts | Transfers | Steps |
|---:|---:|---:|
| 500 | 500 | 28,043 |
| 1,000 | 1,000 | 56,043 |
| 2,000 | 2,000 | 112,043 |

These counts grow linearly as both quantities double. The last two sizes go
beyond the assignment's 500-account bound to make the scaling easier to see.

The functional version would make it easier to retain old balance states for
an audit history, because updates produce new values. The mutable version
would need snapshots or a separate log for that. For a program that only needs
the final balances and first rejection, direct array updates are easier to
read and avoid rebuilding the balance list.

# planner.brg

## Solution

Planner uses the same graph representation and depth-first search as
Prerequisites. The added `credits` array stores each course's credit hours at
its course ID. When the search discovers a new prerequisite, it adds that
course's credits to `hours` instead of adding one to a count.

The visited check stays in the same place. If a prerequisite is reachable
through several paths, its credits are added only once. The queried course
is marked before the search begins, so its own credits are excluded.

## Alternative

A declarative version could use the same `requires` and `before` relations
sketched for Prerequisites, plus a `credit(course, hours)` relation. For each
query, collect the distinct prerequisite courses, find each one's credits,
and sum them. Conceptually:

```text
for every prerequisite where before(queried_course, prerequisite):
    collect (prerequisite, its_credit_hours)
sum the hours in those results
```

The course must stay part of each result until after duplicates are removed.
Two different courses can both be worth 3 credits; collecting only distinct
credit values would count those two courses as just 3 hours instead of 6.

## Comparison

This problem is a useful check on the Prerequisites design. The traversal did
not need to change; only the value accumulated when a course is first found
changed. Keeping course IDs consistent across `names`, `neighbors`, and
`credits` makes that lookup straightforward. It also creates an obligation:
those arrays must all use the same course order.

Using n courses, m relationships, and q queries, the total time is still
O(n + nm + q(n + m)). Reading credits adds O(n) work, and adding a credit
value costs O(1) per discovered course. Storage remains O(n + m), with O(n)
working space per query.

These measurements use the same graph and three repeated queries as the
Prerequisites benchmarks. Credits cycle from 1 through 5 in course order.

| Courses | Direct relationships | Queries | Steps |
|---:|---:|---:|---:|
| 100 | 294 | 3 | 336,872 |
| 200 | 594 | 3 | 1,274,072 |
| 400 | 1,194 | 3 | 4,948,472 |

The counts are slightly higher than Prerequisites and show the same growth.
Reading and summing credits adds little compared with the existing name
searches. The extra steps are 1,609, 3,209, and 6,409, which grow linearly
with the course count.

I prefer the array traversal here because the change from Prerequisites is
small and easy to check. The relational version also adapts naturally: keep
the reachability rules and change how their results are used. It would be a
good fit if the catalogue gained more kinds of relationships or more queries
over course properties. As with Prerequisites, a performance verdict between
the two would require measurements of the relational version.

The language details and problem bounds follow the course's
[challenge chapter](https://www.cs.montana.edu/users/murphy/books/pl-design/challenge/challenge.html).
The distinction between ordinary and relational step counts is described in
[Cost semantics](https://www.cs.montana.edu/users/murphy/books/pl-design/challenge/cost-semantics.html).
