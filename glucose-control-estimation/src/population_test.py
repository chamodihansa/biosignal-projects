from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt

# ---- Nominal patient: the controller assumes these values ----
NOMINAL = dict(p1=0.03, p2=0.02, p3=5e-5, n=0.09)
Gb, Ib = 90.0, 7.0
TARGET = 90.0
KP, KD = 0.01, 0.5
Q_SCALE = 0.3
X_CAP = 0.005
SENSOR_LAG = 8.0
SAMPLE_TIME = 5
T_END = 600
N_PATIENTS = 50


def make_patients(count, seed=0):
    """Virtual patients: each one has its own insulin parameters and meal size."""
    rng = np.random.default_rng(seed)
    patients = []
    for _ in range(count):
        patients.append(dict(
            p1=NOMINAL["p1"] * rng.uniform(0.7, 1.4),
            p2=NOMINAL["p2"] * rng.uniform(0.7, 1.4),
            p3=NOMINAL["p3"] * np.exp(rng.uniform(np.log(0.5), np.log(2.0))),  # insulin sensitivity
            n=NOMINAL["n"] * rng.uniform(0.7, 1.4),
            meal=rng.uniform(3.0, 7.0)))                                       # meal size
    return patients


def derivatives(t, x, u, pt):
    G, X, I = x
    meal = pt["meal"] * np.exp(-((t - 60) / 30) ** 2)
    return np.array([-pt["p1"] * (G - Gb) - X * G + meal,
                     -pt["p2"] * X + pt["p3"] * (I - Ib),
                     -pt["n"] * (I - Ib) + u])


def step(t, x, u, pt, dt=1.0):
    k1 = derivatives(t, x, u, pt)
    k2 = derivatives(t + dt / 2, x + dt / 2 * k1, u, pt)
    k3 = derivatives(t + dt / 2, x + dt / 2 * k2, u, pt)
    k4 = derivatives(t + dt, x + dt * k3, u, pt)
    return x + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)


def simulate(pt, noise_sd, seed, use_kalman, use_cap):
    rng = np.random.default_rng(seed)
    x = np.array([Gb, 0.0, Ib])
    G_lagged, u, previous_reading = Gb, 0.0, None

    F = np.array([[1.0, SAMPLE_TIME], [0.0, 1.0]])
    H = np.array([[1.0, 0.0]])
    R = max(noise_sd, 1.0) ** 2
    Q = Q_SCALE * np.array([[SAMPLE_TIME**3 / 3, SAMPLE_TIME**2 / 2],
                            [SAMPLE_TIME**2 / 2, SAMPLE_TIME]])
    xh, P = None, None

    # The controller's insulin action estimate uses the NOMINAL parameters,
    # because it does not know this patient's real ones
    I_est, X_est = Ib, 0.0

    glucose = []
    for minute in range(T_END):
        G_lagged += (x[0] - G_lagged) / SENSOR_LAG
        if minute % SAMPLE_TIME == 0:
            reading = G_lagged + rng.normal(0, noise_sd)
            if not use_kalman:
                g_seen = reading
                rate = 0.0 if previous_reading is None else (reading - previous_reading) / SAMPLE_TIME
                previous_reading = reading
            else:
                if xh is None:
                    xh, P = np.array([reading, 0.0]), np.diag([R, 0.1])
                else:
                    xh = F @ xh
                    P = F @ P @ F.T + Q
                    S = H @ P @ H.T + R
                    K = (P @ H.T) / S
                    xh = xh + (K * (reading - H @ xh)).ravel()
                    P = (np.eye(2) - K @ H) @ P
                g_seen, rate = xh
            u = max(0.0, KP * (g_seen - TARGET) + KD * rate)
            if use_cap and X_est > X_CAP:
                u = 0.0
        x = step(minute, x, u, pt)
        glucose.append(x[0])
        I_est = I_est + (-NOMINAL["n"] * (I_est - Ib) + u)
        X_est = X_est + (-NOMINAL["p2"] * X_est + NOMINAL["p3"] * (I_est - Ib))
    return np.array(glucose)


patients = make_patients(N_PATIENTS)
controllers = [("raw derivative", False, False),
               ("Kalman filter", True, False),
               ("Kalman + cap", True, True)]

print(f"{N_PATIENTS} virtual patients: insulin sensitivity x0.5 to x2, other insulin "
      f"parameters x0.7 to x1.4, meal size 3 to 7")
print("The controller always assumes the nominal patient.\n")
print("noise sd  controller       patients <70  worst lowest  mean in range  mean below 70  mean peak  patients >180")

results = {}
for noise_sd in [6, 10]:
    for name, use_kf, use_cap in controllers:
        rows = []
        for i, pt in enumerate(patients):
            G = simulate(pt, noise_sd, i, use_kf, use_cap)
            rows.append([G.max(), G.min(), np.mean((G >= 70) & (G <= 180)) * 100,
                         np.mean(G < 70) * 100])
        r = np.array(rows)
        results[(noise_sd, name)] = r
        print(f"{noise_sd:<9} {name:<16} {int((r[:, 1] < 70).sum()):<13} {r[:, 1].min():<13.1f} "
              f"{r[:, 2].mean():<14.1f} {r[:, 3].mean():<14.1f} {r[:, 0].mean():<10.1f} "
              f"{int((r[:, 0] > 180).sum())}")

# ---- Plot: one dot per patient, noise sd 10 ----
results_dir = Path(__file__).resolve().parent.parent / "results"
results_dir.mkdir(exist_ok=True)

names = [c[0] for c in controllers]
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 5))
for ax, col, title, line, ylabel in [
        (ax1, 1, "Lowest glucose of each patient", 70, "lowest glucose (mg/dL)"),
        (ax2, 0, "Peak glucose of each patient", 180, "peak glucose (mg/dL)")]:
    data = [results[(10, nm)][:, col] for nm in names]
    ax.boxplot(data, showfliers=True)
    ax.set_xticks([1, 2, 3])
    ax.set_xticklabels(names)
    ax.axhline(line, color="red", linestyle="--", linewidth=1)
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.grid(True, axis="y")
fig.suptitle(f"{N_PATIENTS} virtual patients, sensor noise sd 10 (red line: 70 on the left, 180 on the right)")
fig.tight_layout()
fig.savefig(results_dir / "population_test.png", dpi=150)
print("Saved", results_dir / "population_test.png")
plt.show()