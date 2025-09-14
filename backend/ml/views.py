# backend/ml/views.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import api_view
from rest_framework import status
from django.db import connection
import os, pickle
import pandas as pd
import numpy as np
from sklearn.cluster import DBSCAN
import csv, io

# ========= Utility: load models =========
MODEL_DIR = os.path.join(os.path.dirname(__file__), "ml_models")
_loaded = {}

def load_model(name):
    if name not in _loaded:
        path = os.path.join(MODEL_DIR, name)
        print("DEBUG loading model from:", path)
        if not os.path.exists(path):
            raise FileNotFoundError(f"Model file not found: {path}")
        with open(path, "rb") as f:
            _loaded[name] = pickle.load(f)
    return _loaded[name]

# ========= Species endpoints =========

@api_view(["GET"])
def species_names(request):
    """Return distinct species names from DB."""
    sql = "SELECT DISTINCT species_name FROM datahub_datapoint ORDER BY species_name LIMIT 1000"
    with connection.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()
    return Response([r[0] for r in rows if r[0]])

@api_view(["GET"])
def species_points(request):
    """Return lat/lon points for given species (for Dashboard map)."""
    species = request.GET.get("species")
    if not species:
        return Response({"detail": "species required"}, status=400)

    sql = """
    SELECT species_name, latitude, longitude
    FROM datahub_datapoint
    WHERE species_name = %s
    LIMIT 500
    """
    with connection.cursor() as cur:
        cur.execute(sql, [species])
        rows = cur.fetchall()
    return Response([
        {"species_name": r[0], "lat": float(r[1]), "lon": float(r[2])}
        for r in rows if r[1] and r[2]
    ])

# ========= Hotspot analysis =========

@api_view(["GET"])
def hotspots_view(request):
    """Cluster points for a given species and month into hotspots."""
    species = request.GET.get("species")
    month = request.GET.get("month")
    if not (species and month):
        return Response({"detail": "species and month required"}, status=400)

    sql = """
    SELECT longitude, latitude, sst, salinity, chlorophyll, oxygen,
           current_east, current_north, catch
    FROM datahub_datapoint
    WHERE species_name = %s
      AND to_char(event_date, 'YYYY-MM') = %s
    LIMIT 500
    """
    with connection.cursor() as cur:
        cur.execute(sql, [species, month])
        rows = cur.fetchall()

    features, coords = [], []
    for lon, lat, sst, sal, chl, oxy, u, v, catch in rows:
        if not lon or not lat:
            continue
        features.append([
            chl or 0,
            oxy or 0,
            sal or 0,
            sst or 0,
            (u or 0) ** 2 + (v or 0) ** 2
        ])
        coords.append((lon, lat, catch or 0))

    if not features:
        return Response({"type": "FeatureCollection", "features": []})

    X = pd.DataFrame(features)
    clustering = DBSCAN(eps=0.5, min_samples=5).fit(X)

    features_out = []
    for (lon, lat, catch), label in zip(coords, clustering.labels_):
        features_out.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [float(lon), float(lat)]},
            "properties": {
                "cluster_id": int(label),
                "species": species,
                "catch_score": float(catch)
            }
        })

    return Response({"type": "FeatureCollection", "features": features_out})

# ========= Grid aggregation =========

@api_view(["GET"])
def grid_data(request):
    """
    Aggregate environmental + catch data into grid cells.
    Params:
      - month (YYYY-MM)
      - res (grid resolution in degrees, default 0.5)
    """
    month = request.GET.get("month")
    res = float(request.GET.get("res", 0.5))  # grid size in degrees

    if not month:
        return Response({"detail": "month required"}, status=400)

    sql = f"""
    SELECT
        ROUND(latitude::numeric / %s) * %s AS grid_lat,
        ROUND(longitude::numeric / %s) * %s AS grid_lon,
        AVG(sst) AS avg_sst,
        AVG(salinity) AS avg_salinity,
        AVG(chlorophyll) AS avg_chlorophyll,
        AVG(oxygen) AS avg_oxygen,
        AVG(current_east) AS avg_current_east,
        AVG(current_north) AS avg_current_north,
        AVG(catch) AS avg_catch,
        COUNT(*) AS samples
    FROM datahub_datapoint
    WHERE to_char(event_date, 'YYYY-MM') = %s
    GROUP BY grid_lat, grid_lon
    LIMIT 2000
    """

    with connection.cursor() as cur:
        cur.execute(sql, [res, res, res, res, month])
        rows = cur.fetchall()

    grid_points = []
    for r in rows:
        grid_points.append({
            "lat": float(r[0]),
            "lon": float(r[1]),
            "sst": r[2],
            "salinity": r[3],
            "chlorophyll": r[4],
            "oxygen": r[5],
            "current_east": r[6],
            "current_north": r[7],
            "catch": r[8],
            "samples": r[9],
        })

    return Response(grid_points)

