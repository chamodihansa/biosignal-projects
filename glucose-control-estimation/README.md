# Glucose Control with State Estimation

Closed-loop glucose control for Type 1 diabetes, using the Bergman minimal
model, a PID controller, a Kalman filter estimator and a safety layer,
tested on virtual patients.

![Block diagram](results/block_diagram.png)

**Status:** work in progress (Phase 2 of 7 complete)

## Problem
Glucose control is hard in Type 1 diabetes, because the body no longer produces
insulin, so patients must inject it to regulate their blood glucose. Control
means balancing high and low glucose, and the risks are not equal: a drop of
50 mg/dL from 100 mg/dL is more dangerous than a rise of 50 mg/dL. The task is
also difficult because insulin acts with a delay, so earlier doses keep
lowering glucose after they are given.

## Phase 1: Open-loop patient model
The patient is modelled with the Bergman minimal model (3 states):
glucose G, insulin action X, and plasma insulin I.

![Open-loop response](results/open_loop.png)
![Insulin I vs insulin action X](results/states.png)

**Findings** (meal = 3.0, insulin dose = 2.0, p3 = 5e-5):
- Peak glucose without insulin: 156.5 mg/dL
- Lowest glucose with insulin: 86.3 mg/dL, at minute 185
- A dose of about 6.0 reaches the 70 mg/dL hypoglycemia limit
- Insulin level I returns to near its basal level by about minute 100, but
  insulin action X peaks near minute 87 and fades slowly, so glucose keeps
  falling and is lowest at minute 185

  ## Phase 2: PID controller
The controller sets the insulin rate from the glucose error (glucose - target),
and insulin can never be negative. Tested with a large meal (size 5.0), where
glucose reaches 200.8 mg/dL without control.

![P controller](results/p_controller.png)
![P + D controller](results/pd_controller.png)
![PID controller](results/pid_controller.png)

**Findings:**
- **P only:** Kp = 0.01 gives the best time in range (97.8 %). A larger Kp lowers
  the peak but pushes the lowest glucose below 70 mg/dL (64.7 at Kp = 0.02),
  because insulin action X keeps working after the controller stops.

- **P + D** (Kp = 0.01, Kd = 0.5): peak 158.5 mg/dL, lowest 79.1 mg/dL, 100 % in
  range. D reduces insulin while glucose is falling, which limits insulin stacking.

- **P + I + D** (target 80 mg/dL): P + D alone settles 5.6 mg/dL above the target
  (steady-state error). Ki = 5e-5 removes it (final glucose 79.6), but a larger
  Ki lowers the minimum (70.2 at Ki = 1e-4). The accumulated error is clamped at
  zero (anti-windup).

  ## Phase 3: Realistic CGM sensor
The controller now sees a sensor reading instead of the true glucose: 8 min lag,
a reading every 5 min, and Gaussian noise (assumed values, not yet checked
against a real CGM).

![Sensor noise](results/sensor_noise.png)

**Finding:** the P-only controller is almost unaffected by noise, but the P + D
controller loses safe behaviour between noise sd 3 and 6 mg/dL (time below 70
mg/dL: 0 % at sd 3, 21.4 % at sd 6, 77.5 % at sd 10). The derivative amplifies noise,
and because insulin cannot be negative, the upward noise spikes are delivered and
the downward ones are cut off.

## Phase 4: Kalman filter
A two-state Kalman filter (glucose and its rate) gives the controller a smoothed
glucose and a smoothed rate.

![Kalman demo](results/kalman_demo.png)
![Closed loop with Kalman filter](results/closed_loop_kalman.png)

**Findings:**
- On its own, the filter cut the rate error from 1.43 to 0.61 mg/dL/min (noise sd 6).
- Inside the controller at noise sd 10, time below 70 mg/dL fell from 77.5 % to
  2.3 % (Q = 0.3).
- The filter setting that estimated best (Q = 0.01) controlled worst, because its
  delay (about 15 min) lets insulin stack. A larger Q (less smoothing) gave better
  control at every noise level tested.

## Phase 5: Safety layer
Two rules were tested after the controller. Rule 1 (stop insulin if estimated
glucose < 80) had almost no effect. Rule 2 (stop insulin if the estimated insulin
action, calculated from the controller's own delivered doses, exceeds a cap) removed
all time below 70 mg/dL at noise sd 3, 6 and 10, with a cap of 0.005.

![Safety layer](results/safety_layer.png)

**Finding:** the cap raised the lowest glucose by 8 to 10 mg/dL and raised the peak
by about 9 mg/dL (noise sd 10: lowest 70.1 to 78.2, peak 168.4 to 176.7). A cap of
0.004 was too low (up to 1.0 % of time above 180 mg/dL).

## Phase 6: Population test
50 virtual patients with different insulin sensitivity (x0.5 to x2), other insulin
parameters (x0.7 to x1.4) and meal size (3 to 7). The controller always assumes the
nominal patient.

![Population test](results/population_test.png)

| Noise sd | Controller     | Patients below 70 mg/dL (of 50) | Worst lowest | Patients above 180 mg/dL |
| 6        | raw derivative | 29                              | 50.6         | 8                        |
| 6        | Kalman filter  | 23                              | 50.3         | 10                       |
| 6        | Kalman + cap   | 0                               | 70.8         | 15                       |
| 10       | raw derivative | 41                              | 40.2         | 6                        |
| 10       | Kalman filter  | 24                              | 46.7         | 12                       |
| 10       | Kalman + cap   | 4                               | 67.2         | 16                       |

**Findings:** state estimation and the insulin action cap reduced the number of
patients with hypoglycemia, at the cost of higher peaks. A single-patient result
(Phase 4) was too optimistic: 23 of 50 patients went below 70 mg/dL with the Kalman
filter alone at noise sd 6.

## How to run
    pip install -r requirements.txt
    python src/open_loop.py

## Roadmap
- [x] Phase 1: patient model (open loop)
- [x] Phase 2: PID controller
- [x] Phase 3: CGM sensor model
- [x] Phase 4: Kalman filter
- [x] Phase 5: safety layer
- [x] Phase 6: virtual patient population test
- [ ] Phase 7: metrics and report

## References
See docs/references.md

## Limitations
Simulation only. The model parameters are illustrative, and this is not
for clinical use.

The model uses simplified insulin dynamics, which are faster than real
subcutaneous insulin (peak action about 90 minutes, effect lasting several
hours, per Bequette 2012).

Gains were tuned by hand on a single meal. The derivative uses the exact glucose
rate of change, so results are a best case; a noisy sensor is added in Phase 3.
The "no controller" baseline gets no insulin, and in this simplified model glucose
still returns to 90 mg/dL by itself, which real Type 1 diabetes does not do.

The sensor lag (8 min), sampling time (5 min) and noise levels are assumed values.
The safety layer assumes the controller knows the patient's insulin parameters
exactly. Only one meal and one patient parameter set have been tested so far.