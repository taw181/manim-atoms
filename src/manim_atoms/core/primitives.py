"""Atoms, laser pulses and the recoil they hand over: the atom-interferometry
building blocks every other scene is drawn with.

- mobjects: make_atom (make_glowing_atom where it sits among beams),
  make_molecule, make_cloud, make_laser_pulse,
  make_guide, and the recoil arrow momentum_arrow (brought on by grow) and
  the k marker make_k_arrow;
- RydbergAtom: an atom with its Rydberg electron's orbit round it, which
  fades in and out as the atom is excited;
- states: state_colors recolours an atom, state_mix is the colour of one
  shared among states, state_label and arm_ket write its ket in the state's
  colour;
- pulses: absorb and emit, played on an atom; both drive it from below, with
  the packet climbing along +y;
- motion: draw_legs flies atoms along straight legs at V, drawing the
  trajectory as it goes (core.spacetime.draw_wavy_legs for bowed ones);
- readout: fluoresce, or fluorescence to play alongside something else.
"""

import numpy as np
from manim import *

from manim_atoms.style import *


def make_atom(color=ATOM_COLOR, radius=ATOM_RADIUS, opacity=1.0):
    """An atom drawn as a flat filled disc.

    A VGroup of one rather than a bare Circle, because every scene reaches for
    atom[0] to recolour the body when the internal state changes.
    """
    body = Circle(
        radius=radius,
        fill_color=color,
        fill_opacity=opacity,
        stroke_color=lighten(color),
        stroke_width=ATOM_STROKE_WIDTH,
    )
    return VGroup(body)


def make_glowing_atom(color=ATOM_COLOR, radius=ATOM_RADIUS, opacity=1.0):
    """An atom drawn as a point of light: make_atom's disc, a halo round it
    fading out in nested layers, and a near-white core.

    For an atom seen among glowing beams on the dark ground, where a flat
    disc looks pasted on. ``atom[0]`` is the disc, as in make_atom, so it
    recolours the same way; the halo and core keep the colour it was made in.
    """
    atom = make_atom(color, radius, opacity)
    halo_radius = radius * GLOW_HALO_RATIO
    halo = VGroup(*[
        Circle(radius=halo_radius * (1 - k / GLOW_HALO_LAYERS) + radius * k / GLOW_HALO_LAYERS,
               stroke_width=0, fill_color=color,
               fill_opacity=opacity * GLOW_HALO_OPACITY / GLOW_HALO_LAYERS)
        for k in range(GLOW_HALO_LAYERS)
    ])
    core = Circle(radius=radius * GLOW_CORE_RATIO, stroke_width=0,
                  fill_color=lighten(color, GLOW_CORE_LIGHTEN), fill_opacity=opacity)
    atom.add(halo, core)
    return atom


def make_molecule(color, radius=ATOM_RADIUS, opacity=1.0):
    """A diatomic molecule drawn as two unlike atoms bound together: a disc
    of ``radius`` and a smaller one overlapping it, both in ``color``,
    centred on the pair. Recolour it through both of its pieces."""
    small = radius * MOLECULE_ATOM_RATIO
    bond = radius * MOLECULE_BOND * (RIGHT * np.cos(MOLECULE_TILT) + UP * np.sin(MOLECULE_TILT))
    style = dict(fill_color=color, fill_opacity=opacity, stroke_color=lighten(color),
                 stroke_width=ATOM_STROKE_WIDTH)
    return VGroup(Circle(radius=radius, **style),
                  Circle(radius=small, **style).shift(bond)).move_to(ORIGIN)