# ========= Point prediction =========

class PointPredictView(APIView):
    """Makeshift predictor for demo purposes (no ML models)."""

    def post(self, request):
        data = request.data
        lat, lon, month, species = (
            data.get("latitude"),
            data.get("longitude"),
            data.get("month"),
            data.get("species"),
        )

        if None in (lat, lon, month):
            return Response({"detail": "month, latitude, longitude required"}, status=400)

        # ✅ nearest environmental data
        sql = """
        SELECT sst, salinity, chlorophyll, oxygen,
               current_east, current_north, catch
        FROM datahub_datapoint
        WHERE (%s IS NULL OR to_char(event_date, 'YYYY-MM') = %s)
        ORDER BY (ABS(latitude - %s) + ABS(longitude - %s)) ASC
        LIMIT 1
        """
        with connection.cursor() as cur:
            cur.execute(sql, [month, month, lat, lon])
            row = cur.fetchone()

        if not row:
            return Response({"detail": "No environmental data found"}, status=404)

        sst, sal, chl, oxy, u, v, catch = row
        current_speed = np.sqrt((u or 0) ** 2 + (v or 0) ** 2)

        # ✅ Makeshift WQI
        vals = [v for v in [sst, sal, chl, oxy, current_speed] if v is not None]
        if vals:
            wqi_score = float(np.clip(np.mean(vals) % 100, 0, 100))
        else:
            wqi_score = 50.0
        category = (
            "Excellent" if wqi_score >= 75
            else "Good" if wqi_score >= 50
            else "Moderate" if wqi_score >= 25
            else "Poor"
        )

        # ✅ Makeshift anomaly
        anomaly_score = float(((chl or 0) + (oxy or 0)) % 1.0)
        is_outlier = anomaly_score > 0.7

        # ✅ Makeshift catch prediction
        catch_pred = float(catch or 0)
        if not catch_pred and chl is not None:
            catch_pred = float(chl * 2)

        return Response({
            "env": {"lat": lat, "lon": lon, "month": month},
            "wqi": {"score": wqi_score, "category": category},
            "anomaly": {"is_outlier": bool(is_outlier), "score": anomaly_score},
            "catch_pred": catch_pred,
        })




# ========= CSV Upload (legacy) =========

@api_view(["POST"])
def upload_csv(request):
    """
    Upload a CSV file and insert rows into datahub_datapoint.
    (Legacy endpoint, replaced by uploads app)
    """
    file_obj = request.FILES.get("file")
    if not file_obj:
        return Response({"detail": "No file uploaded"}, status=400)

    try:
        decoded = file_obj.read().decode("utf-8")
        io_string = io.StringIO(decoded)
        reader = csv.DictReader(io_string)

        inserted = 0
        with connection.cursor() as cur:
            for row in reader:
                cur.execute(
                    """
                    INSERT INTO datahub_datapoint
                        (latitude, longitude, species_name, event_date,
                         sst, salinity, chlorophyll, oxygen,
                         current_east, current_north,
                         catch, observation_days, catch_per_day, bathymetry, avg_bathymetry)
                    VALUES (%s, %s, %s, %s,
                            %s, %s, %s, %s,
                            %s, %s,
                            %s, %s, %s, %s, %s)
                    """,
                    [
                        row.get("latitude"), row.get("longitude"),
                        row.get("speciesName") or "Unknown",
                        row.get("event_date"),
                        row.get("sst"), row.get("salinity"),
                        row.get("chlorophyll"), row.get("oxygen"),
                        row.get("current_east"), row.get("current_north"),
                        row.get("catch"), row.get("observation_days"),
                        row.get("catch_per_day"), row.get("bathymetry"),
                        row.get("avg_bathymetry")
                    ]
                )
                inserted += 1
        return Response({"inserted": inserted})

    except Exception as e:
        return Response({"detail": str(e)}, status=500)
