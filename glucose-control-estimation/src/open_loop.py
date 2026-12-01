from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

# ---- Model parameters (illustrative values) ----
p1, p2, p3, n = 0.03, 0.02, 5e-5, 0.09
Gb, Ib = 90.0, 7.0   # basal glucose (mg/dL), basal insulin (uU/mL)


def meal(t):
    """Glucose entering the blood from a meal at t = 60 min (mg/dL per min)."""
    return 3.0 * np.exp(-((t - 60) / 30) ** 2)


def insulin_input(t):
    """Insulin bolus: a 10-minute pulse starting at t = 60."""
    return 2.0 if 60 <= t <= 70 else 0.0


def model(t, x, use_insulin):
    G, X, I = x
    u = insulin_input(t) if use_insulin else 0.0
    dG = -p1 * (G - Gb) - X * G + meal(t)
    dX = -p2 * X + p3 * (I - Ib)
    dI = -n * (I - Ib) + u
    return [dG, dX, dI]


results_dir = Path(__file__).resolve().parent.parent / "results"
results_dir.mkdir(exist_ok=True)

# ---- Run the simulation ----
t_eval = np.arange(0, 400, 1)      # 0 to 400 minutes, every 1 minute
x0 = [Gb, 0.0, Ib]                 # starting state

plt.figure(figsize=(8, 4))
for use_insulin, label in [(False, "no insulin"), (True, "with insulin bolus")]:
    sol = solve_ivp(model, (0, 400), x0, args=(use_insulin,),
                    t_eval=t_eval, max_step=1)
    plt.plot(sol.t, sol.y[0], label=label)
    G = sol.y[0]
    print(f"{label}: peak = {G.max():.1f} mg/dL at {sol.t[G.argmax()]:.0f} min, "
          f"lowest = {G.min():.1f} mg/dL at {sol.t[G.argmin()]:.0f} min")
# after the loop, `sol` holds the "with insulin bolus" run

plt.axhspan(70, 180, alpha=0.1, label="target range")
plt.xlabel("time (min)")
plt.ylabel("glucose (mg/dL)")
plt.title("Open-loop glucose response")
plt.legend()

ax = plt.gca()
ax.yaxis.set_major_locator(MultipleLocator(10))
ax.yaxis.set_minor_locator(MultipleLocator(1))
ax.xaxis.set_major_locator(MultipleLocator(60))
ax.xaxis.set_minor_locator(MultipleLocator(10))
ax.grid(which="major", linewidth=0.8, alpha=0.6)
ax.grid(which="minor", linewidth=0.3, alpha=0.4)
plt.ylim(60, 170)
plt.xlim(0, 400)

plt.savefig(results_dir / "open_loop.png", dpi=150)
print("Saved", results_dir / "open_loop.png")

# ---- Plot the hidden states I and X (with-insulin run) ----
plt.figure(figsize=(8, 4))
plt.plot(sol.t, sol.y[2] - Ib, label="insulin above basal, I - Ib")
plt.plot(sol.t, sol.y[1] * 1000, label="insulin action X (x1000)")
plt.axvspan(60, 70, alpha=0.15, label="insulin pulse")
plt.xlabel("time (min)")
plt.ylabel("value")
plt.title("Insulin I vs insulin action X")
plt.legend()
plt.grid(True)
plt.savefig(results_dir / "states.png", dpi=150)
print("Saved", results_dir / "states.png")

plt.show()

def insulin_input(t):
    """Insulin bolus: a 10-minute pulse starting at t = 60."""
    return 2.0 if 60 <= t <= 70 else 0.0