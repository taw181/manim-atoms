"""A tweezer array seen from an angle: each trap a focused beam of light.

Starts on a loaded array seen from above, each trap a spot, and tilts the
view over in perspective. Each spot turns out to be the focus of a beam: a
long thin thread of light, brightest at its focus in the plane of the array,
where its atom sits, and fading out above and below. The beams are drawn
as light, not solids: translucent, so where they cross in the view they add
up, and the array stands as a forest of glowing threads with each atom a
point of light at a focus. The array is then imaged and rearranged into a
defect-free block, in one of two ways:

- by the hologram (TweezerArray3D): the empty traps and the spares go out,
  and every trap left slides at once, with its atom, to a site of the
  block, as when the SLM's hologram is updated;
- by a moving tweezer (TweezerArray3DAOD): the array stays as it is, and a
  brighter tweezer steered by an AOD picks up one atom at a time from
  outside the block and carries it, along the lanes between the traps, to an
  empty site in it; the next sets off before the last has arrived. The
  spares are left where they are.

Both load the same array, so the two can be shown one after the other.
Nothing is to scale: a real trap's waist is a tenth of the spacing, its
Rayleigh range a few micrometres, and a beam does not end. The view is a
projection on a flat scene (core.projection), with perspective, not a 3D
camera.

- TweezerArray3D: a beat() on the top-down array, then after the tilt, the
  image and switching off, and the move.
- TweezerArray3DAOD: the same, with the rings on the block before the
  moves, and the moves.
- TweezerArray3DLoop: the rearranged block turning a quarter turn about the
  optical axis, which brings it back onto itself, so the clip loops.
"""

import numpy as np
from manim import *

from manim_atoms.tweezers.style import *
from manim_atoms.core.primitives import fluoresce, make_glowing_atom
from manim_atoms.core.projection import TiltedView
from manim_atoms.tweezers.physics.rearrangement import (
    load_sites,
    longest_move,
    plan_aod,
    plan_rearrangement,
    square_sites,
)
from manim_atoms.tweezers.tools.beams import glowing_mover, glowing_trap
from manim_atoms.tweezers.tools.tweezer_array import (
    TW_FILL,
    TweezerArray,
    heading,
    next_step,
    step_caption,
)

# --- tilted-array geometry ---------------------------------------------------
# The top-down scenes' 9 x 9 array and 5 x 5 block, at twice their pitch:
# thin glowing beams that add where they cross leave each atom showing at
# its own focus, as hard-edged solids did not. The loading has thirty-four
# atoms, enough for the block with nine to spare, scattered so the block
# needs seventeen of them carried in. The scale fits the array in the frame
# from above, where it is tallest, under the step caption; the view is the
# one the loop starts in, low and turned so each row shows between the
# beams of the row in front, with the eye near enough that the array's far
# edge is visibly shorter than its near one.
T3_ROWS, T3_COLS = 9, 9
T3_TARGET = (5, 5)  # rows and columns of the block wanted
T3_PITCH = 1.0  # between neighbouring traps
T3_SEED = 1  # of the loading shown: scattered, with no row or column full
T3_CENTER = np.array([0.4, -0.3, 0.0])  # of the array
T3_SCALE = 0.62  # scene units per unit of the array's own
T3_ELEVATION = 28 * DEGREES  # of the tilted view
T3_AZIMUTH = 30 * DEGREES
T3_DISTANCE = 18.0  # from the eye to the array's centre, in its own units
T3_ATOM_RADIUS = 0.11  # in the array's units: well inside the gap, clear of the beam
T3_HEADING = np.array([-6.6, 3.6, 0.0])  # the heading's upper left corner
T3_TILT_TIME = 3.0
T3_OFF_TIME = 0.8
T3_RING_TIME = 0.6
T3_TURN_TIME = 10.0  # the loop's quarter turn
T3_SETTLE = 0.6  # the pause before a stop


