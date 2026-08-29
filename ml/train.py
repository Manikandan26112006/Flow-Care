import os
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score, accuracy_score
from generate_dataset import generate_hospital_dataset

def train_hospital_models():
    data_dir = os.path.join(os.path.dirname(__file__), "data")
    csv_path = os.path.join(data_dir, "synthetic_hospital_flow.csv")
    models_dir = os.path.join(os.path.dirname(__file__), "models")
    os.makedirs(models_dir, exist_ok=True)

    if not os.path.exists(csv_path):
        generate_hospital_dataset(csv_path)

    df = pd.read_csv(csv_path)

    # Keep the department as a categorical model feature.
    df_encoded = pd.get_dummies(df, columns=["department"], drop_first=False)

    feature_cols = [c for c in df_encoded.columns if c not in ["actual_wait_mins", "is_bottleneck"]]
    
    X = df_encoded[feature_cols]
    y_reg = df_encoded["actual_wait_mins"]
    y_clf = df_encoded["is_bottleneck"]

    X_train, X_test, y_reg_train, y_reg_test, y_clf_train, y_clf_test = train_test_split(
        X, y_reg, y_clf, test_size=0.2, random_state=42
    )

    print("[ML Trainer] Training Wait Time Regressor...")
    reg_model = RandomForestRegressor(n_estimators=100, max_depth=12, random_state=42)
    reg_model.fit(X_train, y_reg_train)
    
    y_reg_pred = reg_model.predict(X_test)
    r2 = r2_score(y_reg_test, y_reg_pred)
    mae = mean_absolute_error(y_reg_test, y_reg_pred)
    print(f"[ML Trainer] Wait Time Regressor -> R2: {r2:.4f}, MAE: {mae:.2f} mins")

    print("[ML Trainer] Training Bottleneck Risk Classifier...")
    clf_model = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42)
    clf_model.fit(X_train, y_clf_train)

    y_clf_pred = clf_model.predict(X_test)
    acc = accuracy_score(y_clf_test, y_clf_pred)
    print(f"[ML Trainer] Bottleneck Classifier -> Accuracy: {acc:.4f}")

    # Save models and feature list
    joblib.dump(reg_model, os.path.join(models_dir, "wait_time_model.pkl"))
    joblib.dump(clf_model, os.path.join(models_dir, "bottleneck_model.pkl"))
    joblib.dump(feature_cols, os.path.join(models_dir, "feature_columns.pkl"))

    print(f"[ML Trainer] Saved models to {models_dir}")

if __name__ == "__main__":
    train_hospital_models()
