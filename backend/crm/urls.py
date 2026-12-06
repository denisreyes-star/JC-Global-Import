from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    CustomTokenObtainPairView,
    LeadEstadoView,
    LeadInteraccionListCreateView,
    LeadListCreateView,
    LeadPublicoCreateView,
    LeadRetrieveUpdateView,
    PaqueteEstadoView,
    PaqueteListCreateView,
    RastreoView,
    UsuarioListView,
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
    path("paquetes/", PaqueteListCreateView.as_view(), name="paquete_list_create"),
    path("paquetes/<int:pk>/estado/", PaqueteEstadoView.as_view(), name="paquete_estado"),
    path("rastreo/<str:guia>/", RastreoView.as_view(), name="rastreo"),
    path("metricas/", metricas, name="metricas"),
    path("usuarios/", UsuarioListView.as_view(), name="usuarios"),
]
