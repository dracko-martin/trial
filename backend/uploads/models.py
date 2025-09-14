import json
from django.db import models
from django.conf import settings   

class UploadedFile(models.Model):
    """
    Represents a file uploaded by a user, with its processed data stored in JSON format.
    """
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,    
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )
    file_name = models.CharField(max_length=255)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    file_type = models.CharField(max_length=10) 
    
    # Flexible JSON field
    processed_data = models.JSONField()

    def __str__(self):
        return f"{self.file_name} uploaded by {self.owner.username if self.owner else 'Anonymous'}"

