import pandas as pd
from rest_framework.views import APIView
from rest_framework.response import Response
from .permissions import IsScientist
from datahub.models import DataPoint


# ✅ Column alias map for flexible matching
COLUMN_ALIASES = {
    "latitude": ["latitude", "lat", "y", "lat_deg"],
    "longitude": ["longitude", "lon", "long", "x", "lng"],

    "sst": ["sst", "sea_surface_temp", "sea_surface_temperature", "avg_sst", "sst_c", "avg_sst_c_for_grid"],
    "salinity": ["salinity", "salt", "avg_salinity", "sal_psu", "avg_monthly_salinity_psu"],
    "chlorophyll": ["chlorophyll", "chl", "chloro_a", "avg_chlorophyll", "avg_monthly_chlorophyll"],
    "oxygen": ["oxygen", "dissolved_oxygen", "o2", "do", "avg_monthly_oxygen"],
    "current_east": ["eastward_velocity", "u_current", "u", "eastward_velocity_ms"],
    "current_north": ["northward_velocity", "v_current", "v", "northward_velocity_ms"],
    "catch": ["fish_caught", "catch_count", "total_catch", "total_catch_count"],
    "species": ["species", "speciesname", "fish_species"],
    "event_date": ["date", "eventdate", "sample_date", "month"],
}


def normalize_columns(df):
    """
    Renames dataframe columns based on COLUMN_ALIASES.
    Keeps only recognized fields.
    """
    rename_map = {}
    for target, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias.lower() in df.columns:
                rename_map[alias.lower()] = target
                break
    return df.rename(columns=rename_map)


class UploadView(APIView):
    permission_classes = [IsScientist]

    def post(self, request):
        file = request.FILES.get("file")
        if not file:
            return Response({"error": "No file provided"}, status=400)

        # Load CSV
        df = pd.read_csv(file)
        df.columns = [c.strip().lower() for c in df.columns]
        df = normalize_columns(df)

        # Ensure lat/lon
        if "latitude" not in df.columns or "longitude" not in df.columns:
            return Response({"error": "CSV must include latitude/longitude"}, status=400)

        # Round coords
        df["rounded_lat"] = df["latitude"].round(2)
        df["rounded_lon"] = df["longitude"].round(2)

        # Species
        df["species_name"] = df.get("species", "Unknown")

        # Event date
        if "month" in df.columns:
            df["event_date"] = pd.to_datetime(df["month"], format="%Y-%m", errors="coerce")
        elif "event_date" in df.columns:
            df["event_date"] = pd.to_datetime(df["event_date"], errors="coerce")
        else:
            df["event_date"] = None

        # Aggregation rules
        agg_dict = {
            "sst": "mean",
            "salinity": "mean",
            "chlorophyll": "mean",
            "oxygen": "mean",
            "current_east": "mean",
            "current_north": "mean",
            "catch": "sum",
        }

        usable_agg = {col: func for col, func in agg_dict.items() if col in df.columns}
        if not usable_agg:
            return Response({"error": "No usable columns found"}, status=400)

        # Aggregate
        agg_df = (
            df.groupby(["rounded_lat", "rounded_lon", "species_name", "event_date"], dropna=False)
            .agg(usable_agg)
            .reset_index()
        )

        created, updated, skipped = 0, 0, 0

        for _, row in agg_df.iterrows():
            lat, lon = row["rounded_lat"], row["rounded_lon"]
            species, event_date = row["species_name"], row.get("event_date")

            if pd.isna(event_date):
                event_date = None
            elif hasattr(event_date, "date"):
                event_date = event_date.date()

            if pd.isna(species):
                species = "Unknown"

            dp, is_created = DataPoint.objects.get_or_create(
                rounded_lat=lat,
                rounded_lon=lon,
                species_name=species,
                event_date=event_date,
                defaults={"latitude": lat, "longitude": lon},
            )

            if is_created:
                # Set values for new record
                for field in usable_agg.keys():
                    if field in row and pd.notna(row[field]):
                        setattr(dp, field, row[field])
                dp.save()
                created += 1
            else:
                # Update missing values only
                updated_flag = False
                for field in usable_agg.keys():
                    val = row.get(field)
                    if pd.notna(val) and getattr(dp, field) in [None, ""]:
                        setattr(dp, field, val)
                        updated_flag = True
                if updated_flag:
                    dp.save()
                    updated += 1
                else:
                    skipped += 1

        return Response({
            "created": created,
            "updated": updated,
            "skipped": skipped,
        })