class RydbergAtom(VGroup):
    """An atom that can be excited to a Rydberg state: the house disc
    (``body``) and, round it, the Rydberg electron's orbit (``orbit``), a
    disc of ``orbit_radius`` with a ring at its edge, as visible as the atom
    is excited.

    ``excitation`` runs from 0, the ground state, where the orbit is not
    drawn and the body is ``color``, to 1, where the orbit is all there and
    the body is ``rydberg_color``. excite(), relax() and flop() are the
    animations between the two; set_excitation() sets it outright, for a
    scene that draws the atom from numbers every frame.

    The orbit is drawn under the body, so it is the group's first piece:
    recolour the atom through ``body``, not ``atom[0]``. Not to scale: a
    real orbit is thousands of times the size of the ground-state atom.
    """

    def __init__(self, radius=ATOM_RADIUS, orbit_radius=RYDBERG_ORBIT_RADIUS,
                 color=ATOM_COLOR, rydberg_color=RYDBERG_COLOR, excitation=0.0, **kwargs):
        super().__init__(**kwargs)
        self.ground_color, self.rydberg_color = color, rydberg_color
        self.orbit = Circle(radius=orbit_radius,
                            stroke_width=RYDBERG_ORBIT_EDGE_STYLE["stroke_width"])
        self.body = make_atom(color, radius)[0]
        self.add(self.orbit, self.body)
        self.set_excitation(excitation)

    def set_excitation(self, share, rydberg_color=None):
        """Draw the atom ``share`` of the way to the Rydberg state (0 to 1),
        which is in ``rydberg_color`` from now on if that is given."""
        if rydberg_color is not None:
            self.rydberg_color = rydberg_color
        self.excitation = share = float(np.clip(share, 0, 1))
        color = state_mix((self.ground_color, self.rydberg_color), (1 - share, share))
        self.body.set_fill(color).set_stroke(lighten(color))
        self.orbit.set_fill(self.rydberg_color, opacity=RYDBERG_ORBIT_FILL * share)
        self.orbit.set_stroke(lighten(self.rydberg_color),
                              opacity=RYDBERG_ORBIT_EDGE_STYLE["stroke_opacity"] * share)
        return self

    def excite(self, to=1.0, **kwargs):
        """The animation taking the excitation from where it is to ``to``:
        the orbit fading in as the body changes colour."""
        start = []

        def step(atom, alpha):
            if not start:  # where it is when the animation begins, not when it was made
                start.append(atom.excitation)
            atom.set_excitation(interpolate(start[0], to, alpha))

        return UpdateFromAlphaFunc(self, step, **kwargs)

    def relax(self, **kwargs):
        """The animation taking the atom back to the ground state: the
        orbit fading out."""
        return self.excite(0.0, **kwargs)

    def flop(self, cycles=1, **kwargs):
        """The animation of a Rabi flop from the ground state: the
        excitation goes as sin^2, to the Rydberg state and back ``cycles``
        times (a half is a pi pulse, and leaves it there). Played evenly
        unless given a rate_func, since the sin^2 is the easing."""
        kwargs.setdefault("rate_func", linear)
        return UpdateFromAlphaFunc(
            self, lambda atom, alpha: atom.set_excitation(np.sin(PI * cycles * alpha) ** 2),
            **kwargs)


def make_cloud(center, color, n=CARTOON_CLOUD_N, radius=CARTOON_CLOUD_RADIUS, seed=0):
    """A still cartoon of an atom cloud: dots in a round Gaussian heap,
    pulled in to ``radius`` so the cloud has an edge."""
    rng = np.random.default_rng(seed)
    xy = rng.normal(scale=radius / 2.2, size=(n, 2))
    norms = np.linalg.norm(xy, axis=1, keepdims=True)
    xy *= np.minimum(1, radius / np.maximum(norms, 1e-9))
    center = np.array(center, dtype=float)
    return VGroup(*[
        Dot(center + [x, y, 0], radius=CARTOON_CLOUD_DOT_RADIUS, color=color, stroke_width=0)
        for x, y in xy
    ])


def make_laser_pulse(x, y, length=PULSE_LENGTH, n_cycles=PULSE_CYCLES):
    """A Gaussian-enveloped sine wavepacket propagating along +y, centred on (x, y)."""
    sigma = length / 5.0
    k = 2 * PI * n_cycles / length

    packet = FunctionGraph(
        lambda t: PULSE_AMPLITUDE * np.sin(k * t) * np.exp(-((t / sigma) ** 2)),
        x_range=[-length / 2, length / 2, 0.01],
        color=LASER_COLOR,
        stroke_width=PULSE_STROKE_WIDTH,
    )
    packet.rotate(90 * DEGREES).move_to([x, y, 0])
    packet.set_stroke(opacity=PULSE_TAPER)
    return packet


