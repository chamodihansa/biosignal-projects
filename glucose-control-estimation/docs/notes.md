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