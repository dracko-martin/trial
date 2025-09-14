from rest_framework.views import APIView
from rest_framework.response import Response
from django.db.models import Avg, Count
from datahub.models import DataPoint
from django.db import connection


class HotspotsView(APIView):
    def get(self, request):
        species = request.GET.get('species')
        if not species:
            return Response({'error': 'species required'}, status=400)

        qs = DataPoint.objects.filter(species_name=species, catch_rate__isnull=False)
        hotspots = (qs.values('rounded_lat', 'rounded_lon')
                      .annotate(avg_catch=Avg('catch_rate'), samples=Count('id'))
                      .order_by('-avg_catch')[:50])
        return Response(list(hotspots))

class LocationAnalysisView(APIView):
    def get(self, request):
        try:
            lat = float(request.GET["lat"])
            lon = float(request.GET["lon"])
        except Exception:
            return Response({"error": "lat & lon required"}, status=400)

        # ✅ Get average values from the 20 nearest points
        sql = """
        SELECT
            AVG(sst), AVG(salinity), AVG(chlorophyll), AVG(oxygen),
            AVG(current_east), AVG(current_north), AVG(catch)
        FROM (
            SELECT *
            FROM datahub_datapoint
            ORDER BY (ABS(latitude - %s) + ABS(longitude - %s)) ASC
            LIMIT 20
        ) sub
        """

        with connection.cursor() as cur:
            cur.execute(sql, [lat, lon])
            row = cur.fetchone()

        if not row:
            return Response({"message": "No data available"})

        sst, sal, chl, oxy, u, v, catch = row
        return Response({
            "latitude": lat,   # just echo the clicked point
            "longitude": lon,
            "avg_sst": sst,
            "avg_salinity": sal,
            "avg_chlorophyll": chl,
            "avg_oxygen": oxy,
            "avg_current_east": u,
            "avg_current_north": v,
            "avg_catch": catch,
        })