def momentum_arrow(origin, direction, tex, label_dir=LEFT, length=1.1):
    """A recoil arrow with its label, e.g. the hbar k an atom gains from a pulse."""
    arrow = Arrow(origin, origin + direction * length, **RECOIL_ARROW_STYLE)
    label = MathTex(tex, font_size=FONT_ANNOTATION, color=LASER_COLOR).next_to(
        arrow, label_dir, buff=0.15
    )
    return VGroup(arrow, label)


def grow(annotation):
    """Animations that bring a momentum_arrow on screen."""
    return [GrowArrow(annotation[0]), FadeIn(annotation[1])]


def make_k_arrow(x, y):
    """The little vertical k-vector marker that sits beside a beam."""
    arrow = Arrow(ORIGIN, UP * 0.7, **K_ARROW_STYLE)
    label = MathTex(r"\vec{k}", font_size=FONT_K, color=LASER_COLOR)
    return VGroup(arrow, label.next_to(arrow, RIGHT, buff=0.12)).move_to([x, y, 0])


def make_guide(start, end):
    """A dashed construction line, e.g. the trajectory an atom arrives along."""
    return DashedLine(start, end, **GUIDE_STYLE)


def absorb(scene, x, atom, extras=(), fade=()):
    """A wavepacket rises from below and is absorbed: |g, p> -> |e, p + hbar k>.

    The packet collapses into the atom rather than simply fading, so absorption
    is visibly a different event from the stimulated emission at the mirror.
    """
    y0 = -config.frame_y_radius - 0.6
    pulse = make_laser_pulse(x, y0)
    scene.add(pulse)

    rise = atom.get_center()[1] - y0
    scene.play(
        pulse.animate.shift(UP * rise),
        *[FadeIn(m) for m in extras],
        rate_func=linear,
        run_time=rise / PULSE_SPEED,
    )
    scene.play(
        Flash(atom, **FLASH_STYLE),
        pulse.animate.scale(0.02).move_to(atom.get_center()).set_stroke(opacity=0),
        *[FadeOut(m) for m in fade],
        run_time=0.4,
    )
    scene.remove(pulse)


def emit(scene, x, atom, extras=()):
    """Stimulated emission: one photon arrives and two leave.

    Both leave in the mode of the driving field, so the pair climbs together
    and the atom recoils the other way, by -hbar k.
    """
    y0 = -config.frame_y_radius - 0.6
    incoming = make_laser_pulse(x, y0)
    scene.add(incoming)

    rise = atom.get_center()[1] - y0
    scene.play(
        incoming.animate.shift(UP * rise),
        *[FadeIn(m) for m in extras],
        rate_func=linear,
        run_time=rise / PULSE_SPEED,
    )

    y = atom.get_center()[1] + 1.15
    pair = VGroup(*[make_laser_pulse(x + dx, y) for dx in (-0.22, 0.22)])
    scene.play(
        Flash(atom, **FLASH_STYLE),
        FadeOut(incoming, scale=0.3),
        FadeIn(pair, shift=UP * 0.25),
        run_time=0.5,
    )

    climb = config.frame_y_radius + 1.4 - y
    scene.play(
        pair.animate.shift(UP * climb),
        rate_func=linear,
        run_time=climb / PULSE_SPEED,
    )
    scene.remove(pair)


def draw_legs(scene, legs, fade=(), extra=()):
    """Move atoms along straight legs, drawing each trajectory in step.

    Every leg shares the same horizontal extent, so they all take the same
    run_time at speed V -- that is what keeps the kicked arms at 45 degrees.
    A Line created in step is used rather than a TracedPath because a
    TracedPath collapses once the point it follows stops moving.

    `extra` is for anything that has to advance over exactly the same stretch
    of flight, such as the phase an excited arm is accumulating as it goes.
    """
    anims = []
    for atom, start, end, color in legs:
        anims.append(atom.animate.move_to(end))
        anims.append(Create(Line(start, end, color=color, **TRAJECTORY_STYLE)))
    dx = abs(legs[0][2][0] - legs[0][1][0])
    scene.play(
        *anims,
        *extra,
        *[FadeOut(m) for m in fade],
        rate_func=linear,
        run_time=dx / V,
    )


