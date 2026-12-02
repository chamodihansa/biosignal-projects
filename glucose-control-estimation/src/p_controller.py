from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

# ---- Same patient model as open_loop.py ----
p1, p2, p3, n = 0.03, 0.02, 5e-5, 0.09
Gb, Ib = 90.0, 7.0
TARGET = 90.0          # glucose we want (mg/dL)
MEAL_SIZE = 5.0        # bigger meal: without insulin, glucose goes above 180


def meal(t):
    return MEAL_SIZE * np.exp(-((t - 60) / 30) ** 2)


def model(t, x, Kp):
    G, X, I = x
    error = G - TARGET                 # how far glucose is above the target
    u = max(0.0, Kp * error)           # insulin rate; cannot be negative
    dG = -p1 * (G - Gb) - X * G + meal(t)
    dX = -p2 * X + p3 * (I - Ib)
    dI = -n * (I - Ib) + u
    return [dG, dX, dI]


results_dir = Path(__file__).resolve().parent.parent / "results"
results_dir.mkdir(exist_ok=True)

t_eval = np.arange(0, 600, 1)
x0 = [Gb, 0.0, Ib]

plt.figure(figsize=(9, 5))
print("Kp     peak(mg/dL)  lowest(mg/dL)  time in 70-180 range")
for Kp in [0.0, 0.005, 0.01, 0.02, 0.05]:
    sol = solve_ivp(model, (0, 600), x0, args=(Kp,), t_eval=t_eval, max_step=1)
    G = sol.y[0]
    in_range = np.mean((G >= 70) & (G <= 180)) * 100
    label = "no controller (Kp = 0)" if Kp == 0 else f"Kp = {Kp}"
    plt.plot(sol.t, G, label=label)
    print(f"{Kp:<6} {G.max():<12.1f} {G.min():<14.1f} {in_range:.1f} %")

plt.axhspan(70, 180, alpha=0.1, label="target range 70-180")
plt.axhline(70, color="red", linewidth=0.8, linestyle="--")
plt.xlabel("time (min)")
plt.ylabel("glucose (mg/dL)")
plt.title("Proportional controller: effect of Kp (meal size 5.0)")
plt.legend()

ax = plt.gca()
ax.yaxis.set_major_locator(MultipleLocator(10))
ax.yaxis.set_minor_locator(MultipleLocator(5))
ax.xaxis.set_major_locator(MultipleLocator(60))
ax.xaxis.set_minor_locator(MultipleLocator(10))
ax.grid(which="major", linewidth=0.8, alpha=0.6)
ax.grid(which="minor", linewidth=0.3, alpha=0.4)
plt.ylim(40, 210)
plt.xlim(0, 600)

plt.savefig(results_dir / "p_controller.png", dpi=150)
print("Saved", results_dir / "p_controller.png")
plt.show()