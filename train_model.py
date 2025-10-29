import os
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report, roc_auc_score
import joblib
DATA_PATH = "health_data.csv"
MODEL_DIR = "models"

# Additional targets to train for. If these columns are missing in the
# dataset we will create a dummy column filled with zeros so training
# can complete (produces a trivial model) — replace with real labeled
# data to get meaningful models.
ADDITIONAL_TARGETS = [
    "stroke",
    "hypertension",
    "kidney_disease",
    "liver_disease",
    "cancer"
]

def load_data(path):
    df = pd.read_csv(path)
    df = df.dropna(how="all")
    num_cols = ["age","bmi","glucose","cholesterol","blood_pressure"]
    for c in num_cols:
        if c not in df.columns:
            raise ValueError(f"Dataset missing required column: {c}")
        df[c] = pd.to_numeric(df[c], errors='coerce')
        df[c].fillna(df[c].median(), inplace=True)
    # ensure base targets exist
    if "diabetes" not in df.columns:
        df["diabetes"] = 0
    if "heart_disease" not in df.columns:
        df["heart_disease"] = 0
    return df

def train_and_save(df):
    os.makedirs(MODEL_DIR, exist_ok=True)
    features = ["age","bmi","glucose","cholesterol","blood_pressure"]
    X = df[features].values
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    joblib.dump(scaler, os.path.join(MODEL_DIR, "scaler.joblib"))
    print("Saved scaler ->", os.path.join(MODEL_DIR, "scaler.joblib"))

    targets = ["diabetes", "heart_disease"] + ADDITIONAL_TARGETS

    for target in targets:
        if target not in df.columns:
            print(f"Target column '{target}' not found in data. Creating dummy 0 column.")
            df[target] = 0

        y = df[target].astype(int).values
        if len(np.unique(y)) > 1:
            Xtr, Xte, ytr, yte = train_test_split(X_scaled, y, test_size=0.2, random_state=42, stratify=y)
        else:
            Xtr, Xte, ytr, yte = train_test_split(X_scaled, y, test_size=0.2, random_state=42)
            print(f"Warning: Only one class in {target} target, skipping stratification")

        clf = RandomForestClassifier(n_estimators=200, random_state=42)
        clf.fit(Xtr, ytr)
        preds = clf.predict(Xte)
        print(f"{target} model report:")
        print(classification_report(yte, preds, zero_division=0))
        if hasattr(clf, 'predict_proba') and len(np.unique(yte)) > 1:
            probs = clf.predict_proba(Xte)[:,1]
            try:
                print("ROC AUC:", round(roc_auc_score(yte, probs),3))
            except Exception:
                pass

        model_name = f"{target}_model.joblib"
        joblib.dump(clf, os.path.join(MODEL_DIR, model_name))
        print(f"Saved {target} model ->", os.path.join(MODEL_DIR, model_name))
def main():
    if not os.path.exists(DATA_PATH):
        print(f"Error: {DATA_PATH} not found. Create a CSV with the columns described in the script.")
        return
    df = load_data(DATA_PATH)
    train_and_save(df)
if __name__ == "__main__":
    main()