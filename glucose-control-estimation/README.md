# Glucose Control with State Estimation

Closed-loop glucose control for Type 1 diabetes, using the Bergman minimal
model, a PID controller, a Kalman filter estimator and a safety layer,
tested on virtual patients.

**Status:** work in progress (Phase 1 of 7 complete)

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

## How to run
    pip install -r requirements.txt
    python src/open_loop.py

## Roadmap
- [x] Phase 1: patient model (open loop)
- [ ] Phase 2: PID controller
- [ ] Phase 3: CGM sensor model
- [ ] Phase 4: Kalman filter
- [ ] Phase 5: safety layer
- [ ] Phase 6: virtual patient population test
- [ ] Phase 7: metrics and report

## References
See docs/references.md

## Limitations
Simulation only. The model parameters are illustrative, and this is not
for clinical use.

The model uses simplified insulin dynamics, which are faster than real
subcutaneous insulin (peak action about 90 minutes, effect lasting several
hours, per Bequette 2012).