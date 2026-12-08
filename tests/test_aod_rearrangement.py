"""Rearranging by a moving (AOD) tweezer, against what it demands: every
empty site of the block filled by one atom from outside it, each carried
along the lanes between the traps, never past an occupied trap, and never
near another atom on the move. Pure numbers: nothing here renders."""

import numpy as np
import pytest

from manim_atoms.tweezers.physics.rearrangement import (
    carried, load_sites, plan_aod, square_sites,
)

PITCH = 1.0
SITES = square_sites(9, 9, PITCH)
TARGETS = square_sites(5, 5, PITCH)
SPEED, GRAB, STAGGER = 3.0, 0.2, 0.3


def loaded_for(seed, fill=0.5):
    return load_sites(len(SITES), fill, np.random.default_rng(seed))


def plan_for(seed):
    return plan_aod(SITES, loaded_for(seed), TARGETS, PITCH, SPEED, GRAB, STAGGER)


def site_index(point):
    return int(np.argmin(np.linalg.norm(SITES - point, axis=1)))


def in_block(i):
    return np.min(np.linalg.norm(TARGETS - SITES[i], axis=1)) < 1e-9


SEEDS = [s for s in range(30) if loaded_for(s).sum() >= len(TARGETS)]


@pytest.mark.parametrize("seed", SEEDS)
def test_every_empty_block_site_gets_one_atom_from_outside(seed):
    loaded, plan = loaded_for(seed), plan_for(seed)
    empty = {site_index(t) for t in TARGETS if not loaded[site_index(t)]}
    assert set(plan.target.tolist()) == empty and len(plan.target) == len(empty)
    assert len(set(plan.source.tolist())) == len(plan.source)
    assert all(loaded[i] and not in_block(i) for i in plan.source)


@pytest.mark.parametrize("seed", SEEDS)
def test_paths_run_along_the_lanes_between_the_traps(seed):
    plan = plan_for(seed)
    for src, dst, path in zip(plan.source, plan.target, plan.paths):
        assert np.allclose(path[0], SITES[src]) and np.allclose(path[-1], SITES[dst])
        steps = np.diff(path, axis=0)
        assert np.all(np.min(np.abs(steps), axis=1) < 1e-9)  # along x or along y
        fine = np.concatenate([np.linspace(a, b, 40) for a, b in zip(path[:-1], path[1:])])
        others = np.delete(SITES, [src, dst], axis=0)
        gaps = np.linalg.norm(fine[:, None, :] - others[None, :, :], axis=-1)
        assert gaps.min() >= PITCH / 2 - 1e-9


@pytest.mark.parametrize("seed", SEEDS)
def test_atoms_on_the_move_never_come_near_one_another(seed):
    plan = plan_for(seed)
    for t in np.arange(0, plan.duration, 0.01):
        xy, power = carried(plan, t)
        moving = xy[power > 0]
        if len(moving) > 1:
            gaps = np.linalg.norm(moving[:, None] - moving[None, :], axis=-1)
            assert gaps[np.triu_indices(len(moving), 1)].min() >= PITCH / 2 - 1e-9


def test_the_tweezer_is_on_only_while_it_holds_its_atom():
    plan = plan_for(SEEDS[0])
    first = 0
    xy, power = carried(plan, plan.begin[first] - 1e-3)
    assert power[first] == 0 and np.allclose(xy[first], plan.paths[first][0])
    xy, power = carried(plan, plan.begin[first] + GRAB + 1e-3)
    assert power[first] == pytest.approx(1)
    xy, power = carried(plan, plan.finish[first] + 1e-3)
    assert power[first] == 0 and np.allclose(xy[first], plan.paths[first][-1])
    assert plan.duration == pytest.approx(plan.finish.max())


def test_a_move_takes_its_length_at_the_speed_plus_the_grab_and_release():
    plan = plan_for(SEEDS[0])
    lengths = [np.abs(np.diff(p, axis=0)).sum() for p in plan.paths]
    assert np.allclose(plan.finish - plan.begin, np.array(lengths) / SPEED + 2 * GRAB)


def test_too_few_atoms_is_refused():
    with pytest.raises(ValueError):
        plan_aod(SITES, np.zeros(len(SITES), bool), TARGETS, PITCH, SPEED, GRAB, STAGGER)
