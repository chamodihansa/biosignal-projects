from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
import matplotlib.pyplot as plt

# ---- Patient (no controller): meal only, to get a realistic glucose curve ----
p1, p2, p3, n = 0.03, 0.02, 5e-5, 0.09
Gb, Ib = 90.0, 7.0
MEAL_SIZE = 5.0


def model(t, x):
    G, X, I = x
    meal = MEAL_SIZE * np.exp(-((t - 60) / 30) ** 2)
    return [-p1 * (G - Gb) - X * G + meal, -p2 * X + p3 * (I - Ib), -n * (I - Ib)]


TS = 5                      # minutes between sensor readings
NOISE_SD = 6.0              # sensor noise (mg/dL), assumed
Q_SCALE = 0.01              # process noise: how much the glucose rate may change
T_END = 400

t = np.arange(0, T_END + 1, TS)
sol = solve_ivp(model, (0, T_END), [Gb, 0.0, Ib], t_eval=t, max_step=1)
G_true = sol.y[0]
rate_true = np.array([model(ti, sol.y[:, i])[0] for i, ti in enumerate(t)])

rng = np.random.default_rng(1)
reading = G_true + rng.normal(0, NOISE_SD, size=len(t))

# ---- Raw derivative: difference of two noisy readings ----
rate_raw = np.zeros(len(t))
rate_raw[1:] = np.diff(reading) / TS

# ---- Kalman filter with two states: glucose and its rate ----
F = np.array([[1.0, TS], [0.0, 1.0]])                       # glucose moves by rate x time
Q = Q_SCALE * np.array([[TS**3 / 3, TS**2 / 2], [TS**2 / 2, TS]])
H = np.array([[1.0, 0.0]])                                  # we only measure glucose
R = NOISE_SD ** 2

xh = np.array([reading[0], 0.0])                            # start from the first reading
P = np.diag([R, 0.1])
G_est = np.zeros(len(t))
rate_est = np.zeros(len(t))
for k in range(len(t)):
    if k > 0:
        xh = F @ xh                                         # 1. predict
        P = F @ P @ F.T + Q
        S = H @ P @ H.T + R                                 # 2. correct with the new reading
        K = (P @ H.T) / S
        xh = xh + (K * (reading[k] - H @ xh)).ravel()
        P = (np.eye(2) - K @ H) @ P
    G_est[k], rate_est[k] = xh

print(f"Noise sd = {NOISE_SD}, Q = {Q_SCALE}")
print(f"Glucose error (RMS): raw reading = {np.sqrt(np.mean((reading - G_true)**2)):.2f}, "
      f"Kalman estimate = {np.sqrt(np.mean((G_est - G_true)**2)):.2f} mg/dL")
print(f"Rate error (RMS):    raw derivative = {np.sqrt(np.mean((rate_raw - rate_true)**2)):.2f}, "
      f"Kalman rate = {np.sqrt(np.mean((rate_est - rate_true)**2)):.2f} mg/dL/min")

results_dir = Path(__file__).resolve().parent.parent / "results"
results_dir.mkdir(exist_ok=True)

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
ax1.plot(t, G_true, color="black", label="true glucose")
ax1.plot(t, reading, ".", color="tab:red", label="noisy sensor readings")
ax1.plot(t, G_est, color="tab:blue", label="Kalman estimate")
ax1.set_ylabel("glucose (mg/dL)")
ax1.set_title("Kalman filter on a noisy glucose sensor")
ax1.legend()
ax1.grid(True)

ax2.plot(t, rate_true, color="black", label="true rate")
ax2.plot(t, rate_raw, color="tab:red", alpha=0.6, label="raw derivative of readings")
ax2.plot(t, rate_est, color="tab:blue", label="Kalman rate")
ax2.set_ylabel("rate of change (mg/dL per min)")
ax2.set_xlabel("time (min)")
ax2.legend()
ax2.grid(True)

fig.tight_layout()
fig.savefig(results_dir / "kalman_demo.png", dpi=150)
print("Saved", results_dir / "kalman_demo.png")
plt.show()