from django.urls import path
from .views import SpeciesNamesView, GeospatialDataView, TemperatureTimeSeriesView
from .views import ComparePointsView, VariableComparisonView

urlpatterns = [
    path('species-names/', SpeciesNamesView.as_view()),
    path('geospatial-data/', GeospatialDataView.as_view()),
    path('temperature-time-series/', TemperatureTimeSeriesView.as_view()),
    path('compare-points/', ComparePointsView.as_view(), name="compare-points"),
    path('variables/', VariableComparisonView.as_view(), name="variable-comparison"),
]
