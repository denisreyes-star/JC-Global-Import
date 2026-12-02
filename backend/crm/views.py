from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import Interaccion, Lead
from .serializers import (
    CustomTokenObtainPairSerializer,
    InteraccionSerializer,
    LeadEstadoSerializer,
    LeadSerializer,
)


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    return Response({"status": "ok"})


class LeadListCreateView(generics.ListCreateAPIView):
    serializer_class = LeadSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = Lead.objects.all()
        estado = self.request.query_params.get("estado")
        fuente = self.request.query_params.get("fuente")
        q = self.request.query_params.get("q")

        if estado:
            queryset = queryset.filter(estado=estado)
        if fuente:
            queryset = queryset.filter(fuente=fuente)
        if q:
            queryset = queryset.filter(
                Q(nombre__icontains=q)
                | Q(correo__icontains=q)
                | Q(interes__icontains=q)
            )
        return queryset

    def perform_create(self, serializer):
        if not serializer.validated_data.get("asignado_a"):
            serializer.save(asignado_a=self.request.user)
        else:
            serializer.save()


class LeadRetrieveUpdateView(generics.RetrieveUpdateAPIView):
    queryset = Lead.objects.all()
    serializer_class = LeadSerializer
    permission_classes = [IsAuthenticated]


class LeadEstadoView(APIView):
    """PATCH /api/leads/<id>/estado/ — cambia el estado del pipeline.

    La UI permite mover un lead a cualquiera de los 5 estados (incluido
    reabrir uno ganado/perdido), por lo que la validación exige que el valor
    pertenezca a Lead.ESTADOS. Devuelve el lead completo actualizado.
    """

    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        lead = get_object_or_404(Lead, pk=pk)
        serializer = LeadEstadoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        lead.estado = serializer.validated_data["estado"]
        lead.save(update_fields=["estado", "actualizado_en"])
        return Response(LeadSerializer(lead).data)


class LeadInteraccionListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/leads/<id>/interacciones/ — historial de seguimiento."""

    serializer_class = InteraccionSerializer
    permission_classes = [IsAuthenticated]

    def get_lead(self):
        return get_object_or_404(Lead, pk=self.kwargs["pk"])

    def get_queryset(self):
        return Interaccion.objects.filter(lead=self.get_lead()).select_related(
            "registrado_por"
        )

    def perform_create(self, serializer):
        serializer.save(
            lead=self.get_lead(),
            registrado_por=self.request.user,
            fecha=serializer.validated_data.get("fecha") or timezone.now(),
        )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def metricas(request):
    """GET /api/metricas/ — indicadores del embudo calculados en PostgreSQL."""
    por_estado = {valor: 0 for valor, _ in Lead.ESTADOS}
    for fila in Lead.objects.values("estado").annotate(total=Count("id")).order_by():
        por_estado[fila["estado"]] = fila["total"]

    por_fuente = {valor: 0 for valor, _ in Lead.FUENTES}
    for fila in Lead.objects.values("fuente").annotate(total=Count("id")).order_by():
        por_fuente[fila["fuente"]] = fila["total"]

    total = sum(por_estado.values())
    ganados = por_estado["ganado"]
    en_negociacion = por_estado["contactado"] + por_estado["cotizado"]
    tasa_conversion = round(ganados / total * 100, 1) if total else 0

    return Response(
        {
            "total_leads": total,
            "leads_ganados": ganados,
            "leads_en_negociacion": en_negociacion,
            "tasa_conversion": tasa_conversion,
            "por_estado": por_estado,
            "por_fuente": por_fuente,
        }
    )
