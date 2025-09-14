# backend/ml/utils.py
import os
import threading
import pickle
from django.conf import settings
from django.db import connection

_lock = threading.Lock()
_models = {}


def _load_pickle(path):
    with open(path, "rb") as f:
        return pickle.load(f)

def get_model_pickle(fname):
    global _models
    if fname in _models:
        return _models[fname]
    with _lock:
        if fname in _models:
            return _models[fname]
        path = os.path.join(settings.ML_MODEL_DIR, fname)
        if not os.path.exists(path):
            raise FileNotFoundError(f"Model not found: {path}")
        _models[fname] = _load_pickle(path)
        return _models[fname]


def get_env_row_by_point(month_or_ym, lat, lon):
    """
    Returns a dict containing aggregated env values for the rounded cell and month.
    month_or_ym: 'YYYY-MM' string (preferred)
    lat, lon: floats of the requested point
    """
    rounded_lat = round(float(lat), 2)
    rounded_lon = round(float(lon), 2)

    # Query the environmental_view which should have month + rounded_lat + rounded_lon
    sql = """
    SELECT month, rounded_lat, rounded_lon, latitude, longitude,
           avg_sst_c_for_grid, avg_monthly_salinity_psu, avg_monthly_chlorophyll,
           avg_monthly_oxygen, eastward_velocity_ms, northward_velocity_ms, avg_bathymetry_m
    FROM environmental_view
    WHERE month = %s AND rounded_lat = %s AND rounded_lon = %s
    LIMIT 1
    """
    params = [month_or_ym, rounded_lat, rounded_lon]
    with connection.cursor() as cur:
        cur.execute(sql, params)
        row = cur.fetchone()
        if not row:
            return None
        cols = [c[0] for c in cur.description]
        return dict(zip(cols, row))
