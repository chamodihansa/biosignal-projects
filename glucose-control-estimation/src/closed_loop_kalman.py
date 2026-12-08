from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

# ---- Patient model (same as before) ----
p1, p2, p3, n = 0.03, 0.02, 5e-5, 0.09
Gb, Ib = 90.0, 7.0
TARGET = 90.0
MEAL_SIZE = 5.0
KP, KD = 0.01, 0.5

# ---- CGM sensor model (assumed values) ----
SENSOR_LAG = 8.0       # minutes
SAMPLE_TIME = 5        # minutes between readings
T_END = 600


def derivatives(t, x, u):
    G, X, I = x
    meal = MEAL_SIZE * np.exp(-((t - 60) / 30) ** 2)
    return np.array([-p1 * (G - Gb) - X * G + meal,
                     -p2 * X + p3 * (I - Ib),
                     -n * (I - Ib) + u])


def step(t, x, u, dt=1.0):
    """One 1-minute step of the patient (Runge-Kutta 4)."""
    k1 = derivatives(t, x, u)
    k2 = derivatives(t + dt / 2, x + dt / 2 * k1, u)
    k3 = derivatives(t + dt / 2, x + dt / 2 * k2, u)
    k4 = derivatives(t + dt, x + dt * k3, u)
    return x + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)


def simulate(noise_sd, q_scale, seed):
    """q_scale = None -> raw reading and raw derivative; otherwise Kalman filter."""
    rng = np.random.default_rng(seed)
    x = np.array([Gb, 0.0, Ib])
    G_lagged = Gb
    u, previous_reading = 0.0, None

    # Kalman filter (state = [glucose, rate])
    F = np.array([[1.0, SAMPLE_TIME], [0.0, 1.0]])
    H = np.array([[1.0, 0.0]])
    R = max(noise_sd, 1.0) ** 2
    if q_scale is not None:
        Q = q_scale * np.array([[SAMPLE_TIME**3 / 3, SAMPLE_TIME**2 / 2],
                                [SAMPLE_TIME**2 / 2, SAMPLE_TIME]])
    xh, P = None, None

    glucose = []
    for minute in range(T_END):
        G_lagged += (x[0] - G_lagged) / SENSOR_LAG
        if minute % SAMPLE_TIME == 0:                 # a new reading arrives
            reading = G_lagged + rng.normal(0, noise_sd)
            if q_scale is None:
                g_seen = reading
                rate = 0.0 if previous_reading is None else (reading - previous_reading) / SAMPLE_TIME
                previous_reading = reading
            else:
                if xh is None:                        # first reading: start the filter
                    xh, P = np.array([reading, 0.0]), np.diag([R, 0.1])
                else:
                    xh = F @ xh                       # predict
                    P = F @ P @ F.T + Q
                    S = H @ P @ H.T + R               # correct
                    K = (P @ H.T) / S
                    xh = xh + (K * (reading - H @ xh)).ravel()
                    P = (np.eye(2) - K @ H) @ P
                g_seen, rate = xh
            u = max(0.0, KP * (g_seen - TARGET) + KD * rate)
        x = step(minute, x, u)
        glucose.append(x[0])
    return np.array(glucose)


def metrics(G):
    return (G.min(), np.mean((G >= 70) & (G <= 180)) * 100, np.mean(G < 70) * 100)


results_dir = Path(__file__).resolve().parent.parent / "results"
results_dir.mkdir(exist_ok=True)

methods = [("raw derivative", None), ("Kalman Q=0.01", 0.01),
           ("Kalman Q=0.1", 0.1), ("Kalman Q=0.3", 0.3)]

print(f"P + D controller (Kp = {KP}, Kd = {KD}), sensor lag {SENSOR_LAG:.0f} min, average of 30 runs")
print("noise sd  method          lowest  in range  below 70")
for noise_sd in [0, 3, 6, 10]:
    for name, q in methods:
        low, inr, below = np.mean([metrics(simulate(noise_sd, q, s)) for s in range(30)], axis=0)
        print(f"{noise_sd:<9} {name:<15} {low:<7.1f} {inr:<9.1f} {below:.1f} %")

# ---- Plot: noise sd 10, one noise sequence, true glucose ----
plt.figure(figsize=(9, 5))
for name, q in [("raw derivative", None), ("Kalman Q=0.01", 0.01), ("Kalman Q=0.3", 0.3)]:
    plt.plot(np.arange(T_END), simulate(10, q, seed=1), label=name)

plt.axhspan(70, 180, alpha=0.1, label="target range 70-180")
plt.axhline(70, color="red", linewidth=0.8, linestyle="--")
plt.xlabel("time (min)")
plt.ylabel("true glucose (mg/dL)")
plt.title("Noise sd 10: raw derivative vs Kalman filter inside the controller")
plt.legend()

ax = plt.gca()
ax.yaxis.set_major_locator(MultipleLocator(10))
ax.yaxis.set_minor_locator(MultipleLocator(5))
ax.xaxis.set_major_locator(MultipleLocator(60))
ax.xaxis.set_minor_locator(MultipleLocator(10))
ax.grid(which="major", linewidth=0.8, alpha=0.6)
ax.grid(which="minor", linewidth=0.3, alpha=0.4)
plt.ylim(30, 200)
plt.xlim(0, T_END)

plt.savefig(results_dir / "closed_loop_kalman.png", dpi=150)
print("Saved", results_dir / "closed_loop_kalman.png")
plt.show()