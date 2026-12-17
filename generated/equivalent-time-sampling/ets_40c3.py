"""
Equivalent-time sampling, illustrated with the "40C3" glyph trace.

A repetitive signal scrolls across a rolling timebase. Sampling it once per
cycle, every T + Δ, lands each sample Δ further into the waveform. Compressing
the time axis by Δ / (T + Δ) then lines the sparse samples up into the
original waveform at its original scale.

Four scenes, one per stage, rendered to separate files that join seamlessly:

    Stage1_SingleSignal     one "40C3" burst scrolls by
    Stage2_Repeating        the signal repeats with period T
    Stage3_Sampling         one sample per cycle; the dots ride along
    Stage4_EquivalentTime   the t axis compresses until the dots rebuild "40C3"

Everything on screen is a function of a single animation clock, `tau` (seconds).
Each scene renders the frames tau = start + k / FPS for its stage, so the next
stage begins exactly one frame after the previous one ends.

Render:
    manim -r 1920,1080 --fps 30 ets_40c3.py \
        Stage1_SingleSignal Stage2_Repeating Stage3_Sampling Stage4_EquivalentTime

Input: 40C3_bitter_black.json next to this file, holding one period of the
trace (`max_y`, `min_y` per pixel column: the positive and negative traces, 1 em padding included) and
`gap_level`, the idle level.
"""
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from manim import UL, Line, Scene, Text, ValueTracker, VGroup, VMobject, config, linear

# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------
FPS = 30
config.pixel_width, config.pixel_height, config.frame_rate = 1920, 1080, FPS
config.background_color = "#0d1117"

POSITIVE_COLOR = "#e4572e"  # upper trace: top edge of the glyphs
NEGATIVE_COLOR = "#2e86ab"  # lower trace: bottom edge of the glyphs
SAMPLE_COLOR = "#f2c14e"    # sample markers
GRID_COLOR = "#21262d"
LABEL_COLOR = "#c9d1d9"
TICK_LABEL_COLOR = "#6e7681"


# ---------------------------------------------------------------------------
# Signal: time t is measured in periods T
# ---------------------------------------------------------------------------
_data = json.loads(Path(__file__).with_name("40C3_bitter_black.json").read_text())
POSITIVE = np.asarray(_data["max_y"], float)
NEGATIVE = np.asarray(_data["min_y"], float)
IDLE = float(_data["gap_level"])
PX_PER_PERIOD = len(POSITIVE)
_inked = np.flatnonzero((POSITIVE != IDLE) | (NEGATIVE != IDLE))
TEXT_WIDTH_PX = _inked[-1] - _inked[0] + 1      # "40C3" itself, without padding
TEXT_START_PHASE = _inked[0] / PX_PER_PERIOD    # where the "4" begins within a period

TEXT_WIDTH_NS = 10.0                            # physical width of one "40C3"
PERIOD_NS = TEXT_WIDTH_NS * PX_PER_PERIOD / TEXT_WIDTH_PX

# Signal on/off times are whole periods, so every copy starts at its beginning.
BURST = (1.0, 2.0)          # the single "40C3" of stage 1
SERIES_START = 5.0          # repeating signal from here on


def signal(t):
    """Upper and lower trace (glyph px) at times t; idle level when off."""
    t = np.asarray(t, float)
    column = np.minimum((np.mod(t, 1.0) * PX_PER_PERIOD).astype(int), PX_PER_PERIOD - 1)
    on = ((t >= BURST[0]) & (t < BURST[1])) | (t >= SERIES_START)
    return np.where(on, POSITIVE[column], IDLE), np.where(on, NEGATIVE[column], IDLE)


# ---------------------------------------------------------------------------
# Geometry: ~5 "40C3" text widths across the frame, 1:1 aspect with the glyphs
# ---------------------------------------------------------------------------
TEXT_WIDTHS_ON_SCREEN = 5
SCREEN_W = config.frame_width
X_NOW = SCREEN_W / 2                          # newest data enters at the right edge
UNITS_PER_PX = SCREEN_W / (TEXT_WIDTHS_ON_SCREEN * TEXT_WIDTH_PX)
UNITS_PER_PERIOD = UNITS_PER_PX * PX_PER_PERIOD
Y_CENTER_PX = 0.5 * (POSITIVE.max() + NEGATIVE.min())
TEXT_HEIGHT_PX = POSITIVE.max() - NEGATIVE.min()
TRACE_SEPARATION_PX = 0.1 * TEXT_HEIGHT_PX       # positive drawn half above, negative half below
POSITIVE_SHIFT_PX = +TRACE_SEPARATION_PX / 2
NEGATIVE_SHIFT_PX = -TRACE_SEPARATION_PX / 2


