#!/usr/bin/env python3
"""Minimum set cover, answered exactly.

Strategy in one paragraph: turn every subset into a Python integer bitmask,
throw away duplicates and subsets contained in a bigger one, then ask a
yes/no question for k = lower bound, lower bound + 1, ... -- "can k subsets
cover everything?" The first yes is the optimum. The yes/no search always
branches on the rarest uncovered element, prunes with a packing bound
(elements no single subset can cover together each need their own subset),
and uses hand-specialised routines for the last two and three picks, where
most of the search tree lives.
"""

import os
import sys

sys.setrecursionlimit(10000)


def minimum_cover(universe_size, subset_masks):
    """Smallest number of subsets covering all elements, or -1."""
    if universe_size == 0:
        return 0
    everything = (1 << universe_size) - 1

    # Normalise: clip to the universe, drop empties and repeats.
    distinct = []
    already = set()
    for mask in subset_masks:
        mask &= everything
        if mask and mask not in already:
            already.add(mask)
            distinct.append(mask)
    covered_by_someone = 0
    for mask in distinct:
        covered_by_someone |= mask
    if covered_by_someone != everything:
        return -1

    # Largest subsets first; a subset inside an earlier (bigger) one can
    # never help, so keep only the maximal ones.
    distinct.sort(key=int.bit_count, reverse=True)
    biggest = distinct[0].bit_count()
    if distinct[-1].bit_count() != biggest:
        maximal = []
        for mask in distinct:
            for kept in maximal:
                if mask & ~kept == 0:
                    break
            else:
                maximal.append(mask)
        distinct = maximal

    # Renumber elements rarest-first. After this, the lowest set bit of any
    # uncovered mask is its hardest element -- branching on it is free.
    frequency = [0] * universe_size
    for mask in distinct:
        rest = mask
        while rest:
            low = rest & -rest
            frequency[low.bit_length() - 1] += 1
            rest ^= low
    order = sorted(range(universe_size), key=lambda e: frequency[e])
    new_index = [0] * universe_size
    for position, element in enumerate(order):
        new_index[element] = position
    renumbered = []
    for mask in distinct:
        rebuilt = 0
        rest = mask
        while rest:
            low = rest & -rest
            rebuilt |= 1 << new_index[low.bit_length() - 1]
            rest ^= low
        renumbered.append(rebuilt)
    subsets = renumbered
    degree = [frequency[order[i]] for i in range(universe_size)]

    # For each element, the subsets containing it, plus the union of those
    # subsets (everything one pick covering that element could also cover).
    containing = [[] for _ in range(universe_size)]
    for mask in subsets:
        rest = mask
        while rest:
            low = rest & -rest
            containing[low.bit_length() - 1].append(mask)
            rest ^= low
    reach = [0] * universe_size
    for element in range(universe_size):
        union = 0
        for mask in containing[element]:
            union |= mask
        reach[element] = union
    # Packing order: elements with the smallest reach first pack tightest.
    packing_order = [
        (1 << e, reach[e])
        for e in sorted(range(universe_size), key=lambda e: reach[e].bit_count())
    ]

    def packing_bound(uncovered, budget):
        """Greedy set of pairwise-incompatible uncovered elements."""
        blocked = 0
        count = 0
        for bit, span in packing_order:
            if uncovered & bit and not blocked & bit:
                count += 1
                if count > budget:
                    return count
                blocked |= span
        return count

    def packing_bound_indexed(uncovered, budget):
        """Same bound, walking uncovered bits in rarest-first order."""
        count = 0
        rest = uncovered
        while rest:
            element = (rest & -rest).bit_length() - 1
            count += 1
            if count > budget:
                return count
            rest &= ~reach[element]
        return count

    lower = -(-universe_size // biggest)
    root_packing = packing_bound(everything, 10 ** 9)
    use_packing = root_packing > lower
    if root_packing > lower:
        lower = root_packing

    def greedy_cover(branch_on_rarest):
        uncovered = everything
        picks = 0
        while uncovered:
            if branch_on_rarest:
                pool = containing[(uncovered & -uncovered).bit_length() - 1]
            else:
                pool = subsets
            best_mask = 0
            best_gain = -1
            for mask in pool:
                gain = (mask & uncovered).bit_count()
                if gain > best_gain:
                    best_gain = gain
                    best_mask = mask
            uncovered &= ~best_mask
            picks += 1
        return picks

    upper = greedy_cover(False)
    alternative = greedy_cover(True)
    if alternative < upper:
        upper = alternative
    if lower >= upper:
        return upper

    def coverable_by_two(uncovered):
        remaining = uncovered.bit_count()
        if remaining > 2 * biggest:
            return False
        if use_packing and packing_bound_indexed(uncovered, 2) > 2:
            return False
        first = (uncovered & -uncovered).bit_length() - 1
        needed_gain = remaining - biggest
        tried = []
        for mask in containing[first]:
            if uncovered & ~mask == 0:
                return True
            gain = mask & uncovered
            if gain.bit_count() < needed_gain:
                continue
            for earlier in tried:
                if gain & ~earlier == 0:
                    break
            else:
                tried.append(gain)
                leftover = uncovered & ~gain
                second = (leftover & -leftover).bit_length() - 1
                for partner in containing[second]:
                    if leftover & ~partner == 0:
                        return True
        return False

    def coverable_by_three(uncovered):
        remaining = uncovered.bit_count()
        if remaining > 3 * biggest:
            return False
        if use_packing and packing_bound_indexed(uncovered, 3) > 3:
            return False
        first = (uncovered & -uncovered).bit_length() - 1
        needed_gain = remaining - 2 * biggest
        tried = []
        for mask in containing[first]:
            gain = mask & uncovered
            if gain.bit_count() < needed_gain:
                continue
            for earlier in tried:
                if gain & ~earlier == 0:
                    break
            else:
                tried.append(gain)
                leftover = uncovered & ~gain
                if not leftover or coverable_by_two(leftover):
                    return True
        return False

    def coverable(uncovered, budget):
        remaining = uncovered.bit_count()
        if remaining > budget * biggest:
            return False
        element = (uncovered & -uncovered).bit_length() - 1
        if degree[element] == 1:
            # Only one subset can cover this element: taking it is forced.
            leftover = uncovered & ~containing[element][0]
            if budget == 4:
                return coverable_by_three(leftover)
            return coverable(leftover, budget - 1)
        if use_packing and packing_bound(uncovered, budget) > budget:
            return False
        needed_gain = remaining - (budget - 1) * biggest
        gains = [mask & uncovered for mask in containing[element]]
        gains.sort(key=int.bit_count, reverse=True)
        branches = []
        for gain in gains:
            if gain.bit_count() < needed_gain:
                break
            for earlier in branches:
                if gain & ~earlier == 0:
                    break
            else:
                branches.append(gain)
        if budget == 4:
            for gain in branches:
                if coverable_by_three(uncovered & ~gain):
                    return True
        else:
            for gain in branches:
                if coverable(uncovered & ~gain, budget - 1):
                    return True
        return False

    budget = lower
    while budget < upper:
        if budget == 1:
            first = (everything & -everything).bit_length() - 1
            possible = any(everything & ~m == 0 for m in containing[first])
        elif budget == 2:
            possible = coverable_by_two(everything)
        elif budget == 3:
            possible = coverable_by_three(everything)
        else:
            possible = coverable(everything, budget)
        if possible:
            return budget
        budget += 1
    return upper


def answer_batch(raw):
    """Parse the whole batch of integers and produce one answer per case."""
    numbers = list(map(int, raw.split()))
    if not numbers:
        return b""
    case_count = numbers[0]
    cursor = 1
    answers = []
    for _ in range(case_count):
        universe_size = numbers[cursor]
        subset_count = numbers[cursor + 1]
        cursor += 2
        masks = []
        for _ in range(subset_count):
            size = numbers[cursor]
            cursor += 1
            mask = 0
            for position in range(cursor, cursor + size):
                mask |= 1 << numbers[position]
            cursor += size
            masks.append(mask)
        answers.append(str(minimum_cover(universe_size, masks)))
    return ("\n".join(answers) + "\n").encode()


def main():
    input_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        names = [name for name in os.listdir(input_dir) if name.endswith(".in")]
    except OSError:
        names = []
    if names:
        name = names[0]
        with open(os.path.join(input_dir, name), "rb") as handle:
            payload = handle.read()
        result = answer_batch(payload)
        try:
            os.makedirs(output_dir, exist_ok=True)
        except OSError:
            pass
        with open(os.path.join(output_dir, name[:-3] + ".out"), "wb") as handle:
            handle.write(result)
    else:
        payload = sys.stdin.buffer.read()
        if payload:
            sys.stdout.buffer.write(answer_batch(payload))


if __name__ == "__main__":
    main()