class TweezerArray3D(Scene):
    """The loaded array tilts from the top-down view into one from an angle,
    each trap a glowing beam through its atom, and is rearranged there by
    updating the hologram: every trap moves at once. One beat() per step."""

    def beat(self):
        """The pause after each step: nothing here, a click on the slide version."""

    def build(self):
        """Lay out the loaded array in a view that starts top-down, unadded."""
        self.sites = square_sites(T3_ROWS, T3_COLS, T3_PITCH)
        self.targets = square_sites(*T3_TARGET, T3_PITCH)
        self.loaded = load_sites(len(self.sites), TW_FILL, np.random.default_rng(T3_SEED))
        self.elevation, self.azimuth = ValueTracker(PI / 2), ValueTracker(0)
        self.view = TiltedView(T3_CENTER, T3_SCALE, self.elevation, self.azimuth,
                               distance=T3_DISTANCE)
        self.array = TweezerArray(self.sites, self.view, draw_trap=glowing_trap,
                                  atom_radius=T3_ATOM_RADIUS, draw_atom=make_glowing_atom,
                                  draw_mover=glowing_mover).load(self.loaded)
        self.array.on.set_value(1)
        self.array.filled.set_value(1)
        self.array.redraw()
        self.title = heading("A tweezer array").move_to(T3_HEADING, aligned_edge=UL)
        self.note = step_caption("from above: each trap a spot", self.title)

    def add_all(self):
        """Put everything on, the trackers first so nothing lags them."""
        self.add(self.elevation, self.azimuth, *self.array.trackers, self.array,
                 self.title, self.note)

    def say(self, text):
        """The animation that swaps the caption for ``text``."""
        self.note, swap = next_step(self.note, text, self.title)
        return swap

    def tilt(self):
        """From the top-down view into the tilted one, and the stop after it."""
        self.play(self.say("from the side: each trap a focused beam"),
                  self.elevation.animate(run_time=T3_TILT_TIME).set_value(T3_ELEVATION),
                  self.azimuth.animate(run_time=T3_TILT_TIME).set_value(T3_AZIMUTH))
        self.wait(T3_SETTLE)
        self.beat()

    def construct(self):
        self.build()
        self.add_all()
        self.wait(T3_SETTLE)
        self.beat()
        self.tilt()
        self.rearrange()

    def rearrange(self):
        """Image the array, switch off what is not wanted, and move the rest."""
        array = self.array
        plan = plan_rearrangement(self.sites, self.loaded, self.targets)
        self.play(self.say("image, then empty and spare traps off"))
        fluoresce(self, array.atoms)
        array.rearrange(plan)
        self.play(array.off.animate.set_value(1), array.ringed.animate.set_value(1),
                  run_time=T3_OFF_TIME)
        self.wait(T3_SETTLE)
        self.beat()

        self.play(self.say("the hologram is updated: every trap moves at once"))
        self.play(array.moved.animate.set_value(1),
                  run_time=longest_move(plan) * T3_SCALE / TWEEZER_SPEED)
        self.play(self.say("a defect-free block"),
                  array.ringed.animate(run_time=0.4).set_value(0))
        self.wait(T3_SETTLE)
        self.beat()


class TweezerArray3DAOD(TweezerArray3D):
    """The same array, tilted the same way, rearranged instead by a moving
    tweezer: the array stays on, and one atom at a time is carried in from
    outside the block along the lanes between the traps. One beat() per
    step."""

    def rearrange(self):
        """Image the array, ring the block, and carry the atoms in."""
        array = self.array
        plan = plan_aod(self.sites, self.loaded, self.targets, T3_PITCH,
                        AOD_SPEED / T3_SCALE, AOD_GRAB_TIME, AOD_STAGGER)
        self.play(self.say("image: which traps hold an atom"))
        fluoresce(self, array.atoms)
        array.rearrange(plan)
        self.play(self.say("the block wanted"),
                  array.ringed.animate(run_time=T3_RING_TIME).set_value(1))
        self.wait(T3_SETTLE)
        self.beat()

        self.play(self.say("a moving tweezer carries each atom in"))
        self.play(array.moved.animate.set_value(1), rate_func=linear,
                  run_time=plan.duration)
        self.play(self.say("a defect-free block"),
                  array.ringed.animate(run_time=0.4).set_value(0))
        self.wait(T3_SETTLE)
        self.beat()


class TweezerArray3DLoop(TweezerArray3D):
    """The rearranged block in the tilted view, turning a quarter turn about
    the optical axis: a square block comes back onto itself, so the clip
    loops."""

    def construct(self):
        self.build()
        array = self.array
        array.rearrange(plan_rearrangement(self.sites, self.loaded, self.targets))
        array.off.set_value(1)
        array.moved.set_value(1)
        self.elevation.set_value(T3_ELEVATION)
        self.azimuth.set_value(T3_AZIMUTH)
        array.redraw()
        self.note = step_caption("a defect-free block", self.title)
        self.add_all()
        self.play(self.azimuth.animate.set_value(T3_AZIMUTH + PI / 2),
                  rate_func=linear, run_time=T3_TURN_TIME)
