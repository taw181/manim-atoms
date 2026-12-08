---
name: tweezer-scenes
description: Build or change a tweezer-array or SLM hologram scene in manim-atoms — an array of optical tweezers loaded, imaged and rearranged (by updating the hologram or by a moving AOD tweezer), seen from above or from an angle in perspective with each trap a glowing focused beam; a phase mask beside the focal plane it makes; gratings, lens phases, Gerchberg-Saxton iteration, Zernike modes and aberration correction; the optical train from an SLM to the atoms; molecules and Rydberg atoms in neighbouring traps and a gate between them, beside their level scheme. Use it whenever the scene is about single atoms or molecules in tweezers or about shaping light with a phase mask. Use it with the base manim-atoms skill.
---

# Tweezer scenes

Read the base `manim-atoms` skill first. Tweezer scenes are of three kinds:
the array (traps, atoms, moves, by the hologram or by a moving tweezer), the light that makes it (masks, focal
planes, the optical train), and what is done with the particles once they
are in place (a gate).

## Conventions

**Tweezer light is far-detuned and takes no transition's colour**: the pale
`TWEEZER_COLOR`. How brightly a trap is drawn is its power. A trap switched
off is not drawn.

**The array is drawn from its trackers.** `TweezerArray` rebuilds itself
every frame. Drive `on`, `filled`, `ringed`, `off` and `moved`; never
`FadeIn`, `FadeOut` or `Transform` it. Take `array.atoms` at the moment you
use it: each redraw makes new ones.

**Top-down and tilted are one array in two views.** The view is a
`TiltedView`; the trap drawing is `spot_trap` or `hourglass_trap`. An
elevation of `PI / 2` is the top-down picture exactly.

**Traps move at `TWEEZER_SPEED`**: a move's `run_time` is
`longest_move(plan) * scale / TWEEZER_SPEED`.

**Every focal plane is computed from the mask beside it.** Paint a
`FocalImage` from `focal_view(mask, amplitude)`; never draw spots by hand.

**Phase is coloured round a wheel** that wraps, so a 2π step shows no
edge. Put a `phase_wheel` on any scene that shows a mask, and clip a
pupil's mask to `round_aperture(HG_N)`, not to the light's amplitude: the
amplitude's edge is a staircase.

**Nothing is to scale**, and each scene's docstring says what is not: the
waist against the spacing, the Rayleigh range, the train's angles, the size
of the aberration.

## Recipes

### 1. An array loaded and rearranged

Worked example: `TweezerRearrangement`.

```python
from manim_atoms.tweezers.style import *
from manim_atoms.core.primitives import fluoresce
from manim_atoms.core.projection import TiltedView
from manim_atoms.tweezers.physics.rearrangement import (
    load_sites, longest_move, plan_rearrangement, square_sites)
from manim_atoms.tweezers.tools.tweezer_array import TweezerArray

sites, targets = square_sites(9, 9, 0.5), square_sites(5, 5, 0.5)
loaded = load_sites(len(sites), 0.5, np.random.default_rng(0))
plan = plan_rearrangement(sites, loaded, targets)      # raises if too few loaded
array = TweezerArray(sites, TiltedView(CENTER, SCALE))
self.add(*array.trackers, array)                       # trackers first
self.play(array.on.animate.set_value(1))
array.load(loaded)
self.play(array.filled.animate.set_value(1))
fluoresce(self, array.atoms)
array.rearrange(plan)
self.play(array.off.animate.set_value(1), array.ringed.animate.set_value(1))
self.play(array.moved.animate.set_value(1),
          run_time=longest_move(plan) * SCALE / TWEEZER_SPEED)
```

An odd block in an odd array sits on the array's own sites. An even block
in an odd array does not, and is still safe: the plan keeps traps at least
pitch/√2 apart whatever the block.

### 2. The same array from an angle, as light

Worked examples: `TweezerArray3D` (rearranged by the hologram) and
`TweezerArray3DAOD` (by a moving tweezer), on the same array.

