<h1 align="center">🧠 EEG Motor Imagery Baseline</h1>
<p align="center"><b>Imagined left vs right fist classification using CSP (feature extraction) + LDA (classifier) on PhysioNet EEGBCI</b></p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/MNE-EEG%20Processing-orange" alt="MNE">
  <img src="https://img.shields.io/badge/scikit--learn-CSP%20%2B%20LDA-F7931E?logo=scikitlearn&logoColor=white" alt="scikit-learn">
  <img src="https://img.shields.io/badge/Subjects-10-blue" alt="Subjects">
  <img src="https://img.shields.io/badge/Mean%20accuracy-0.62-brightgreen" alt="Accuracy">
</p>

> [!NOTE]
> This is a baseline for a larger EEG-based BCI project. CSP and LDA are
> fitted only on training trials in each cross-validation fold. Filtering,
> bad channel detection and ICA do not use labels and were applied to the
> full recording before cross-validation; see Limitations.

---

## 📊 Dataset
- PhysioNet EEGBCI, subjects 1-10, 64 channels, 160 Hz
- Runs 4, 8, 12 (imagined left/right fist)
- 45 epochs per subject (15 per run), 0-2 s after each cue
  (T1 = left, T2 = right)

## 🔧 Pipeline
1. 60 Hz notch filter
2. 1 Hz high-pass filter
3. Bad channel detection with PyPREP (RANSAC), then interpolation
4. Average reference
5. ICA (20 components), blink components removed using Fp1/Fp2 as proxy
6. 8-30 Hz band-pass (mu and beta rhythms)
7. Epoching (0-2 s)
8. CSP (4 components, Ledoit-Wolf regularisation) + LDA

CSP is inside a scikit-learn `Pipeline`, so it is refitted on training
trials only in every fold. This avoids leakage from CSP and LDA fitting
steps.

## 🧪 Evaluation
- Repeated stratified 5-fold CV (10 repeats)
- Leave-one-run-out CV (train on 2 runs, test on the 3rd), a stricter
  test that is closer to real use
- Permutation test (200 permutations) for subject 1

## 📈 Results

| Metric | Accuracy |
|---|---|
| Repeated 5-fold CV (mean over 10 subjects) | 0.62 |
| Leave-one-run-out (mean over 10 subjects) | 0.61 |
| Chance level | 0.50 |

Subject 1: repeated CV 0.73 +/- 0.18, leave-one-run-out 0.64 +/- 0.08,
permutation test p = 0.005 (chance ~0.50). With 200 permutations,
0.005 is the smallest p-value possible.

| Subject | Bad channels | ICA removed | Repeated CV | Leave-one-run-out |
|---|---|---|---|---|
| 1 | 8 | 1 | 0.73 | 0.64 |
| 2 | 7 | 2 | 0.53 | 0.51 |
| 3 | 13 | 0 | 0.53 | 0.56 |
| 4 | 10 | 2 | 0.53 | 0.56 |
| 5 | 23 | 1 | 0.58 | 0.62 |
| 6 | 8 | 1 | 0.48 | 0.56 |
| 7 | 6 | 1 | 0.95 | 0.96 |
| 8 | 12 | 0 | 0.62 | 0.60 |
| 9 | 14 | 1 | 0.66 | 0.64 |
| 10 | 4 | 1 | 0.56 | 0.44 |

![Accuracy per subject](accuracy_per_subject.png)

Full numbers (including standard deviations) are in [results.csv](results.csv).

### Effect of preprocessing
Power spectrum of subject 1 before and after preprocessing
(the 60 Hz line is removed):

![PSD before](psd_before.png)
![PSD after](psd_after.png)

## 💬 Discussion
- Accuracy varies a lot between subjects. Subject 7 is far above chance
  (about 0.95 in both evaluations), subjects 1 and 9 reach roughly
  0.64-0.73, and subjects 2, 3, 4, 6 and 10 stay close to chance
  (0.44-0.56). This is typical of motor imagery BCI, where some users
  produce weak or inconsistent mu/beta patterns ("BCI illiteracy").
- With only 45 trials per subject, small differences from 0.50 are not
  meaningful. Subject 10's leave-one-run-out accuracy of 0.44 is within
  the noise expected at this sample size.
- Leave-one-run-out accuracy (0.61) is very close to repeated 5-fold CV
  (0.62) on average. Individual subjects differ in both directions
  (e.g. subject 1 drops from 0.73 to 0.64, subject 6 rises from 0.48 to
  0.56), but these differences are within the standard deviations, so no
  strong conclusion can be drawn with 45 trials per subject.
- PyPREP flagged between 4 and 23 of 64 channels per subject (subject 5:
  23). Interpolating this many channels removes spatial information and
  may hurt CSP, so the bad channel criteria are worth tuning.
> [!WARNING]
> **Limitations:** only 45 trials per subject, no subject-independent
> evaluation, no hyperparameter tuning, and bad channel detection and ICA
> were run on the full recording rather than inside the CV folds.

## ▶️ How to run
```bash
pip install -r requirements.txt
```
Open the notebook (`.ipynb` file in this folder) in Google Colab or Jupyter
and run all cells. The dataset downloads automatically through MNE.

## 🚀 Next steps
- Filter-bank CSP and Riemannian (tangent space) features
- EEGNet and graph neural network models
- Cross-subject evaluation

## 📚 References
1. Schalk G, McFarland DJ, Hinterberger T, Birbaumer N, Wolpaw JR. BCI2000: a general-purpose brain-computer interface (BCI) system. IEEE Trans Biomed Eng 2004;51(6):1034-1043.
2. Goldberger AL, et al. PhysioBank, PhysioToolkit, and PhysioNet: components of a new research resource for complex physiologic signals. Circulation 2000;101(23):e215-e220.
3. Gramfort A, et al. MEG and EEG data analysis with MNE-Python. Front Neurosci 2013;7:267.
4. Appelhoff S, et al. PyPREP: a Python implementation of the preprocessing pipeline (PREP) for EEG data. 2022.
5. Bigdely-Shamlo N, Mullen T, Kothe C, Su KM, Robbins KA. The PREP pipeline: standardized preprocessing for large-scale EEG analysis. Front Neuroinform 2015;9:16.
6. Ramoser H, Müller-Gerking J, Pfurtscheller G. Optimal spatial filtering of single trial EEG during imagined hand movement. IEEE Trans Rehabil Eng 2000;8(4):441-446.
7. Blankertz B, Tomioka R, Lemm S, Kawanabe M, Müller KR. Optimizing spatial filters for robust EEG single-trial analysis. IEEE Signal Process Mag 2008;25(1):41-56.
8. Pedregosa F, et al. Scikit-learn: machine learning in Python. J Mach Learn Res 2011;12:2825-2830.

