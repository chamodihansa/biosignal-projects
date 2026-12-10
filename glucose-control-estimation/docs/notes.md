# Open-loop experiments: Bergman minimal model

Base settings: meal = 3.0, insulin dose = 2.0, p3 = 5e-5.

## Base case
- No insulin: peak = 156.5 mg/dL at 79 min, lowest = 90.0 mg/dL at 0 min
- With insulin bolus (dose 2.0): peak = 151.4 mg/dL at 72 min, lowest = 86.3 mg/dL at 185 min

## Experiment 1: bigger insulin dose (meal = 3.0, p3 = 5e-5)
Curve read: with insulin, lowest glucose.

| Insulin dose | Lowest glucose (mg/dL) | Below 70? |
| 2.0          | 86.3                   | No        |
| 4.0          | 78.1                   | No        |
| 6.0          | 69.6                   | Just barely (about 0.4 below 70) |
| 8.0          | 62.4                   | Yes, clearly |

Finding: a larger dose gives a deeper dip. A dose of 6.0 reaches the hypoglycemia limit of 70 mg/dL, and 8.0 goes clearly below it.

## Experiment 2: bigger meal (insulin = 2.0, p3 = 5e-5)

| Meal size | Curve        | Peak glucose (mg/dL) |
| 3.0       | no insulin   | 156.5                |
| 5.0       | no insulin   | 200.8                |
| 5.0       | with insulin | 193.6                |

Finding: a bigger meal raises the peak by about 44 mg/dL. The insulin lowers the peak by only about 7 mg/dL, because its effect arrives late.

## Experiment 3: less sensitive body (meal = 3.0, insulin = 2.0)
Curve read: with insulin, lowest glucose.

| p3   | Lowest glucose (mg/dL) | Time of lowest (min) |
| 5e-5 | 86.3                   | 185                  |
| 2e-5 | 89.5                   | 245                  |

Finding: a smaller p3 (less insulin sensitivity) gives a shallower dip, and it comes later.

## Key question 1
Why does glucose keep dropping long after the insulin injection has stopped?

Glucose keeps dropping after the insulin dose stops because the insulin's effect on the cells (X) lasts longer than the insulin level in the blood (I). The blood clears the insulin quickly, but the cells' response fades slowly, so glucose continues to be taken up until X is close to zero.

## Key question 2
Why could giving more insulin at minute 90 be a problem?

At minute 90, glucose is still high because of the delay. A controller that
gives more insulin does not know that insulin action X is still at its peak.
The two doses add up, so glucose can fall too low and reach hypoglycemia.
This is called insulin stacking.

Test: with a second dose (2.0) at minute 90, the lowest glucose was 75.5 mg/dL
(compared with 86.3 mg/dL with one dose).

## Phase 2, Step 1: Proportional (P) controller
Settings: meal size 5.0, target 90 mg/dL, controller rule: insulin = Kp x (glucose - target), never negative.

| Kp    | Peak (mg/dL) | Lowest (mg/dL) | Time in range (70-180) |
| 0     | 200.8        | 90.0           | 93.8 %                 |
| 0.005 | 190.8        | 82.1           | 96.0 %                 |
| 0.01  | 183.1        | 74.4           | 97.8 %                 |
| 0.015 | 176.9        | 68.8           | 95.3 %                 |
| 0.02  | 171.7        | 64.7           | 90.2 %                 |
| 0.05  | 151.5        | 52.7           | 82.7 %                 |
| 0.1   | 134.5        | 47.0           | 79.7 %                 |

Finding: Kp = 0.01 gives the best time in range (97.8 %). A larger Kp lowers the
peak but pushes the lowest glucose below 70 mg/dL, because insulin action X
keeps working after the controller stops. A P-only controller cannot remove
both the high peak and the low dip.

## Phase 2, Step 2: P + D controller
Settings: meal size 5.0, target 90 mg/dL, Kp = 0.01, rate of change taken from the model (noise-free).

| Kd          | Peak (mg/dL) | Lowest (mg/dL) | Time in range| Time below 70 |
| 0 (P only)  | 183.1        | 74.4           | 97.8 %       | 0.0 %         |
| 0.2         | 171.1        | 79.4           | 100.0 %      | 0.0 %         |
| 0.5         | 158.5        | 79.1           | 100.0 %      | 0.0 %         |
| 1.0         | 145.1        | 76.0           | 100.0 %      | 0.0 %         |

Finding: adding D lowers the peak and keeps the lowest value above 70.
D reduces the insulin when glucose is falling, which limits insulin stacking.
Very large Kd lowers the lowest value again, so Kd about 0.2 to 0.5 is best here.

Caution: the derivative here is exact. A real CGM signal is noisy and D amplifies
noise, so this result is a best case. It will be tested again in Phase 3.

## Phase 2, Step 3: PID controller (adding the I part)
Settings: meal size 5.0, target 80 mg/dL, Kp = 0.01, Kd = 0.5, simulated for 1200 min.

