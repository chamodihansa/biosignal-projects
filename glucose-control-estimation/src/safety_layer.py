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
Q_SCALE = 0.3          # Kalman setting that worked best in Phase 4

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


def simulate(noise_sd, seed, suspend_below=None, x_max=None):
    """
    suspend_below: stop insulin when the estimated glucose is below this value.
    x_max: stop insulin when the estimated insulin action is above this value.
    Returns the true glucose and the controller's insulin action estimate.
    """
    rng = np.random.default_rng(seed)
    x = np.array([Gb, 0.0, Ib])
    G_lagged = Gb
    u = 0.0

    # Kalman filter (state = [glucose, rate])
    F = np.array([[1.0, SAMPLE_TIME], [0.0, 1.0]])
    H = np.array([[1.0, 0.0]])
    R = max(noise_sd, 1.0) ** 2
    Q = Q_SCALE * np.array([[SAMPLE_TIME**3 / 3, SAMPLE_TIME**2 / 2],
                            [SAMPLE_TIME**2 / 2, SAMPLE_TIME]])
    xh, P = None, None

    # The controller's own estimate of the insulin already working,
    # calculated from the insulin it delivered (it knows its own doses)
    I_est, X_est = Ib, 0.0

    glucose, action = [], []
    for minute in range(T_END):
        G_lagged += (x[0] - G_lagged) / SENSOR_LAG
        if minute % SAMPLE_TIME == 0:                     # a new reading arrives
            reading = G_lagged + rng.normal(0, noise_sd)
            if xh is None:
                xh, P = np.array([reading, 0.0]), np.diag([R, 0.1])
            else:
                xh = F @ xh                               # Kalman predict
                P = F @ P @ F.T + Q
                S = H @ P @ H.T + R                       # Kalman correct
                K = (P @ H.T) / S
                xh = xh + (K * (reading - H @ xh)).ravel()
                P = (np.eye(2) - K @ H) @ P
            g_est, rate_est = xh

            u = max(0.0, KP * (g_est - TARGET) + KD * rate_est)    # P + D controller
            if suspend_below is not None and g_est < suspend_below:
                u = 0.0                                   # safety rule 1
            if x_max is not None and X_est > x_max:
                u = 0.0                                   # safety rule 2

        x = step(minute, x, u)
        glucose.append(x[0])
        # update the insulin estimate with the same equations as the model
        I_est = I_est + (-n * (I_est - Ib) + u)
        X_est = X_est + (-p2 * X_est + p3 * (I_est - Ib))
        action.append(X_est)
    return np.array(glucose), np.array(action)


def metrics(G):
    return (G.max(), G.min(),
            np.mean((G >= 70) & (G <= 180)) * 100,
            np.mean(G < 70) * 100,
            np.mean(G > 180) * 100)


results_dir = Path(__file__).resolve().parent.parent / "results"
results_dir.mkdir(exist_ok=True)

versions = [("no safety layer", None, None),
            ("suspend if glucose < 80", 80, None),
            ("insulin action cap 0.006", None, 0.006),
            ("insulin action cap 0.005", None, 0.005),
            ("insulin action cap 0.004", None, 0.004)]

print(f"P + D controller with Kalman filter (Q = {Q_SCALE}), average of 30 runs")
print("noise sd  safety layer                peak    lowest  in range  below 70  above 180")
for noise_sd in [3, 6, 10]:
    for name, susp, xmax in versions:
        peak, low, inr, below, above = np.mean(
            [metrics(simulate(noise_sd, s, susp, xmax)[0]) for s in range(30)], axis=0)
        print(f"{noise_sd:<9} {name:<27} {peak:<7.1f} {low:<7.1f} {inr:<9.1f} {below:<9.1f} {above:.1f}")

# ---- Plot: noise sd 10, one noise sequence ----
G_none, X_none = simulate(10, 1)
G_cap, X_cap = simulate(10, 1, x_max=0.005)
t = np.arange(T_END)

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(9, 7), sharex=True)
ax1.plot(t, G_none, label="no safety layer")
ax1.plot(t, G_cap, label="insulin action cap 0.005")
ax1.axhspan(70, 180, alpha=0.1)
ax1.axhline(70, color="red", linewidth=0.8, linestyle="--")
ax1.set_ylabel("true glucose (mg/dL)")
ax1.set_title("Noise sd 10: effect of the insulin action cap")
ax1.legend()
ax1.grid(True)

ax2.plot(t, X_none * 1000, label="no safety layer")
ax2.plot(t, X_cap * 1000, label="insulin action cap 0.005")
ax2.axhline(5.0, color="black", linewidth=1, linestyle=":", label="cap = 0.005 (x1000 = 5)")
ax2.set_ylabel("estimated insulin action\nX x 1000")
ax2.set_xlabel("time (min)")
ax2.legend()
ax2.grid(True)
ax2.xaxis.set_major_locator(MultipleLocator(60))

fig.tight_layout()
fig.savefig(results_dir / "safety_layer.png", dpi=150)
print("Saved", results_dir / "safety_layer.png")
plt.show()