```python
from manim_atoms.core.primitives import make_glowing_atom
from manim_atoms.tweezers.tools.beams import glowing_mover, glowing_trap

elevation, azimuth = ValueTracker(PI / 2), ValueTracker(0)
view = TiltedView(CENTER, SCALE, elevation, azimuth, distance=18)  # perspective
array = TweezerArray(sites, view, draw_trap=glowing_trap, atom_radius=0.11,
                     draw_atom=make_glowing_atom, draw_mover=glowing_mover)
array.on.set_value(1)                                  # lit from the start
self.add(elevation, azimuth, *array.trackers, array)
self.play(elevation.animate.set_value(28 * DEGREES),
          azimuth.animate.set_value(30 * DEGREES))
```

- **Each beam is light, not a solid**: nested translucent hourglasses,
  each filled with a gradient that is brightest at the focus and fades to
  nothing at `TW_GLOW_REACH` (`beam_brightness`), so beams add where they
  cross. Keep them thin (`TW_GLOW_WAIST`, a sixteenth of the pitch) and
  dim (`TWEEZER_GLOW_OPACITY`): wider or brighter and a 9 x 9 array turns
  to haze. The atoms are `make_glowing_atom`, drawn over all the light.
- **Perspective** is `TiltedView(..., distance=D)`, in the array's own
  units: nearer beams and atoms are drawn larger
  (`view.magnification`). Looking straight down, the plane is drawn
  exactly as without it, so the top-down opening matches the top-down
  scenes.
- **Seen straight down a beam is only its spot**; the body comes up as the
  view tilts.
- **For a few traps seen close** (`MoleculeRydbergGate`), `hourglass_trap`
  draws each beam as a hard-edged solid that hides the ones behind it, with
  `focal_plane` under them. Compare candidates side by side in one still,
  with every trap lit, before choosing.

### 2a. Rearranged by a moving (AOD) tweezer

```python
from manim_atoms.tweezers.physics.rearrangement import plan_aod

plan = plan_aod(sites, loaded, targets, PITCH, AOD_SPEED / SCALE,
                AOD_GRAB_TIME, AOD_STAGGER)           # speed in the array's units
array.rearrange(plan)                                  # the static traps stay on
self.play(array.ringed.animate.set_value(1))
self.play(array.moved.animate.set_value(1), rate_func=linear,
          run_time=plan.duration)                      # moved runs the whole schedule
```

