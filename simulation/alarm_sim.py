"""Animate the security system's alarm logic and camera patrol.

From firmware/Project_code/Project_code.ino:
  - checkMotion(): alarm (red LED + buzzer) turns on at the PIR's rising edge and turns
    off only when the PIR is low AND at least 5 s have passed since that rising edge
  - loop(): checkMotion every ~10 ms, sensors every 2 s
  - auto-pan: continuous-rotation servo at speed 95 (90 = stop)

Assumed (not in the firmware): room size, intruder path, the PIR's field of view,
range and hold time, and how fast speed 95 turns the camera.

Run:  python simulation/alarm_sim.py          -> docs/media/alarm_simulation.gif
      python simulation/alarm_sim.py --check  -> self-check of the alarm rule only
"""
import argparse
import math
import os

import numpy as np

LOOP_S = 0.01
ALARM_MIN_S = 5.0               # firmware: now - lastMotionTime > 5000
PIR_HOLD_S = 2.0                # assumed: HC-SR501 output stays high ~2 s after motion stops
PIR_FOV_DEG, PIR_RANGE_M = 110, 4.2   # assumed
PAN_DEG_S = 36.0                # assumed for servo speed 95
ROOM = (10.0, 7.0)
CAM = (5.0, 2.6)


def intruder(t):
    """Walks in at t=2 s, crosses the room, leaves at t=10 s; returns (x, y) or None."""
    if t < 2 or t > 10:
        return None
    u = (t - 2) / 8
    return (0.5 + 9 * u, 3.0 + 3.2 * math.sin(math.pi * u))


def in_pir(p):
    if p is None:
        return False
    dx, dy = p[0] - CAM[0], p[1] - CAM[1]
    return math.hypot(dx, dy) <= PIR_RANGE_M and abs(math.degrees(math.atan2(dx, dy))) <= PIR_FOV_DEG / 2


class Alarm:
    """checkMotion() from the firmware, line for line."""
    def __init__(self):
        self.motion_detected = False
        self.last_motion = 0.0

    def step(self, pir, now):
        if pir and not self.motion_detected:
            self.motion_detected = True
            self.last_motion = now
        elif not pir and self.motion_detected and now - self.last_motion > ALARM_MIN_S:
            self.motion_detected = False
        return self.motion_detected


def simulate(duration=16.0):
    al, rows, pir_until = Alarm(), [], -1.0
    for k in range(int(duration / LOOP_S)):
        t = k * LOOP_S
        p = intruder(t)
        if in_pir(p):
            pir_until = t + PIR_HOLD_S
        pir = t < pir_until
        rows.append((t, p, pir, al.step(pir, t), (PAN_DEG_S * t) % 360))
    return rows


def check():
    a = Alarm()
    assert a.step(True, 0.0) and a.step(False, 1.0)          # stays on before 5 s
    assert not a.step(False, 5.01)                           # off after 5 s with PIR low
    a = Alarm(); a.step(True, 0.0)
    assert a.step(True, 9.0)                                 # stays on while PIR high
    rows = simulate()
    on = [r[0] for r in rows if r[3]]
    first_pir = next(r[0] for r in rows if r[2])
    assert on and abs(on[0] - first_pir) < LOOP_S + 1e-9     # alarm within one loop of the PIR
    return on[0], on[-1]


def make_gif(rows, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation, PillowWriter
    from matplotlib.patches import Wedge, Circle, Rectangle

    t = np.array([r[0] for r in rows]); pir = np.array([r[2] for r in rows], float); alarm = np.array([r[3] for r in rows], float)
    plt.style.use("dark_background")
    fig = plt.figure(figsize=(9, 4.4), dpi=80)
    ax = fig.add_axes([0.02, 0.08, 0.5, 0.82]); ax.set_xlim(0, ROOM[0]); ax.set_ylim(0, ROOM[1]); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
    ax.add_patch(Rectangle((0, 0), *ROOM, fill=False, ec="#607080", lw=2))
    ax.add_patch(Wedge(CAM, PIR_RANGE_M, 90 - PIR_FOV_DEG / 2, 90 + PIR_FOV_DEG / 2, fc="#ffd166", alpha=0.08, ec="#ffd166", ls="--"))
    ax.text(CAM[0], CAM[1] + PIR_RANGE_M - 0.5, "PIR zone", ha="center", color="#ffd166", fontsize=8)
    cone = Wedge(CAM, 3.2, 0, 0, fc="#00d4ff", alpha=0.35); ax.add_patch(cone)
    ax.add_patch(Circle(CAM, 0.25, fc="#cfd8dc"))
    person = Circle((-5, -5), 0.25, fc="#ff9f1c"); ax.add_patch(person)
    ring = Circle(CAM, 0.5, fill=False, ec="#ff3b3b", lw=3); ax.add_patch(ring)
    status = ax.text(0.2, ROOM[1] - 0.5, "", fontsize=10, fontweight="bold")
    ax2 = fig.add_axes([0.58, 0.18, 0.39, 0.66]); ax2.set_xlim(0, t[-1]); ax2.set_ylim(-0.3, 3.0); ax2.set_yticks([0.5, 2.0]); ax2.set_yticklabels(["PIR", "ALARM"], fontsize=8)
    ax2.set_xlabel("time (s)", fontsize=8); ax2.tick_params(labelsize=7)
    ax2.set_title("buzzer + red LED stay on ≥ 5 s after the first trigger", fontsize=8)
    pl, = ax2.step([], [], where="post", color="#ffd166"); alr, = ax2.step([], [], where="post", color="#ff3b3b")
    fig.text(0.01, 0.01, "Alarm rule from the firmware; room, intruder path, PIR range and pan speed are assumptions.", fontsize=7, color="#aaaaaa")

    def frame(i):
        tt, p, pr, al, pan = rows[i]
        cone.set_theta1(pan - 25); cone.set_theta2(pan + 25)
        person.set_center(p if p else (-5, -5))
        ring.set_visible(bool(al) and int(tt * 4) % 2 == 0)
        status.set_text("ALARM" if al else "watching"); status.set_color("#ff3b3b" if al else "#7bd389")
        pl.set_data(t[:i], pir[:i] * 0.9 + 0.05); alr.set_data(t[:i], alarm[:i] * 0.9 + 1.55)
        return cone, person, ring, status, pl, alr

    anim = FuncAnimation(fig, frame, frames=range(0, len(rows), 8), blit=False)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    anim.save(out, writer=PillowWriter(fps=12))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--check", action="store_true"); a = ap.parse_args()
    on, off = check()
    print(f"alarm on at {on:.2f} s, off at {off:.2f} s")
    if not a.check:
        out = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "docs", "media", "alarm_simulation.gif"))
        make_gif(simulate(), out)
        print("wrote", out)
