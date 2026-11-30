from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    CustomTokenObtainPairView,
    LeadListCreateView,
    LeadRetrieveUpdateView,
    health_check,
)

urlpatterns = [
    path("health/", health_check, name="health"),
    path("auth/token/", CustomTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("leads/", LeadListCreateView.as_view(), name="lead_list_create"),
    path("leads/<int:pk>/", LeadRetrieveUpdateView.as_view(), name="lead_detail_update"),
]
