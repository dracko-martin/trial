from django.urls import path
from .views import HotspotsView, LocationAnalysisView

urlpatterns = [
    path('hotspots/', HotspotsView.as_view(), name="hotspots"),
    path('location/', LocationAnalysisView.as_view(), name="location-analysis"),
]
