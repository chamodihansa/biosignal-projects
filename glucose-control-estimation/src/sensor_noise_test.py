from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

# ---- Patient model (same as before) ----
p1, p2, p3, n = 0.03, 0.02, 5e-5, 0.09
Gb, Ib = 90.0, 7.0
TARGET = 90.0
MEAL_SIZE = 5.0
KP = 0.01

# ---- CGM sensor model (assumed values, to be checked against the literature) ----
SENSOR_LAG = 8.0       # minutes: sensor reading trails the true glucose
SAMPLE_TIME = 5        # minutes between sensor readings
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


def simulate(Kd, noise_sd, seed):
    rng = np.random.default_rng(seed)
    x = np.array([Gb, 0.0, Ib])
    G_lagged = Gb                      # glucose as seen through the sensor lag
    u, previous_reading = 0.0, None
    glucose = []
    for minute in range(T_END):
        G_lagged += (x[0] - G_lagged) / SENSOR_LAG
        if minute % SAMPLE_TIME == 0:  # the controller only acts when a reading arrives
            reading = G_lagged + rng.normal(0, noise_sd)
            rate = 0.0 if previous_reading is None else (reading - previous_reading) / SAMPLE_TIME
            previous_reading = reading
            u = max(0.0, KP * (reading - TARGET) + Kd * rate)
        x = step(minute, x, u)
        glucose.append(x[0])
    return np.array(glucose)


def metrics(G):
    return (G.max(), G.min(),
            np.mean((G >= 70) & (G <= 180)) * 100,
            np.mean(G < 70) * 100)


results_dir = Path(__file__).resolve().parent.parent / "results"
results_dir.mkdir(exist_ok=True)

# ---- Table: average over 30 random noise sequences ----
print(f"Sensor lag = {SENSOR_LAG:.0f} min, reading every {SAMPLE_TIME} min, Kp = {KP}")
print("noise sd  Kd    peak   lowest  in range  below 70   (average of 30 runs)")
for noise_sd in [0, 3, 6, 10]:
    for Kd in [0.0, 0.5]:
        avg = np.mean([metrics(simulate(Kd, noise_sd, s)) for s in range(30)], axis=0)
        print(f"{noise_sd:<9} {Kd:<5} {avg[0]:<6.1f} {avg[1]:<7.1f} {avg[2]:<9.1f} {avg[3]:.1f} %")

# ---- Plot: one noise sequence, true glucose ----
plt.figure(figsize=(9, 5))
cases = [(0.5, 0, "P + D, no noise"),
         (0.5, 6, "P + D, noise sd 6"),
         (0.5, 10, "P + D, noise sd 10"),
         (0.0, 10, "P only, noise sd 10")]
for Kd, noise_sd, label in cases:
    plt.plot(np.arange(T_END), simulate(Kd, noise_sd, seed=1), label=label)

plt.axhspan(70, 180, alpha=0.1, label="target range 70-180")
plt.axhline(70, color="red", linewidth=0.8, linestyle="--")
plt.xlabel("time (min)")
plt.ylabel("true glucose (mg/dL)")
plt.title("Effect of sensor noise on the controller")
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

plt.savefig(results_dir / "sensor_noise.png", dpi=150)
print("Saved", results_dir / "sensor_noise.png")
plt.show()