| Ki        | Peak (mg/dL) | Lowest (mg/dL) | Time in range | Final glucose (mg/dL) |
| 0 (P + D) | 155.4        | 77.7           | 100.0 %       | 85.6                  |
| 1e-5      | 155.3        | 77.5           | 100.0 %       | 82.5                  |
| 5e-5      | 154.6        | 75.7           | 100.0 %       | 79.6                  |
| 1e-4      | 153.7        | 70.2           | 100.0 %       | 80.0                  |

Finding: P + D alone settles 5.6 mg/dL above the target (steady-state error).
The I part removes this error, but a larger Ki lowers the minimum glucose
(70.2 at Ki = 1e-4), so Ki must stay small. The accumulated error is not allowed
to go below zero (anti-windup).

## Phase 3: Realistic CGM sensor
Settings: meal size 5.0, target 90 mg/dL, Kp = 0.01, sensor lag 8 min,
a reading every 5 min, Gaussian noise (assumed values, to be checked against
Bequette 2010). Each row is the average of 30 runs with different noise.

| Noise sd | Kd         | Peak  | Lowest | In range | Below 70 |
| 0        | 0 (P only) | 188.8 | 71.1   | 96.7 %   | 0.0 %    |
| 0        | 0.5 (P + D)| 168.4 | 73.8   | 100.0 %  | 0.0 %    |
| 3        | 0          | 188.5 | 71.2   | 96.7 %   | 0.0 %    |
| 3        | 0.5        | 166.1 | 72.8   | 100.0 %  | 0.0 %    |
| 6        | 0          | 188.1 | 71.2   | 96.7 %   | 0.0 %    |
| 6        | 0.5        | 161.8 | 67.5   | 78.6 %   | 21.4 %   |
| 10       | 0          | 187.6 | 71.2   | 96.7 %   | 0.1 %    |
| 10       | 0.5        | 154.9 | 58.1   | 22.5 %   | 77.5 %   |

Finding: the P-only controller is almost unaffected by noise. The P + D
controller loses safe behaviour between noise sd 3 and 6, because the derivative
amplifies the noise, and the non-negative insulin limit delivers the upward noise
spikes but cuts the downward ones, so on average too much insulin is given.
A lower peak with noise is not an improvement: it comes from excess insulin.

## Phase 4: Kalman filter inside the controller
Settings: meal size 5.0, target 90 mg/dL, P + D controller (Kp = 0.01, Kd = 0.5),
sensor lag 8 min, a reading every 5 min (assumed values). Average of 30 runs.
The controller uses either the raw reading and raw derivative, or the Kalman
filter's glucose and rate estimates. Q is the filter's process noise setting.

| Noise sd | Method         | Lowest | In range | Below 70 |
| 0        | raw derivative | 73.8   | 100.0 %  | 0.0 %    |
| 0        | Kalman Q=0.01  | 72.1   | 100.0 %  | 0.0 %    |
| 0        | Kalman Q=0.1   | 73.8   | 100.0 %  | 0.0 %    |
| 0        | Kalman Q=0.3   | 74.2   | 100.0 %  | 0.0 %    |
| 3        | raw derivative | 72.8   | 100.0 %  | 0.0 %    |
| 3        | Kalman Q=0.01  | 68.8   | 95.4 %   | 4.6 %    |
| 3        | Kalman Q=0.1   | 72.1   | 100.0 %  | 0.0 %    |
| 3        | Kalman Q=0.3   | 72.9   | 100.0 %  | 0.0 %    |
| 6        | raw derivative | 67.5   | 78.6 %   | 21.4 %   |
| 6        | Kalman Q=0.01  | 65.9   | 91.4 %   | 8.5 %    |
| 6        | Kalman Q=0.1   | 70.3   | 98.6 %   | 1.4 %    |
| 6        | Kalman Q=0.3   | 71.5   | 99.6 %   | 0.4 %    |
| 10       | raw derivative | 58.1   | 22.5 %   | 77.5 %   |
| 10       | Kalman Q=0.01  | 63.7   | 88.8 %   | 10.5 %   |
| 10       | Kalman Q=0.1   | 68.6   | 95.3 %   | 4.7 %    |
| 10       | Kalman Q=0.3   | 70.1   | 97.7 %   | 2.3 %    |

Findings:
- With noisy sensors (sd 6 and 10) the Kalman filter greatly reduces time below 70
  (at sd 10: 77.5 % to 2.3 % with Q = 0.3).
- With low noise (sd 3) a heavily smoothing filter (Q = 0.01) is worse than the raw
  derivative, because its delay (about 15 min in the demo) lets insulin stack.
- A larger Q (less smoothing, less delay) gave better control at every noise level
  tested, although Q = 0.01 gave the lowest estimation error in the open-loop demo.
  The filter that estimates best is not the filter that controls best.
- Some hypoglycemia remains at high noise (2.3 % at sd 10), which motivates the
  safety layer (Phase 5).

  ## Phase 5: Safety layer