def to_y(px):
    return (np.asarray(px, float) - Y_CENTER_PX) * UNITS_PER_PX


# ---------------------------------------------------------------------------
# Sampling
# ---------------------------------------------------------------------------
DELTA = 1 / 100                               # Δ, in periods
SAMPLE_INTERVAL = 1 + DELTA                   # T + Δ
EQUIVALENT_TIME_SCALE = DELTA / SAMPLE_INTERVAL   # 1/101


# ---------------------------------------------------------------------------
# Timeline: stage boundaries are whole frames on the tau clock
# ---------------------------------------------------------------------------
STAGES = {
    "single": (0.0, 10.0),            # (start, end) in seconds
    "repeating": (10.0, 19.0),
    "sampling": (19.0, 41.0),
    "equivalent": (41.0, 62.5),
}
ROLL_SPEED = 0.5                              # periods per second, stages 1–2
SAMPLING_HOLD = 7.0                           # stage 3 runs at full brightness and speed this long,
DIM_DURATION = 3.0                            # then the trace dims to half
SAMPLING_SPEEDUP = 2.5                        # while the roll speed ramps up this much
SPEEDUP_DURATION = 24.0                       # over this long (continuing into stage 4)
SPEEDUP_START = STAGES["sampling"][0] + SAMPLING_HOLD
ZOOM_START = STAGES["equivalent"][0] + 0.5
ZOOM_DURATION = 16.0
TRACE_FADE_DURATION = 8.5                     # continuous trace fades out while zooming
ZOOM_HEADROOM = 1.25                          # extra roll so no sample ever drifts right


def smoothstep(u):
    u = np.clip(u, 0.0, 1.0)
    return u * u * (3 - 2 * u)


def zoom_progress(tau):
    return smoothstep((tau - ZOOM_START) / ZOOM_DURATION)


def units_per_period(tau):
    """Time-axis scale: falls from 1:1 to 1:101 during the zoom."""
    return UNITS_PER_PERIOD * EQUIVALENT_TIME_SCALE ** zoom_progress(tau)


def zoom_rate(tau):
    """-d/dtau of ln(units_per_period): how fast the axis is compressing."""
    u = np.clip((tau - ZOOM_START) / ZOOM_DURATION, 0.0, 1.0)
    return -np.log(EQUIVALENT_TIME_SCALE) * 6 * u * (1 - u) / ZOOM_DURATION


def screen_speed(tau):
    """How fast the newest data moves left, in scene units per second.

    A point a distance d left of X_NOW moves at  screen_speed - d * zoom_rate.
    Keeping screen_speed above SCREEN_W * zoom_rate means every visible point,
    including the one at the far left, keeps rolling left while the axis zooms.
    """
    speedup = 1 + (SAMPLING_SPEEDUP - 1) * smoothstep((tau - SPEEDUP_START) / SPEEDUP_DURATION)
    base = ROLL_SPEED * speedup * UNITS_PER_PERIOD
    return base + ZOOM_HEADROOM * SCREEN_W * zoom_rate(tau)


def _integrate_clock():
    tau = np.linspace(0, STAGES["equivalent"][1] + 1, 200_000)
    roll = screen_speed(tau) / units_per_period(tau)      # periods per second
    t = np.concatenate([[0], np.cumsum(0.5 * (roll[1:] + roll[:-1]) * np.diff(tau))])
    return tau, t


_TAU_GRID, _T_GRID = _integrate_clock()


def signal_time(tau):
    """Real signal time t (periods) shown at the right edge at clock tau."""
    return float(np.interp(tau, _TAU_GRID, _T_GRID))


