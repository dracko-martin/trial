from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

# This is the main URL router for the entire project.
urlpatterns = [
    path('admin/', admin.site.urls),
   
    path('api/datahub/', include('datahub.urls')),
    path('api/users/', include('users.urls')),
    path('api/uploads/', include('uploads.urls')),
    path('api/analysis/', include('analysis.urls')),
    
    path("api/", include("ml.urls")),
    


    # URLs for JWT token management (login)
    path('api/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
]