Settings: meal size 5.0, target 90 mg/dL, P + D controller (Kp = 0.01, Kd = 0.5)
with Kalman filter (Q = 0.3), sensor lag 8 min, a reading every 5 min (assumed
values). Average of 30 runs. Rule 1: no insulin if estimated glucose < 80.
Rule 2: no insulin if the estimated insulin action X (calculated by the controller
from its own delivered doses, using the model equations) is above a cap.

| Noise sd | Safety layer | Peak  |Lowest| In range | Below 70 | Above 180 |
| 3        | none         | 167.6 | 72.9 | 100.0    | 0.0      | 0.0       |
| 3        | suspend < 80 | 167.6 | 72.9 | 100.0    | 0.0      | 0.0       |
| 3        | cap 0.006    | 173.6 | 82.1 | 100.0    | 0.0      | 0.0       |
| 3        | cap 0.005    | 176.8 | 82.2 | 100.0    | 0.0      | 0.0       |
| 3        | cap 0.004    | 179.8 | 82.2 | 99.3     | 0.0      | 0.7       |
| 6        | none         | 168.0 | 71.5 | 99.6     | 0.4      | 0.0       |
| 6        | suspend < 80 | 168.0 | 71.5 | 99.6     | 0.4      | 0.0       |
| 6        | cap 0.006    | 174.2 | 79.8 | 100.0    | 0.0      | 0.0       |
| 6        | cap 0.005    | 176.3 | 79.9 | 100.0    | 0.0      | 0.0       |
| 6        | cap 0.004    | 180.3 | 80.2 | 99.1     | 0.0      | 0.9       |
| 10       | none         | 168.4 | 70.1 | 97.7     | 2.3      | 0.0       |
| 10       | suspend < 80 | 168.4 | 70.1 | 97.8     | 2.2      | 0.0       |
| 10       | cap 0.006    | 174.2 | 77.8 | 100.0    | 0.0      | 0.0       |
| 10       | cap 0.005    | 176.7 | 78.2 | 99.9     | 0.0      | 0.1       |
| 10       | cap 0.004    | 180.5 | 79.0 | 99.0     | 0.0      | 1.0       |

Findings:
- Rule 1 (suspend when glucose is low) had almost no effect, because the controller
  already gives zero insulin when glucose is below the target. The danger is insulin
  that was given earlier and is still acting.
- Rule 2 (cap on estimated insulin action) removed all time below 70 and raised the
  lowest glucose by 8 to 10 mg/dL at every noise level.
- The cost is a higher peak (about +9 mg/dL at cap 0.005). A cap of 0.004 is too
  low: the peak reaches 180 and 0.7 to 1.0 % of the time is above 180.
- The cap cannot remove insulin that was already delivered, so the estimated action
  can overshoot the cap for a few minutes before it falls.
- Caps 0.006 and 0.005 both work; 0.005 is kept for a larger margin above 70.
- Limitation: the controller assumes it knows the patient's insulin parameters
  exactly. This is tested in Phase 6.

  ## Phase 6: Population test (50 virtual patients)
Each patient has its own insulin sensitivity (x0.5 to x2), other insulin parameters
(x0.7 to x1.4) and meal size (3 to 7). The controller always assumes the nominal
patient, including the cap's insulin action estimate. Sensor lag 8 min, a reading
every 5 min (assumed values). Same 50 patients and same noise for every controller.

| Noise sd | Controller     | Patients <70 | Worst lowest | Mean in range | Mean below 70 | Mean peak | Patients >180 |
| 6        | raw derivative | 29           | 50.6         | 60.5          | 39.0          | 159.4     | 8             |
| 6        | Kalman filter  | 23           | 50.3         | 92.6          | 6.7           | 165.7     | 10            |
| 6        | Kalman + cap   | 0            | 70.8         | 98.4          | 0.0           | 173.7     | 15            |
| 10       | raw derivative | 41           | 40.2         | 40.6          | 59.1          | 152.4     | 6             |
| 10       | Kalman filter  | 24           | 46.7         | 90.0          | 9.3           | 166.3     | 12            |
| 10       | Kalman + cap   | 4            | 67.2         | 97.7          | 0.7           | 174.0     | 16            |

Findings:
- Across 50 patients, the Kalman filter reduced the number of patients going below
  70 mg/dL (noise sd 10: 41 to 24), and the cap reduced it further (24 to 4).
  At noise sd 6 no patient went below 70 with the cap.
- The single-patient result in Phase 4 was too optimistic: at noise sd 6 the
  Kalman controller had 0.4 % of time below 70 on the nominal patient, but 23 of 50
  patients went below 70.
- The cap still worked although the controller's insulin action estimate used
  nominal parameters that were wrong for most patients.
- The cost is a higher peak: the number of patients above 180 mg/dL rose from 6
  (raw) to 12 (Kalman) to 16 (Kalman + cap) at noise sd 10.
- Limitations: patient variations, noise, sensor lag and the single meal are
  assumed; controller gains were tuned on the nominal patient only.