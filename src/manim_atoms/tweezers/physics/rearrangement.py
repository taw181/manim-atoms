"""A tweezer array's numbers: its sites, which of them load, and the moves
that rearrange the loaded ones into a defect-free block.

No manim. square_sites lays the traps out and load_sites says which caught
an atom. Then two ways to rearrange them:

- by the hologram: plan_rearrangement pairs loaded traps with target sites,
  and positions is where every kept trap is a share of the way through the
  move. Every trap moves at once along a straight line, as it does when the
  SLM's hologram is updated.
- by a moving tweezer: plan_aod pairs atoms outside the block with its empty
  sites, routes each along the lanes between the traps, and staggers the
  moves so no two atoms on the move come near; carried is where each atom
  and its moving tweezer are at a given time. The static traps stay put.
"""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import linear_sum_assignment


@dataclass(frozen=True)
class Plan:
    """A rearrangement: the traps kept, where each starts and ends, and the
    loaded traps dropped as surplus. ``kept`` and ``dropped`` index the sites;
    ``start`` and ``end`` are (len(kept), 2), in ``kept``'s order."""

    kept: np.ndarray
    start: np.ndarray
    end: np.ndarray
    dropped: np.ndarray


def square_sites(rows, cols, pitch):
    """The (rows * cols, 2) positions of a square lattice of traps ``pitch``
    apart, centred on the origin, row by row from the top left."""
    xs = (np.arange(cols) - (cols - 1) / 2) * pitch
    ys = ((rows - 1) / 2 - np.arange(rows)) * pitch
    return np.array([[x, y] for y in ys for x in xs], dtype=float)


def load_sites(n, fill, rng):
    """Which of n traps caught an atom, each with probability ``fill``.
    ``rng`` is a numpy Generator, seeded so a scene loads the same way every
    render."""
    return rng.random(n) < fill


def plan_rearrangement(sites, loaded, targets):
    """Pair loaded traps with target sites so the summed squared distance is
    least, and drop the loaded traps left over.

    Least squared distance is what makes moving every trap at once safe: no
    pair of moves could be swapped for a shorter one, so no two traps ever
    coincide on the way, and two that start and end at least a pitch apart
    stay at least pitch / sqrt(2) apart throughout."""
    sites = np.asarray(sites, dtype=float)
    targets = np.asarray(targets, dtype=float)
    loaded = np.flatnonzero(np.asarray(loaded, dtype=bool))
    if len(loaded) < len(targets):
        raise ValueError(f"{len(loaded)} atoms loaded for {len(targets)} target sites")
    cost = ((sites[loaded][:, None, :] - targets[None, :, :]) ** 2).sum(axis=-1)
    rows, cols = linear_sum_assignment(cost)
    kept = loaded[rows]
    return Plan(kept=kept, start=sites[kept], end=targets[cols],
                dropped=np.setdiff1d(loaded, kept))


def positions(plan, share):
    """Every kept trap ``share`` of the way from its start to its end."""
    return (1 - share) * plan.start + share * plan.end


def longest_move(plan):
    """The farthest any kept trap travels: what sets how long the move takes."""
    if len(plan.kept) == 0:
        return 0.0
    return float(np.linalg.norm(plan.end - plan.start, axis=1).max())


@dataclass(frozen=True)
class AodPlan:
    """A rearrangement by a moving (AOD) tweezer over a static array.

    Move k carries the atom at site ``source[k]`` to the empty site
    ``target[k]`` along ``paths[k]`` ((K, 2) waypoints, from one site to the
    other). Its tweezer comes on at ``begin[k]`` seconds, takes ``grab``
    seconds to rise, travels at ``speed``, takes ``grab`` to fall, and is off
    at ``finish[k]``. ``end`` is every site of the block, filled once all
    the moves are done; ``duration`` is when the last move ends."""

    source: np.ndarray
    target: np.ndarray
    paths: tuple
    begin: np.ndarray
    finish: np.ndarray
    grab: float
    speed: float
    end: np.ndarray

    @property
    def duration(self):
        """When the last move ends, in seconds from the first one's start."""
        return float(self.finish.max()) if len(self.finish) else 0.0


def lane_path(start, end, pitch):
    """The way from site ``start`` to site ``end`` through the gaps between
    the traps: half a pitch out into the lane between rows, along it to the
    lane between columns beside ``end``, along that, and half a pitch in.
    Every point but the ends is at least pitch / 2 from every site."""
    (x0, y0), (x1, y1) = start, end
    step_y = pitch / 2 if y1 > y0 else -pitch / 2
    lane_y = y0 + step_y
    lane_x = x1 + pitch / 2 if np.isclose(x1, x0) else x1 - np.sign(x1 - x0) * pitch / 2
    corners = [(x0, y0), (x0, lane_y), (lane_x, lane_y), (lane_x, y1), (x1, y1)]
    path = [corners[0]]
    for c in corners[1:]:
        if not np.allclose(c, path[-1]):
            path.append(c)
    return np.array(path, dtype=float)


