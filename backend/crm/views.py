from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import Interaccion, Lead, Paquete
from .serializers import (
    CustomTokenObtainPairSerializer,
    InteraccionSerializer,
    LeadEstadoSerializer,
    LeadPublicoSerializer,
    LeadSerializer,
    PaqueteEstadoSerializer,
    PaqueteRastreoSerializer,
    PaqueteSerializer,
)
from .permissions import ROL_ADMINISTRADOR, EsAdministrador, rol_de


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


class LeadPublicoCreateView(generics.CreateAPIView):
    """POST /api/leads/publico/ — formulario de contacto de la landing (sin sesión).

    No usa autenticación (un token vencido no debe bloquear a un visitante) y
    responde solo lo necesario: nunca devuelve datos del lead ni de otros leads.
    """

    serializer_class = LeadPublicoSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "lead_publico"

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(
            {"detail": "Recibimos tu solicitud. Te contactaremos pronto."},
            status=status.HTTP_201_CREATED,
        )


class LeadRetrieveUpdateView(generics.RetrieveUpdateAPIView):
    queryset = Lead.objects.all()
    serializer_class = LeadSerializer
    permission_classes = [IsAuthenticated]


class LeadEstadoView(APIView):
    """PATCH /api/leads/<id>/estado/ — cambia el estado del pipeline.

    La UI permite mover un lead a cualquiera de los 5 estados (incluido
    reabrir uno ganado/perdido), por lo que la validación exige que el valor
    pertenezca a Lead.ESTADOS. Devuelve el lead completo actualizado.

    RN-01: un lead solo puede pasar a Ganado si tiene al menos una interacción
    registrada (no se cierra una venta sin evidencia de seguimiento).
    """

    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        lead = get_object_or_404(Lead, pk=pk)
        serializer = LeadEstadoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        nuevo_estado = serializer.validated_data["estado"]
        if (
            nuevo_estado == "ganado"
            and lead.estado != "ganado"
            and not lead.interacciones.exists()
        ):
            raise ValidationError(
                {
                    "estado": [
                        "No se puede marcar como Ganado un lead sin seguimiento. "
                        "Registra al menos una interacción primero."
                    ]
                }
            )

        lead.estado = nuevo_estado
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
@permission_classes([EsAdministrador])
def metricas(request):
    """GET /api/metricas/ — indicadores del embudo calculados en PostgreSQL (solo Administrador)."""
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


class PaqueteListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/paquetes/ — panel del personal (HU-06): registrar y listar paquetes."""

    serializer_class = PaqueteSerializer

    def get_queryset(self):
        qs = Paquete.objects.select_related("registrado_por")
        estado = self.request.query_params.get("estado")
        texto = self.request.query_params.get("q")
        if estado:
            qs = qs.filter(estado=estado)
        if texto:
            qs = qs.filter(
                Q(guia__icontains=texto)
                | Q(cliente_nombre__icontains=texto)
                | Q(descripcion__icontains=texto)
            )
        return qs

    def perform_create(self, serializer):
        serializer.save(registrado_por=self.request.user)


class PaqueteEstadoView(APIView):
    """PATCH /api/paquetes/<id>/estado/ — actualizar el trayecto del paquete (HU-07).

    RN-03: solo existen los 4 estados oficiales. RN-07: el personal solo avanza el
    estado; únicamente el Administrador puede retroceder uno (corrección de errores).
    """

    def patch(self, request, pk):
        paquete = get_object_or_404(Paquete, pk=pk)
        serializer = PaqueteEstadoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        nuevo = serializer.validated_data["estado"]

        retrocede = Paquete.ORDEN_ESTADOS.index(nuevo) < Paquete.ORDEN_ESTADOS.index(paquete.estado)
        if retrocede and rol_de(request.user) != ROL_ADMINISTRADOR:
            raise ValidationError(
                {
                    "estado": [
                        "Un paquete no puede retroceder de estado. "
                        "Solo el Administrador puede corregirlo."
                    ]
                }
            )

        paquete.estado = nuevo
        paquete.save(update_fields=["estado", "actualizado_en"])
        return Response(PaqueteSerializer(paquete).data)


class RastreoView(generics.RetrieveAPIView):
    """GET /api/rastreo/<guia>/ — consulta pública del estado de un paquete (HU-05)."""

    serializer_class = PaqueteRastreoSerializer
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "rastreo"

    def get_object(self):
        guia = self.kwargs["guia"].strip().upper()
        try:
            return Paquete.objects.get(guia=guia)
        except Paquete.DoesNotExist:
            raise NotFound("No encontramos un paquete con esa guía. Revisa el número e inténtalo de nuevo.")