The static traps stay where they are and on: `off` does nothing under an
AodPlan. Each atom outside the block that is wanted is carried by a
moving tweezer (`draw_mover`, `glowing_mover`'s gold) along the lanes
between the traps (`lane_path`, never nearer a site than pitch / 2), and
the spares are left where they are. Moves start shortest first,
`AOD_STAGGER` apart, later where two atoms on the move would come within
pitch / 2. Run `moved` with `rate_func=linear`: it is the schedule's
clock.

### 3. A mask beside the focal plane it makes

Worked example: `PhaseMaskBuildingBlocks`.

```python
from manim_atoms.core.holography import grating_phase, illumination, pupil_grid
from manim_atoms.core.optics import FocalImage, PhaseMask, round_aperture
from manim_atoms.tweezers.tools.holograms import HG_GAMMA, HG_N, focal_view

x, y, rho, _ = pupil_grid(HG_N)
amplitude, aperture = illumination(rho), round_aperture(HG_N)
periods = ValueTracker(0)
phase = lambda: grating_phase(x, y, periods.get_value(), 0)
mask = PhaseMask(phase(), aperture).set(height=4).move_to(LEFT * 3.4)
focal = FocalImage(focal_view(phase(), amplitude), FOCAL_SPOT_COLOR, gamma=HG_GAMMA)
focal.set(height=4).move_to(RIGHT * 3.4)
self.add(periods)
self.play(FadeIn(mask), FadeIn(focal))
mask.add_updater(lambda m: m.paint(phase()))           # after the fade, never before
focal.add_updater(lambda m: m.paint(focal_view(phase(), amplitude)))
self.play(periods.animate.set_value(7))
```

Don't animate a repainting picture's opacity: the repaint wins. Fade it in
first and add its updater after.

### 4. An array's mask, and an aberration

`iterate_hologram(x, y, amplitude, grid_spots(5, 5), steps)` returns the
mask before each step and the trap intensities under it; `uniformity` of
the last is 0.99 by forty steps, from 0.46. A wavefront error is a sum of
`zernike(n, m, rho, theta)` times an rms in radians; its Strehl ratio is
`strehl(error, amplitude)`; what the focal plane shows is
`focal_view(mask + error, amplitude)`. Keep the error near a radian in
all: at three, the Strehl ratio is 0.04 and there is no spot left to
sharpen. Worked examples: `HologramIteration`, `ZernikeCorrection`.

A scene that steps through by hand (`step.set_value(i)` then a `wait`)
must call `self.update_mobjects(0)` after the `set_value`, or the bars and
numbers that read the step stay one behind.

### 5. Light through lenses, side on

`beamlet(half_width, slope, start, lenses, end, axis, opacity)` is the
band between two rays traced through thin lenses (`trace_ray`). Put the
SLM a focal length before the first relay lens and the objective a focal
length after the second, and a tilt at the SLM becomes a shift of the
focus. Worked example: `OpticalTrain`.

### 6. Particles of your own on the traps, and a gate between them

Worked example: `MoleculeRydbergGate`.

`TweezerArray` draws one kind of atom. For anything else (molecules, an
atom that changes state) leave the array unloaded and ride your own
mobjects on its traps, in an updater added after the array:

```python
from manim_atoms.core.primitives import make_molecule, state_mix
from manim_atoms.species.molecule_rydberg import MOLECULE_COLORS, GateLevels
from manim_atoms.tweezers.physics.molecule_gate import (
    GATE_TIME, bloch_vector, gate_populations, gate_state, qubit)
from manim_atoms.tweezers.physics.rearrangement import Plan

array = TweezerArray(sites, view, draw_trap=hourglass_trap)
plan = Plan(kept=np.array([0, 2]), start=sites[[0, 2]], end=ends,
            dropped=np.array([], dtype=int))           # a move written by hand
array.rearrange(plan)                                  # `off` now switches trap 1 alone
molecule = make_molecule(MOLECULE_COLORS[0])

def ride(m):
    state = gate_state(qubit(a1.get_value()), qubit(a2.get_value()), clock.get_value())
    first, atom, second = gate_populations(state)
    color = state_mix(MOLECULE_COLORS, first)
    m.set_fill(color).set_stroke(lighten(color)).move_to(view.point(array.trap_positions()[0]))

self.play(FadeIn(molecule), array.on.animate.set_value(1))
molecule.add_updater(ride)                             # after the fade, never before
self.play(clock.animate.set_value(GATE_TIME), rate_func=linear, run_time=4)
```

The traps the plan keeps move with `moved`; the ones it does not stay put
and go out with `off`, which is how one trap is switched off for a pulse
and back on after it. `GateLevels` is redrawn from the same numbers
(`tune`, `show`, `light`), so the level scheme and the particles cannot
disagree. A population is a disc's area: a tenth of the population is a
dot, which is the point when an excitation is blocked.

A gate's sign shows nothing on a basis state: the atom is excited or it
is not, and the picture ends as it began. Run it on basis states to show
how it works, then on a superposition to show what it does, with each
qubit a `core.bloch.BlochVector` pointed at
`bloch_vector(state, molecule)`: it turns over, or stays, or shrinks to
the centre when the qubits are entangled. `BlochView` has x towards the
viewer, so map the qubit's (x, y, z) to `[-y, x, z]` to put |0> + |1> on
the right, where a flip to |0> - |1> crosses the picture.

A Rydberg atom is `core.primitives.RydbergAtom`: the atom's disc with the
electron's orbit round it, which is as visible as the atom is excited.
Play `atom.excite()`, `atom.relax()` or `atom.flop()` (a Rabi cycle there
and back) for a pulse told by hand, or call `atom.set_excitation(share)`
in an updater when the excitation is computed. Give it an `orbit_radius`
to the scale of the gap to its neighbours (a third of a micrometre for
n = 59), and recolour it through `atom.body`: `atom[0]` is the orbit.

## Before you finish

- At every stop, the caption says what the frame shows.
- Take a frame in the middle of every move, not only at the stops.
- Top-down: neighbouring spots do not merge, and an atom is told apart
  from its spot.
- Tilted: with every trap lit, each beam can be followed from end to end,
  the array does not haze over, and every atom shows. No beam runs off the
  frame mid-tilt.
- AOD: take a frame mid-move; the moving tweezers stand out from the
  static beams.
- A loop's first and last frames are the same picture (`frames.py --final`
  is 0.3 s early: compare with the true last frame, or check the geometry).
- A focal-plane picture and what it is a picture of move the same way.
