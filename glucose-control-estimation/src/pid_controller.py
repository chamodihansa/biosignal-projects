from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

# ---- Same patient model as before ----
p1, p2, p3, n = 0.03, 0.02, 5e-5, 0.09
Gb, Ib = 90.0, 7.0
TARGET = 80.0          # glucose we want (mg/dL); below the body's resting 90
MEAL_SIZE = 5.0
KP, KD = 0.01, 0.5     # best values from the P and P+D experiments
T_END = 1200           # simulate 20 hours so the glucose can settle


def meal(t):
    return MEAL_SIZE * np.exp(-((t - 60) / 30) ** 2)


def model(t, x, Ki):
    G, X, I, Ie = x                            # Ie = accumulated error (the I part)
    dG = -p1 * (G - Gb) - X * G + meal(t)      # how fast glucose is changing now
    error = G - TARGET
    u = max(0.0, KP * error + Ki * Ie + KD * dG)   # P + I + D, never negative
    dX = -p2 * X + p3 * (I - Ib)
    dI = -n * (I - Ib) + u
    # Ie adds up the error over time, but it is not allowed to go below zero
    dIe = error if (Ie > 0 or error > 0) else 0.0
    return [dG, dX, dI, dIe]


results_dir = Path(__file__).resolve().parent.parent / "results"
results_dir.mkdir(exist_ok=True)

t_eval = np.arange(0, T_END, 1)
x0 = [Gb, 0.0, Ib, 0.0]

plt.figure(figsize=(9, 5))
print(f"Target = {TARGET} mg/dL, Kp = {KP}, Kd = {KD}")
print("Ki       peak   lowest  in range  final glucose (min 1200)")
for Ki in [0.0, 1e-5, 5e-5, 1e-4]:
    sol = solve_ivp(model, (0, T_END), x0, args=(Ki,), t_eval=t_eval, max_step=1)
    G = sol.y[0]
    in_range = np.mean((G >= 70) & (G <= 180)) * 100
    label = "P + D (Ki = 0)" if Ki == 0 else f"P + I + D (Ki = {Ki})"
    plt.plot(sol.t, G, label=label)
    print(f"{Ki:<8} {G.max():<6.1f} {G.min():<7.1f} {in_range:<9.1f} {G[-1]:.1f}")

plt.axhline(TARGET, color="black", linewidth=1, linestyle=":", label=f"target = {TARGET:.0f}")
plt.axhline(70, color="red", linewidth=0.8, linestyle="--")
plt.xlabel("time (min)")
plt.ylabel("glucose (mg/dL)")
plt.title("PID controller: effect of the I part (Ki)")
plt.legend()

ax = plt.gca()
ax.yaxis.set_major_locator(MultipleLocator(10))
ax.yaxis.set_minor_locator(MultipleLocator(5))
ax.xaxis.set_major_locator(MultipleLocator(120))
ax.xaxis.set_minor_locator(MultipleLocator(60))
ax.grid(which="major", linewidth=0.8, alpha=0.6)
ax.grid(which="minor", linewidth=0.3, alpha=0.4)
plt.ylim(60, 170)
plt.xlim(0, T_END)

plt.savefig(results_dir / "pid_controller.png", dpi=150)
print("Saved", results_dir / "pid_controller.png")
plt.show()