def _along(path, share):
    """The point ``share`` (0 to 1) of the way along ``path`` by length."""
    lengths = np.linalg.norm(np.diff(path, axis=0), axis=1)
    run = share * lengths.sum()
    for a, b, length in zip(path[:-1], path[1:], lengths):
        if run <= length:
            return a + (b - a) * (run / length if length else 0)
        run -= length
    return path[-1].copy()


def _carried_one(path, begin, grab, travel, t):
    """(position, power) of one move's atom and tweezer at time t."""
    if t <= begin:
        return path[0].copy(), 0.0
    if t < begin + grab:
        return path[0].copy(), (t - begin) / grab
    u = (t - begin - grab) / travel if travel > 0 else 1.0
    if u < 1:
        return _along(path, u * u * (3 - 2 * u)), 1.0
    down = (t - begin - grab - travel) / grab
    return path[-1].copy(), max(0.0, 1 - down)


def carried(plan, t):
    """Where each move's atom is at time ``t`` (seconds from the first move's
    start), (n, 2), and how bright its moving tweezer is, (n,): 0 before the
    move and after it, rising and falling over ``grab`` at either end. Before
    its move an atom sits at its source; after it, at its target."""
    out = [_carried_one(path, b, plan.grab, f - b - 2 * plan.grab, t)
           for path, b, f in zip(plan.paths, plan.begin, plan.finish)]
    if not out:
        return np.zeros((0, 2)), np.zeros(0)
    return np.array([p for p, _ in out]), np.array([w for _, w in out])


def plan_aod(sites, loaded, targets, pitch, speed, grab, stagger, step=0.01):
    """Fill every empty site of the block at ``targets`` with atoms carried
    in from outside it by a moving tweezer, one move per atom.

    Atoms already in the block stay. The rest are paired with the empty
    sites so that the summed length of the lane paths is least, and the
    leftovers stay where they are. Moves go shortest first, each starting
    ``stagger`` seconds after the one before, or later if it would otherwise
    come within pitch / 2 of an atom already on the move (checked every
    ``step`` seconds)."""
    sites = np.asarray(sites, dtype=float)
    targets = np.asarray(targets, dtype=float)
    loaded = np.asarray(loaded, dtype=bool)
    if loaded.sum() < len(targets):
        raise ValueError(f"{loaded.sum()} atoms loaded for {len(targets)} target sites")
    block = np.array([int(np.argmin(np.linalg.norm(sites - t, axis=1))) for t in targets])
    empty = block[~loaded[block]]
    outside = np.setdiff1d(np.flatnonzero(loaded), block)
    paths = {(a, b): lane_path(sites[a], sites[b], pitch) for a in outside for b in empty}
    length = lambda p: float(np.abs(np.diff(p, axis=0)).sum())
    cost = np.array([[length(paths[a, b]) for b in empty] for a in outside]).reshape(
        len(outside), len(empty))
    rows, cols = linear_sum_assignment(cost)
    moves = sorted(zip(outside[rows], empty[cols]), key=lambda m: length(paths[m]))

    source, target, routes, begin, finish = [], [], [], [], []
    for a, b in moves:
        path = paths[a, b]
        travel = length(path) / speed
        start = begin[-1] + stagger if begin else 0.0
        while True:
            span = np.arange(start, start + travel + 2 * grab + step, step)
            mine = np.array([_carried_one(path, start, grab, travel, t)[0] for t in span])
            near = False
            for p, b0, f0 in zip(routes, begin, finish):
                theirs = np.array([_carried_one(p, b0, grab, f0 - b0 - 2 * grab, t)[0]
                                   for t in span])
                live = (span > b0) & (span < f0)
                if live.any() and np.linalg.norm(mine[live] - theirs[live], axis=1).min() \
                        < pitch / 2 - 1e-9:
                    near = True
                    break
            if not near:
                break
            start += step * 5
        source.append(a)
        target.append(b)
        routes.append(path)
        begin.append(start)
        finish.append(start + travel + 2 * grab)
    return AodPlan(source=np.array(source, dtype=int), target=np.array(target, dtype=int),
                   paths=tuple(routes), begin=np.array(begin), finish=np.array(finish),
                   grab=grab, speed=speed, end=targets)
