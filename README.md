# Exact Cover, Answered Exactly

[![make.fun competition](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918.svg)](https://make.fun/c/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![rank](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/didinska21/exact-cover-0612b/rank.svg)](https://make.fun/c/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
[![reward](https://make.fun/badge/u-luna-dev-exact-set-cover-benchmark-python-1efc1918/didinska21/exact-cover-0612b/reward.svg)](https://make.fun/c/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)

A single-file Python program that finds the true minimum set cover — the
fewest subsets whose union is the whole universe — or reports `-1` when some
element belongs to no subset at all. It is entered in two make.fun
competitions running the same task: the
[Exact Set Cover Benchmark (Python)](https://make.fun/c/u-luna-dev-exact-set-cover-benchmark-python-1efc1918)
and [Set Cover Blitz](https://make.fun/c/u-bryanphan-set-cover-blitz-minimum-subsets-in-least-bce0e499).

## How it runs

The grader drops one `<id>.in` file into the input directory; the program
writes `<id>.out` with one answer per test case, in order. Directory
locations come from the `MAKEFUN_INPUT_DIR` and `MAKEFUN_OUTPUT_DIR`
environment variables when set, and default to `/input` and `/output`.
With no input file present it falls back to reading the batch from standard
input and writing answers to standard output, which is handy for local runs:

```sh
python3 main.py < batch.in
```

## How it solves

Everything is a bitmask: each subset becomes one Python integer, so union,
difference, and population count are single machine-level operations.

1. **Clean up.** Clip subsets to the universe, drop empties and duplicates,
   and discard any subset contained in a larger one — it can never be part
   of a strictly better cover. If some element is in no subset, the answer
   is `-1` immediately.
2. **Renumber rarest-first.** Elements are relabelled by how few subsets
   contain them, so the lowest set bit of any uncovered mask is always its
   hardest element. Branching on it costs nothing to find.
3. **Bracket the answer.** A packing bound (elements no single subset can
   cover together each force a distinct pick) and the size bound give a
   lower bound; two greedy passes give an upper bound. When they meet, the
   search never runs.
4. **Ask yes/no questions.** For k from the lower bound upward: can k
   subsets cover everything? The first yes is the optimum. The search
   branches only on subsets containing the rarest uncovered element, skips
   gains dominated by an earlier branch, takes forced picks when an element
   has exactly one covering subset, and prunes whenever the packing bound
   exceeds the remaining budget.
5. **Specialise the endgame.** The last two and three picks get dedicated
   routines with their own packing prune, because that is where most of the
   search tree lives.

Input format: the first integer is the number of cases; each case gives the
universe size and subset count, then each subset as its size followed by its
elements. Output is one integer per case — the minimum cover size, or `-1`.

## License

MIT — see [LICENSE](LICENSE).
