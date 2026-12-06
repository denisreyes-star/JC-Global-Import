from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    CustomTokenObtainPairView,
    LeadEstadoView,
    LeadInteraccionListCreateView,
    LeadListCreateView,
    LeadPublicoCreateView,
    LeadRetrieveUpdateView,
    health_check,
    metricas,
)

urlpatterns = [
    path("health/", health_check, name="health"),
    path("auth/token/", CustomTokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("auth/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("leads/", LeadListCreateView.as_view(), name="lead_list_create"),
    path("leads/publico/", LeadPublicoCreateView.as_view(), name="lead_publico"),
    path("leads/<int:pk>/", LeadRetrieveUpdateView.as_view(), name="lead_detail_update"),
    path("leads/<int:pk>/estado/", LeadEstadoView.as_view(), name="lead_estado"),
    path(
        "leads/<int:pk>/interacciones/",
        LeadInteraccionListCreateView.as_view(),
        name="lead_interacciones",
    ),
    path("metricas/", metricas, name="metricas"),
]
