from django.db import models

class EnvFisheriesPoint(models.Model):
    # matches your table name; change db_table if necessary
    id = models.AutoField(primary_key=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    rounded_lat = models.DecimalField(max_digits=7, decimal_places=2)
    rounded_lon = models.DecimalField(max_digits=8, decimal_places=2)
    species_name = models.CharField(max_length=255, default="Unknown")
    event_date = models.DateField(null=True, blank=True)
    sst = models.FloatField(null=True, blank=True)
    salinity = models.FloatField(null=True, blank=True)
    chlorophyll = models.FloatField(null=True, blank=True)
    oxygen = models.FloatField(null=True, blank=True)
    bathymetry = models.FloatField(null=True, blank=True)
    avg_bathymetry = models.FloatField(null=True, blank=True)
    eastward_velocity = models.FloatField(null=True, blank=True)
    northward_velocity = models.FloatField(null=True, blank=True)
    total_catch_count = models.IntegerField(null=True, blank=True)
    observation_days = models.IntegerField(null=True, blank=True)
    catch_per_day = models.FloatField(null=True, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "env_fisheries"   # set to your actual table name
        indexes = [
            models.Index(fields=["rounded_lat", "rounded_lon", "event_date"], name="idx_roundlat_lon_date"),
            models.Index(fields=["rounded_lat", "rounded_lon"], name="idx_roundlat_lon"),
        ]