def state_colors(atom, color):
    """Recolour an atom's body to match a new internal state, keeping the highlight."""
    return atom[0].animate.set_fill(color).set_stroke(lighten(color))


def state_mix(colors, populations):
    """The colour of an atom shared among several states: ``colors`` mixed
    in the proportions ``populations``."""
    weights = np.clip(np.asarray(populations, dtype=float), 0, None)
    rgb = weights @ np.array([color_to_rgb(c) for c in colors]) / weights.sum()
    return ManimColor.from_rgb(rgb)


def state_label(tex, color, font_size=FONT_STATE):
    """A ket or other state name as MathTex, in the lightened shade of its state's colour."""
    return MathTex(tex, font_size=font_size, color=lighten(color))


def arm_ket(excited, phase=None, font_size=FONT_LEGEND, stacked=False):
    """The state an arm is in: |g, p> or |e, p + hbar k>, in that state's colour.

    `phase` is the Tex of the phase the arm has picked up, written in front
    as e^{i(phase)} -- or over the ket, if `stacked`, where a leg has no room
    beside it for the whole line.
    """
    color = KICKED_COLOR if excited else ATOM_COLOR
    ket = r"|e,\, p + \hbar k\rangle" if excited else r"|g,\, p\rangle"
    if phase is None:
        return state_label(ket, color, font_size)
    factor = rf"e^{{i({phase})}}"
    if stacked:
        return VGroup(state_label(factor, color, font_size),
                      state_label(ket, color, font_size)).arrange(DOWN, buff=0.1)
    return state_label(rf"{factor}\,{ket}", color, font_size)


def fluorescence(atoms):
    """What fluoresce plays, unplayed: (halos, the animations lighting them).

    For a scene that has to play them alongside something else -- lab time
    running on, in a continuous one.
    """
    halos = VGroup(*[
        Circle(radius=atom.width * 0.85, stroke_width=0, fill_color=IMAGING_COLOR,
               fill_opacity=FLUORESCENCE_HALO_OPACITY).move_to(atom)
        for atom in atoms
    ])
    return halos, [
        *[FadeIn(h, scale=0.5) for h in halos],
        *[Flash(a, **FLUORESCENCE_FLASH) for a in atoms],
    ]


def fluoresce(scene, atoms, fade=(), run_time=0.8):
    """Atoms caught by an imaging pulse light up in its blue.

    The halo is the scattered light, and goes out again; the atoms stay.
    `fade` goes out with the halo: the pulse that did the imaging, say.
    """
    halos, light = fluorescence(atoms)
    scene.play(*light, run_time=run_time)
    scene.play(*[FadeOut(m) for m in (*halos, *fade)], run_time=0.5)


def recoil(state, from_below):
    """(velocity change in recoils, new state) for an arm in ``state`` ("g" or
    "e") hit by a pulse travelling up (``from_below``) or down: a |g> arm
    absorbs, moving with the photon; an |e> arm is stimulated to emit into
    the pulse, recoiling against it."""
    direction = 1 if from_below else -1
    if state == "g":
        return direction, "e"
    return -direction, "g"


def state_legend():
    """The key to the two states: an atom in each colour beside |g, p> and
    |e, p + hbar k>, one above the other."""
    rows = VGroup()
    for color, tex in (
        (ATOM_COLOR, r"|g,\,p\rangle"),
        (KICKED_COLOR, r"|e,\,p + \hbar k\rangle"),
    ):
        rows.add(
            VGroup(
                make_atom(color, radius=LEGEND_ATOM_RADIUS),
                state_label(tex, color, FONT_LEGEND),
            ).arrange(RIGHT, buff=0.22)
        )
    return rows.arrange(DOWN, buff=0.28, aligned_edge=LEFT)
