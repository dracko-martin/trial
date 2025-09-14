from rest_framework.views import APIView
from rest_framework.response import Response
from django.db.models import Avg
from django.db.models.functions import TruncMonth
from .models import DataPoint
from .serializers import DataPointSerializer
import pandas as pd
from django.db import connection
class SpeciesNamesView(APIView):
    def get(self, request):
        names = DataPoint.objects.exclude(species_name__isnull=True).values_list('species_name', flat=True).distinct().order_by('species_name')
        return Response(list(names))

class GeospatialDataView(APIView):
    def get(self, request):
        species = request.GET.get('species_name')
        qs = DataPoint.objects.all()
        if species:
            qs = qs.filter(species_name=species)
        return Response(DataPointSerializer(qs, many=True).data)

class TemperatureTimeSeriesView(APIView):
    def get(self, request):
        # filter only points with SST
        qs = DataPoint.objects.filter(sst__isnull=False)

        # collect into dataframe
        df = pd.DataFrame(list(qs.values("sst", "event_date")))
        if df.empty:
            return Response([])

        # ensure event_date is datetime
        df["event_date"] = pd.to_datetime(df["event_date"], errors="coerce")

        # keep only 2022 data
        df = df[df["event_date"].dt.year == 2022]

        # group by month
        df["month"] = df["event_date"].dt.to_period("M").astype(str)
        result = df.groupby("month")["sst"].mean().reset_index()

        return Response(result.to_dict(orient="records"))
class ComparePointsView(APIView):

    def get(self, request):
        lat1 = request.GET.get("lat1")
        lon1 = request.GET.get("lon1")
        lat2 = request.GET.get("lat2")
        lon2 = request.GET.get("lon2")

        if not (lat1 and lon1 and lat2 and lon2):
            return Response({"error": "lat1, lon1, lat2, lon2 required"}, status=400)

        sql = """
        SELECT to_char(event_date, 'YYYY-MM') as date,
               avg(CASE WHEN ABS(latitude - %s) < 0.1 AND ABS(longitude - %s) < 0.1 THEN sst END) as p1,
               avg(CASE WHEN ABS(latitude - %s) < 0.1 AND ABS(longitude - %s) < 0.1 THEN sst END) as p2
        FROM datahub_datapoint
        GROUP BY date
        ORDER BY date
        """
        with connection.cursor() as cur:
            cur.execute(sql, [lat1, lon1, lat2, lon2])
            rows = cur.fetchall()

        data = [{"date": r[0], "p1": r[1], "p2": r[2]} for r in rows]
        return Response(data)
    
class VariableComparisonView(APIView):
    def get(self, request):
        x = request.GET.get("x")
        y = request.GET.get("y")
        if not (x and y):
            return Response({"error": "x and y are required"}, status=400)

        valid_vars = ["sst", "salinity", "chlorophyll", "oxygen", "current_east", "current_north", "event_date"]
        if x not in valid_vars or y not in valid_vars:
            return Response({"error": "Invalid variable"}, status=400)

        with connection.cursor() as cur:
            if "event_date" in (x, y):
                # Time series: group by month
                other = y if x == "event_date" else x
                cur.execute(
                    f"""
                    SELECT to_char(event_date, 'YYYY-MM') as date,
                           avg({other}) as value
                    FROM datahub_datapoint
                    WHERE {other} IS NOT NULL
                    GROUP BY date
                    ORDER BY date
                    """
                )
                rows = cur.fetchall()
                data = [{"date": r[0], other: float(r[1]) if r[1] is not None else None} for r in rows]
            else:
                # Scatter: return pairs
                cur.execute(
                    f"""
                    SELECT {x}, {y}
                    FROM datahub_datapoint
                    WHERE {x} IS NOT NULL AND {y} IS NOT NULL
                    LIMIT 1000
                    """
                )
                rows = cur.fetchall()
                data = [{x: float(r[0]), y: float(r[1])} for r in rows]

        return Response(data)