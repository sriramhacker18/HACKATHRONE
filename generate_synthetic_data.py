import os
import pandas as pd
import numpy as np
from datetime import datetime

DATA_PATH = 'health_data.csv'
BACKUP_PATH = 'health_data_backup.csv'

# Make a backup if not already present
if not os.path.exists(BACKUP_PATH):
    if os.path.exists(DATA_PATH):
        os.replace(DATA_PATH, BACKUP_PATH)
        print(f'Backup created at {BACKUP_PATH}')
    else:
        # create small initial dataset if missing
        df_init = pd.DataFrame({
            'age':[45,30,54,40],
            'bmi':[27.8,25.4,29.5,22.3],
            'glucose':[160,90,170,100],
            'cholesterol':[210,180,200,190],
            'blood_pressure':[120,110,140,115],
            'diabetes':[1,0,1,0],
            'heart_disease':[0,0,1,0]
        })
        df_init.to_csv(BACKUP_PATH, index=False)
        print('Initial backup created')

# load backup as base
df = pd.read_csv(BACKUP_PATH)

# Ensure target columns exist
extra_targets = ['stroke','hypertension','kidney_disease','liver_disease','cancer']
for t in extra_targets:
    if t not in df.columns:
        df[t] = 0

# We'll generate N synthetic records based on distributions from existing data
N = 400
np.random.seed(42)
ages = np.clip(np.random.normal(loc=df['age'].mean(), scale=12, size=N).astype(int), 18, 90)
bmis = np.clip(np.random.normal(loc=df['bmi'].mean(), scale=4, size=N), 15, 50)
glucoses = np.clip(np.random.normal(loc=df['glucose'].mean(), scale=30, size=N), 50, 300)
chols = np.clip(np.random.normal(loc=df['cholesterol'].mean(), scale=30, size=N), 100, 400)
bps = np.clip(np.random.normal(loc=df['blood_pressure'].mean(), scale=12, size=N), 80, 200)

rows = []
for i in range(N):
    age = int(ages[i])
    bmi = round(float(bmis[i]),1)
    glucose = int(glucoses[i])
    cholesterol = int(chols[i])
    bp = int(bps[i])

    # simple heuristic label rules to create signal
    diabetes = 1 if (glucose > 140 or (bmi>30 and glucose>120)) else 0
    heart = 1 if (cholesterol > 220 or bp > 140 or (age > 60 and bmi>28)) else 0
    stroke = 1 if (bp > 150 or (age>65 and cholesterol>240)) else 0
    hypertension = 1 if (bp > 130 or age>55) else 0
    kidney = 1 if (glucose>180 or (age>65 and bp>140)) else 0
    liver = 1 if (bmi>32 or cholesterol>260) else 0
    cancer = 1 if (age>65 and bmi>28 and cholesterol>240) else 0

    rows.append({
        'age': age,
        'bmi': bmi,
        'glucose': glucose,
        'cholesterol': cholesterol,
        'blood_pressure': bp,
        'diabetes': diabetes,
        'heart_disease': heart,
        'stroke': stroke,
        'hypertension': hypertension,
        'kidney_disease': kidney,
        'liver_disease': liver,
        'cancer': cancer
    })

new_df = pd.DataFrame(rows)

# Combine backup base (which may have some rows) with new synthetic data
combined = pd.concat([df, new_df], ignore_index=True)

# Ensure minimum positive examples per additional target to avoid stratify/split errors
min_positive = 20
targets = ['stroke','hypertension','kidney_disease','liver_disease','cancer']
for t in targets:
    if t not in combined.columns:
        combined[t] = 0
    pos_count = int((combined[t] == 1).sum())
    if pos_count < min_positive:
        # compute a simple risk score to pick likely positives
        # compute normalized score components safely
        def norm(s):
            rng = s.max() - s.min()
            if rng <= 0:
                return s * 0.0
            return (s - s.min()) / (rng + 1e-6)

        score = (
            norm(combined['glucose']) * 0.35 +
            norm(combined['blood_pressure']) * 0.25 +
            norm(combined['age']) * 0.15 +
            norm(combined['cholesterol']) * 0.15 +
            norm(combined['bmi']) * 0.10
        )
        candidates = combined[combined[t] == 0].copy()
        candidates['score'] = score.loc[candidates.index]
        candidates = candidates.sort_values('score', ascending=False)
        needed = min_positive - pos_count
        to_flip = candidates.head(needed).index.tolist()
        combined.loc[to_flip, t] = 1
        print(f'Balanced target {t}: flipped {len(to_flip)} rows to positive (now {min_positive})')

combined.to_csv(DATA_PATH, index=False)
print(f'Wrote augmented dataset to {DATA_PATH} with {len(combined)} rows')
