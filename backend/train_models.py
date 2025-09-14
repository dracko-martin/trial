import os
import pandas as pd
import numpy as np
import joblib
from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor, IsolationForest
from sklearn.preprocessing import StandardScaler

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data") 
MODEL_DIR = os.path.join(BASE_DIR, "backend", "ml", "ml_models")
os.makedirs(MODEL_DIR, exist_ok=True)


def load_csv(filename):
    path = os.path.join(DATA_DIR, filename)
    if not os.path.exists(path):
        print(f"⚠️ Missing file: {filename}")
        return None
    df = pd.read_csv(path)
    df.columns = [c.strip().lower() for c in df.columns]
    return df

def prep_coords(df):
    if df is None:
        return None
    df = df.copy()
    if "latitude" in df.columns:
        df["lat_r"] = pd.to_numeric(df["latitude"], errors="coerce").round(3)
    if "longitude" in df.columns:
        df["lon_r"] = pd.to_numeric(df["longitude"], errors="coerce").round(3)
    return df

def rename_val(df, patterns, newname):
    if df is None:
        return None
    for p in patterns:
        for c in df.columns:
            if p in c:
                df = df.rename(columns={c: newname})
                return df
    return df

# --------------------
# Load datasets
# --------------------
sst = load_csv("arabian_sea_sst_2022.csv")
sal = load_csv("arabian_sea_salinity_2022.csv")
chl = load_csv("arabian_sea_chlorophyll_2022.csv")
oxy = load_csv("arabian_sea_oxygen_2022.csv")
curr = load_csv("arabian_sea_currents_2022.csv")
fisheries = load_csv("final_fisheries_data.csv")

# Preprocess coordinates
datasets = [sst, sal, chl, oxy, curr, fisheries]
sst, sal, chl, oxy, curr, fisheries = [prep_coords(d) for d in datasets]

# Normalize value columns
sst = rename_val(sst, ["sst", "avg_sst"], "sst")
sal = rename_val(sal, ["salinity"], "salinity")
chl = rename_val(chl, ["chlorophyll", "chl"], "chlorophyll")
oxy = rename_val(oxy, ["oxygen", "do"], "oxygen")
if curr is not None:
    for c in list(curr.columns):
        if "east" in c:
            curr = curr.rename(columns={c: "current_east"})
        if "north" in c:
            curr = curr.rename(columns={c: "current_north"})

# --------------------
# Merge environmental data
# --------------------
env = None
for d in [sst, sal, chl, oxy, curr]:
    if d is None:
        continue
    cols = ["lat_r", "lon_r"]
    keep = cols + [c for c in d.columns if c in ("sst", "salinity", "chlorophyll", "oxygen", "current_east", "current_north")]
    df2 = d[keep].drop_duplicates(subset=["lat_r", "lon_r"])
    if env is None:
        env = df2.copy()
    else:
        env = env.merge(df2, on=["lat_r", "lon_r"], how="outer")

if env is None or len(env) == 0:
    raise RuntimeError("❌ No environmental data available!")

if "current_east" in env.columns and "current_north" in env.columns:
    env["current_speed"] = np.sqrt(env["current_east"].fillna(0).astype(float)**2 +
                                   env["current_north"].fillna(0).astype(float)**2)

features = [c for c in ["chlorophyll", "oxygen", "salinity", "sst", "current_speed"] if c in env.columns]

# --------------------
# WQI model
# --------------------
X_env = env[features].fillna(env[features].median())

def synth_wqi(df):
    arr = df.copy()
    for c in arr.columns:
        lo = np.nanpercentile(arr[c], 1)
        hi = np.nanpercentile(arr[c], 99)
        if hi - lo == 0:
            arr[c] = 0.5
        else:
            arr[c] = ((arr[c] - lo) / (hi - lo)).clip(0, 1)
    return arr.mean(axis=1) * 100

env["wqi_target"] = synth_wqi(X_env)

scaler = StandardScaler().fit(X_env)
Xs = scaler.transform(X_env)
wqi_model = ExtraTreesRegressor(n_estimators=200, random_state=42).fit(Xs, env["wqi_target"])
joblib.dump({"model": wqi_model, "scaler": scaler, "wq_features": features},
            os.path.join(MODEL_DIR, "wqi_model.pkl"))
print("✅ Saved wqi_model.pkl")

# --------------------
# Anomaly model
# --------------------
iso = IsolationForest(n_estimators=200, contamination=0.05, random_state=42).fit(Xs)
joblib.dump(iso, os.path.join(MODEL_DIR, "anomaly_isolation_forest.pkl"))
print("✅ Saved anomaly_isolation_forest.pkl")

# --------------------
# Species models
# --------------------
species_models = {}
if fisheries is not None and "speciesname" in fisheries.columns:
    fish = fisheries.copy()
    if "lat_r" not in fish.columns:
        fish["lat_r"] = pd.to_numeric(fish["latitude"], errors="coerce").round(3)
        fish["lon_r"] = pd.to_numeric(fish["longitude"], errors="coerce").round(3)

    merged = fish.merge(env[["lat_r", "lon_r"] + features], on=["lat_r", "lon_r"], how="left")

    catch_col = None
    for c in ["total_catch_count", "catch", "catch_per_day"]:
        if c in merged.columns:
            catch_col = c
            break

    if catch_col:
        merged[catch_col] = pd.to_numeric(merged[catch_col], errors="coerce")
        for sp, g in merged.groupby("speciesname"):
            if len(g) < 20:
                continue
            X = g[features].copy()
            X = X.dropna(axis=1, how="all")
            if X.shape[1] == 0:
                continue
            X = X.fillna(X.median()).fillna(0)
            y = g[catch_col].fillna(0)
            if len(y.dropna()) < 5:
                continue
            sc = StandardScaler().fit(X)
            Xs_sp = sc.transform(X)
            m = RandomForestRegressor(n_estimators=200, random_state=42).fit(Xs_sp, y)
            species_models[sp] = {"model": m, "scaler": sc, "features": list(X.columns)}

        if species_models:
            joblib.dump(species_models, os.path.join(MODEL_DIR, "species_models_summary.pkl"))
            print("✅ Saved species_models_summary.pkl with", len(species_models), "species models")
    else:
        print("⚠️ No catch column found in fisheries data, skipping species models")

print("🎉 Training complete. Models saved in:", MODEL_DIR)