def trace_opacity(tau):
    """Full, dimmed to half a while into sampling, then faded out during the zoom."""
    dim = 1 - 0.5 * smoothstep((tau - SPEEDUP_START) / DIM_DURATION)
    fade = 1 - smoothstep((tau - ZOOM_START) / TRACE_FADE_DURATION)
    return float(dim * fade)


# The first sample lands half a step before the "4", the second one on it.
_first_sample = np.ceil(signal_time(STAGES["sampling"][0])) + TEXT_START_PHASE - DELTA / 2
SAMPLE_TIMES = np.arange(_first_sample, signal_time(STAGES["equivalent"][1]) + 2, SAMPLE_INTERVAL)
SAMPLE_POSITIVE, SAMPLE_NEGATIVE = signal(SAMPLE_TIMES)


@lru_cache(maxsize=2)
def view(tau):
    """Everything the layers need for one frame."""
    now, scale = signal_time(tau), float(units_per_period(tau))
    oldest = now - SCREEN_W / scale
    first, last = np.searchsorted(SAMPLE_TIMES, [oldest, now], side="right")
    return now, scale, oldest, slice(first, last)


def to_x(t, now, scale):
    return X_NOW - (now - t) * scale


# ---------------------------------------------------------------------------
# Bezier geometry
# ---------------------------------------------------------------------------
_K = 0.5523  # cubic Bezier approximation of a quarter circle
_UNIT_CIRCLE = np.array([
    [1, 0], [1, _K], [_K, 1], [0, 1],
    [0, 1], [-_K, 1], [-1, _K], [-1, 0],
    [-1, 0], [-1, -_K], [-_K, -1], [0, -1],
    [0, -1], [_K, -1], [1, -_K], [1, 0],
], float)


def dots_path(x, y, radius):
    """One VMobject path holding a filled circle per (x, y)."""
    if len(x) == 0:
        return np.zeros((0, 3))
    centers = np.stack([x, y], axis=1)[:, None, :]
    radius = np.broadcast_to(radius, x.shape)[:, None, None]
    xy = (centers + radius * _UNIT_CIRCLE).reshape(-1, 2)
    return np.column_stack([xy, np.zeros(len(xy))])


def polyline_path(x, y):
    p = np.column_stack([x, y, np.zeros_like(x)])
    a, b = p[:-1], p[1:]
    return np.stack([a, (2 * a + b) / 3, (a + 2 * b) / 3, b], axis=1).reshape(-1, 3)


# ---------------------------------------------------------------------------
# Layers: each redraws itself from the clock in its own updater. (Manim only
# re-renders mobjects that have updaters, so every changing layer needs one.)
# ---------------------------------------------------------------------------
TRACE_POINTS = 6000
DOT_RADIUS = (0.06, 0.025)                    # on the live trace; after the zoom (neighbours ~0.052 apart)
SAMPLE_MARKER_LIFETIME = 3.0                  # periods
SAMPLE_MARKER_Y = to_y([NEGATIVE.min() + NEGATIVE_SHIFT_PX - 40, POSITIVE.max() + POSITIVE_SHIFT_PX + 40])
GRID_DIVISIONS = 10                           # across the width; cells are square
GRID_STEP = SCREEN_W / GRID_DIVISIONS


def trace_layer(clock, edge, color, shift_px):
    trace = VMobject(stroke_color=color, stroke_width=2.5)

    def redraw(m):
        tau = clock.get_value()
        now, scale, oldest, _ = view(tau)
        opacity = trace_opacity(tau)
        if opacity <= 0:
            m.points = np.zeros((0, 3))
            return
        t = np.linspace(oldest, now, TRACE_POINTS)
        m.points = polyline_path(to_x(t, now, scale), to_y(signal(t)[edge] + shift_px))
        m.set_stroke(opacity=opacity)

    trace.add_updater(redraw)
    return trace


