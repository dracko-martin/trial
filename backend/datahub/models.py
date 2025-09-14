from django.db import models


class DataPoint(models.Model):
    """
    Unified geospatial + oceanographic data point.
    Each record = one location/species/date with environmental + catch data.
    """

    # Core identifiers
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    rounded_lat = models.FloatField(db_index=True)
    rounded_lon = models.FloatField(db_index=True)
    species_name = models.CharField(max_length=255, default="Unknown", db_index=True)
    event_date = models.DateField(null=True, blank=True)

    # Fisheries / biological data
    catch = models.FloatField(null=True, blank=True)
    observation_days = models.IntegerField(null=True, blank=True)
    catch_per_day = models.FloatField(null=True, blank=True)

    # Environmental variables (normalized names)
    sst = models.FloatField(null=True, blank=True)              # Sea Surface Temp
    salinity = models.FloatField(null=True, blank=True)         # Salinity PSU
    chlorophyll = models.FloatField(null=True, blank=True)      # Chlorophyll
    oxygen = models.FloatField(null=True, blank=True)           # Dissolved oxygen
    bathymetry = models.FloatField(null=True, blank=True)       # Bathymetry (depth, meters)
    avg_bathymetry = models.FloatField(null=True, blank=True)   # Avg. Bathymetry (if given)

    # Currents
    current_east = models.FloatField(null=True, blank=True)     # Eastward velocity
    current_north = models.FloatField(null=True, blank=True)    # Northward velocity

    # Metadata
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("rounded_lat", "rounded_lon", "species_name", "event_date")
        indexes = [
            models.Index(fields=["rounded_lat", "rounded_lon"]),
            models.Index(fields=["species_name", "rounded_lat", "rounded_lon"]),
        ]

    def __str__(self):
        return f"{self.species_name} @ ({self.rounded_lat}, {self.rounded_lon}) {self.event_date}"
