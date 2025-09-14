from rest_framework import serializers
from datahub.models import GeospatialDataPoint

class GeospatialDataPointSerializer(serializers.ModelSerializer):
    """
    A simple serializer to represent the basic info of a processed data point.
    This is used to show the user what data was just uploaded.
    """
    class Meta:
        model = GeospatialDataPoint
        # We only need a few fields to confirm the upload was successful
        fields = ['latitude', 'longitude', 'sea_name', 'species_name', 'last_updated']

class UploadResultSerializer(serializers.Serializer):
    """
    This serializer formats the summary response after a file upload.
    It tells the frontend how many records were created vs. updated.
    """
    created_count = serializers.IntegerField()
    updated_count = serializers.IntegerField()
    processed_records = GeospatialDataPointSerializer(many=True, read_only=True)