def dots_layer(clock, values, color, shift_px):
    # A dark rim drawn behind the fill keeps each dot distinct on its own trace.
    dots = VMobject(fill_color=color, fill_opacity=1, stroke_width=0)
    dots.set_background_stroke(color=config.background_color, width=6)

    def redraw(m):
        tau = clock.get_value()
        now, scale, _, visible = view(tau)
        t = SAMPLE_TIMES[visible]
        radius = np.interp(zoom_progress(tau), [0, 1], DOT_RADIUS)
        pop = 1 + 1.2 * np.exp(-(now - t) / 0.12)          # new samples flash larger
        m.points = dots_path(to_x(t, now, scale), to_y(values[visible] + shift_px), radius * pop)

    dots.add_updater(redraw)
    return dots


def sample_marker_layer(clock, pool_size=6):
    """Vertical lines at the newest samples; they roll along and fade out."""
    markers = VGroup(*[Line(stroke_color=SAMPLE_COLOR, stroke_width=3) for _ in range(pool_size)])

    def redraw_marker(i):
        def redraw(m):
            tau = clock.get_value()
            now, scale, _, visible = view(tau)
            recent = SAMPLE_TIMES[visible][::-1][:pool_size]
            age = now - recent[i] if i < len(recent) else np.inf
            if age > SAMPLE_MARKER_LIFETIME:
                m.set_stroke(opacity=0)
                return
            x = to_x(recent[i], now, scale)
            m.put_start_and_end_on([x, SAMPLE_MARKER_Y[0], 0], [x, SAMPLE_MARKER_Y[1], 0])
            fade = 1 - smoothstep((tau - ZOOM_START) / TRACE_FADE_DURATION)
            m.set_stroke(opacity=(1 - age / SAMPLE_MARKER_LIFETIME) * fade)
        return redraw

    for i, marker in enumerate(markers):
        marker.add_updater(redraw_marker(i))
    return markers



