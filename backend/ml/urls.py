# backend/ml/urls.py
from django.urls import path
from .views import (
    species_names,
    species_points,
    hotspots_view,
    PointPredictView,
    upload_csv,
    grid_data
)

urlpatterns = [
    # Species endpoints
    path("datahub/species-names/", species_names, name="species-names"),
    path("datahub/species-points/", species_points, name="species-points"),
    path("grid/", grid_data, name="grid-data"),

    # Hotspot analysis
    path("hotspots/", hotspots_view, name="hotspots"),

    # Point prediction
    path("predict/point/", PointPredictView.as_view(), name="predict-point"),

    # Legacy CSV upload (better to use uploads app instead)
    path("datahub/upload-csv/", upload_csv, name="upload-csv"),
]