HALF_H = config.frame_height / 2
GRID_ROWS = int(HALF_H // GRID_STEP)            # rows above and below the signal's centre
TICK_LABEL_TOP = -GRID_ROWS * GRID_STEP - 0.18  # just under the lowest grid line


# Vertical grid lines sit at round times before "now", from a 1-5 sequence.
# Each level fades in as its lines spread out and fades out as they crowd
# together (spacing measured in grid cells); lines shared by several levels
# take the strongest weight.
TIME_GRID_LEVELS_NS = (5, 10, 50, 100, 500, 1000, 5000)
LINE_FADE_CELLS = (0.25, 0.5)
LABEL_FADE_CELLS = (0.75, 0.98)
LABEL_EDGE_FADE = 0.3                           # labels fade in from the left edge
MAX_TIME_LINES, MAX_TIME_LABELS = 48, 16


def horizontal_grid_layer():
    """Fixed horizontal lines, square cells, one boundary on the signal's centre."""
    ys = GRID_STEP * np.arange(-GRID_ROWS, GRID_ROWS + 1)
    lines = [Line([-SCREEN_W / 2, y, 0], [SCREEN_W / 2, y, 0]) for y in ys]
    return VGroup(*lines).set_stroke(GRID_COLOR, width=1.5)


def _fade(cells, fade_range):
    lo, hi = fade_range
    return float(smoothstep((cells - lo) / (hi - lo)))


@lru_cache(maxsize=2)
def time_ticks(tau):
    """(x, time in ns, line weight, label weight) for each vertical grid line."""
    ns_per_unit = PERIOD_NS / float(units_per_period(tau))
    cells = {ns: ns / ns_per_unit / GRID_STEP for ns in TIME_GRID_LEVELS_NS}
    line_weight = {ns: _fade(c, LINE_FADE_CELLS) for ns, c in cells.items()}
    label_weight = {ns: _fade(c, LABEL_FADE_CELLS) for ns, c in cells.items()}

    finest = next(ns for ns in TIME_GRID_LEVELS_NS if line_weight[ns] > 0)
    ticks = []
    for k in range(int(SCREEN_W / (finest / ns_per_unit)) + 1):
        ns = k * finest
        levels = [lv for lv in TIME_GRID_LEVELS_NS if lv >= finest and ns % lv == 0]
        ticks.append((X_NOW - ns / ns_per_unit, -ns,
                      max(line_weight[lv] for lv in levels),
                      max(label_weight[lv] for lv in levels)))
    return ticks


def format_time(ns):
    if ns == 0:
        return "0"
    value, unit = (ns / 1000, "µs") if abs(ns) >= 1000 else (ns, "ns")
    return f"{value:g} {unit}".replace("-", "−")


@lru_cache(maxsize=256)
def _tick_text(text):
    return Text(text, font="Inter", font_size=20, color=TICK_LABEL_COLOR)


def time_grid_layer(clock):
    """Vertical grid lines and their time labels; 0 is the right edge (now)."""
    lines = VGroup(*[Line(stroke_color=GRID_COLOR, stroke_width=1.5) for _ in range(MAX_TIME_LINES)])
    labels = VGroup(*[_tick_text("0").copy() for _ in range(MAX_TIME_LABELS)])

    def redraw_line(i):
        def redraw(m):
            ticks = time_ticks(clock.get_value())
            if i >= len(ticks):
                m.set_stroke(opacity=0)
                return
            x, _, weight, _ = ticks[i]
            m.put_start_and_end_on([x, -HALF_H, 0], [x, HALF_H, 0])
            m.set_stroke(opacity=weight)
        return redraw

    def redraw_label(i):
        def redraw(m):
            labelled = [t for t in time_ticks(clock.get_value()) if t[3] > 0]
            if i >= len(labelled):
                m.set_opacity(0)
                return
            x, ns, _, weight = labelled[i]
            m.become(_tick_text(format_time(ns)))
            # Top-aligned so the "µ" descender doesn't lift a label; "0" sits
            # inside the right edge.
            if ns == 0:
                m.move_to([X_NOW - 0.08, TICK_LABEL_TOP, 0], aligned_edge=[1, 1, 0])
            else:
                m.move_to([x, TICK_LABEL_TOP, 0], aligned_edge=[0, 1, 0])
            room = m.get_left()[0] + SCREEN_W / 2
            m.set_opacity(weight * _fade(room, (0, LABEL_EDGE_FADE)))
        return redraw

    for i, line in enumerate(lines):
        line.add_updater(redraw_line(i))
    for i, label in enumerate(labels):
        label.add_updater(redraw_label(i))
    return VGroup(lines, labels)


def legend():
    def entry(color, name):
        swatch = Line([0, 0, 0], [0.45, 0, 0], stroke_color=color, stroke_width=5)
        label = Text(name, font="Inter", font_size=26, color=LABEL_COLOR)
        return VGroup(swatch, label.next_to(swatch, buff=0.18))

    entries = VGroup(entry(POSITIVE_COLOR, "positive"), entry(NEGATIVE_COLOR, "negative"))
    return entries.arrange(direction=[0, -1, 0], aligned_edge=[-1, 0, 0], buff=0.18).to_corner(UL, buff=0.5)


# ---------------------------------------------------------------------------
# Scenes
# ---------------------------------------------------------------------------
class EquivalentTimeSampling(Scene):
    stage = "single"

    def construct(self):
        start, end = STAGES[self.stage]
        clock = ValueTracker(start)
        self.add(
            horizontal_grid_layer(),
            time_grid_layer(clock),
            trace_layer(clock, 0, POSITIVE_COLOR, POSITIVE_SHIFT_PX),
            trace_layer(clock, 1, NEGATIVE_COLOR, NEGATIVE_SHIFT_PX),
            sample_marker_layer(clock),
            dots_layer(clock, SAMPLE_POSITIVE, POSITIVE_COLOR, POSITIVE_SHIFT_PX),
            dots_layer(clock, SAMPLE_NEGATIVE, NEGATIVE_COLOR, NEGATIVE_SHIFT_PX),
            legend(),
        )
        # Frames are drawn at tau = start + k/FPS for k < frame count; trimming a
        # hair off the run time stops float rounding from adding the next
        # stage's first frame.
        run_time = round((end - start) * FPS) / FPS - 1e-4
        self.play(clock.animate.set_value(start + run_time), run_time=run_time, rate_func=linear)


class Stage1_SingleSignal(EquivalentTimeSampling):
    stage = "single"


class Stage2_Repeating(EquivalentTimeSampling):
    stage = "repeating"


class Stage3_Sampling(EquivalentTimeSampling):
    stage = "sampling"


class Stage4_EquivalentTime(EquivalentTimeSampling):
    stage = "equivalent"
