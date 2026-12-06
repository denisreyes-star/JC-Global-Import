from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view, inline_serializer
from rest_framework import generics, serializers, status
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
    DetalleSerializer,
    InteraccionSerializer,
    LeadEstadoSerializer,
    LeadPublicoSerializer,
    LeadSerializer,
    MetricasSerializer,
    PaqueteEstadoSerializer,
    PaqueteRastreoSerializer,
    PaqueteSerializer,
    UsuarioSerializer,
)
from .permissions import (
    ROL_ADMINISTRADOR,
    EsAdministrador,
    exigir_asignacion_permitida,
    exigir_lead_propio,
    leads_visibles,
    rol_de,
)


@extend_schema(tags=["auth"], summary="Iniciar sesión (JWT)", auth=[])
class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer


@extend_schema(tags=["sistema"], summary="Estado del servicio", responses=inline_serializer("Salud", {"status": serializers.CharField()}), auth=[])
@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    return Response({"status": "ok"})


@extend_schema_view(
    get=extend_schema(
        tags=["leads"],
        summary="Listar leads visibles",
        description=(
            "Administrador: todos los leads. Vendedor: los asignados a él y los que "
            "no tienen responsable."
        ),
        parameters=[
            OpenApiParameter("estado", str, description="nuevo, contactado, cotizado, ganado o perdido"),
            OpenApiParameter("fuente", str, description="landing, instagram, facebook, whatsapp, referido u otro"),
            OpenApiParameter("q", str, description="Texto a buscar en nombre, correo o interés"),
        ],
    ),
    post=extend_schema(
        tags=["leads"],
        summary="Registrar un lead",
        description=(
            "Siempre nace en estado *nuevo*. Si no se indica `asignado_a`, queda asignado a "
            "quien lo registra. Solo el Administrador puede asignarlo a otro usuario (403)."
        ),
    ),
)
class LeadListCreateView(generics.ListCreateAPIView):
    serializer_class = LeadSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = leads_visibles(Lead.objects.all(), self.request.user)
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
        responsable = serializer.validated_data.get("asignado_a")
        exigir_asignacion_permitida(self.request.user, responsable, None)
        serializer.save(asignado_a=responsable or self.request.user)


@extend_schema(
    tags=["leads"],
    summary="Enviar solicitud desde la landing (público)",
    auth=[],
    responses={201: DetalleSerializer},
)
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


@extend_schema_view(
    get=extend_schema(tags=["leads"], summary="Detalle de un lead (404 si no es visible)"),
    put=extend_schema(tags=["leads"], summary="Editar un lead completo"),
    patch=extend_schema(
        tags=["leads"],
        summary="Editar parcialmente / asignar un lead",
        description="Solo el Administrador reasigna (`asignado_a`); el Vendedor puede asignarse un lead sin responsable.",
    ),
)
class LeadRetrieveUpdateView(generics.RetrieveUpdateAPIView):
    """GET/PUT/PATCH /api/leads/<id>/ — un lead fuera de la visibilidad del
    usuario responde 404; solo el Administrador reasigna (RN-07)."""

    serializer_class = LeadSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return leads_visibles(Lead.objects.all(), self.request.user)

    def perform_update(self, serializer):
        if "asignado_a" in serializer.validated_data:
            exigir_asignacion_permitida(
                self.request.user,
                serializer.validated_data["asignado_a"],
                serializer.instance.asignado_a,
            )
        serializer.save()


@extend_schema(
    tags=["pipeline"],
    summary="Cambiar el estado de un lead",
    description=(
        "Transiciones válidas: Nuevo→Contactado|Perdido, Contactado→Cotizado|Perdido, "
        "Cotizado→Ganado|Perdido. Ganado y Perdido son finales. Cada cambio registra una "
        "interacción automática de tipo `cambio_estado`."
    ),
    request=LeadEstadoSerializer,
    responses={200: LeadSerializer},
)
class LeadEstadoView(APIView):
    """PATCH /api/leads/<id>/estado/ — mueve el lead por el pipeline de ventas.

    RN-11: solo se permiten las transiciones de Lead.TRANSICIONES
    (Nuevo→Contactado|Perdido, Contactado→Cotizado|Perdido, Cotizado→Ganado|Perdido;
    Ganado y Perdido son finales). Cualquier otra responde 400 con un mensaje claro.
    RN-01: para pasar a Ganado debe existir al menos una interacción registrada
    por el vendedor (los cambios de estado automáticos no cuentan).
    RN-12: cada cambio de estado registra solo una interacción de tipo
    "cambio_estado" en el historial.
    Orden de respuestas: 404 (lead no visible) → 403 (lead ajeno) → 400 (dato inválido).
    """

    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        lead = get_object_or_404(leads_visibles(Lead.objects.all(), request.user), pk=pk)
        exigir_lead_propio(request.user, lead)

        serializer = LeadEstadoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        nuevo_estado = serializer.validated_data["estado"]

        permitidos = Lead.TRANSICIONES[lead.estado]
        if nuevo_estado not in permitidos:
            etiquetas = dict(Lead.ESTADOS)
            if permitidos:
                detalle = "Desde " + etiquetas[lead.estado] + " solo puede pasar a: " + ", ".join(
                    etiquetas[e] for e in permitidos
                ) + "."
            else:
                detalle = (
                    "Un lead " + etiquetas[lead.estado] + " es un estado final y ya no admite cambios."
                )
            raise ValidationError(
                {
                    "estado": [
                        "Transición no permitida: de "
                        + etiquetas[lead.estado]
                        + " a "
                        + etiquetas[nuevo_estado]
                        + ". "
                        + detalle
                    ]
                }
            )

        if (
            nuevo_estado == "ganado"
            and not lead.interacciones.exclude(tipo="cambio_estado").exists()
        ):
            raise ValidationError(
                {
                    "estado": [
                        "No se puede marcar como Ganado un lead sin seguimiento. "
                        "Registra al menos una interacción primero."
                    ]
                }
            )

        anterior = lead.estado
        etiquetas = dict(Lead.ESTADOS)
        with transaction.atomic():
            lead.estado = nuevo_estado
            lead.save(update_fields=["estado", "actualizado_en"])
            Interaccion.objects.create(
                lead=lead,
                tipo="cambio_estado",
                nota=f"Estado cambiado de {etiquetas[anterior]} a {etiquetas[nuevo_estado]}.",
                fecha=timezone.now(),
                registrado_por=request.user,
            )
        return Response(LeadSerializer(lead).data)


@extend_schema_view(
    get=extend_schema(tags=["interacciones"], summary="Historial de interacciones de un lead"),
    post=extend_schema(
        tags=["interacciones"],
        summary="Registrar una interacción",
        description="Solo sobre leads propios (Vendedor) o cualquiera (Administrador); si no, 403.",
    ),
)
class LeadInteraccionListCreateView(generics.ListCreateAPIView):
    """GET/POST /api/leads/<id>/interacciones/ — historial de seguimiento.

    Leer: cualquier lead visible. Registrar: solo leads propios (Vendedor) o
    cualquiera (Administrador). El tipo "cambio_estado" lo crea el sistema.
    """

    serializer_class = InteraccionSerializer
    permission_classes = [IsAuthenticated]

    def get_lead(self):
        return get_object_or_404(
            leads_visibles(Lead.objects.all(), self.request.user), pk=self.kwargs["pk"]
        )

    def get_queryset(self):
        return Interaccion.objects.filter(lead=self.get_lead()).select_related(
            "registrado_por"
        )

    def perform_create(self, serializer):
        lead = self.get_lead()
        exigir_lead_propio(self.request.user, lead)
        serializer.save(
            lead=lead,
            registrado_por=self.request.user,
            fecha=serializer.validated_data.get("fecha") or timezone.now(),
        )


@extend_schema(
    tags=["métricas"],
    summary="Métricas del embudo",
    description="Administrador: todo el negocio. Vendedor: solo sus leads.",
    responses={200: MetricasSerializer},
)
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def metricas(request):
    """GET /api/metricas/ — indicadores del embudo calculados en PostgreSQL.

    RN-08: el Administrador ve el negocio completo; el Vendedor, solo los
    leads asignados a él.
    """
    if rol_de(request.user) == ROL_ADMINISTRADOR:
        leads = Lead.objects.all()
    else:
        leads = Lead.objects.filter(asignado_a=request.user)

    por_estado = {valor: 0 for valor, _ in Lead.ESTADOS}
    for fila in leads.values("estado").annotate(total=Count("id")).order_by():
        por_estado[fila["estado"]] = fila["total"]

    por_fuente = {valor: 0 for valor, _ in Lead.FUENTES}
    for fila in leads.values("fuente").annotate(total=Count("id")).order_by():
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


@extend_schema(tags=["usuarios"], summary="Usuarios asignables a un lead (solo Administrador)")
class UsuarioListView(generics.ListAPIView):
    """GET /api/usuarios/ — usuarios asignables a un lead (solo Administrador)."""

    serializer_class = UsuarioSerializer
    permission_classes = [EsAdministrador]
    pagination_class = None

    def get_queryset(self):
        return User.objects.filter(is_active=True).order_by("username")


@extend_schema_view(
    get=extend_schema(tags=["paquetes"], summary="Listar paquetes"),
    post=extend_schema(tags=["paquetes"], summary="Registrar un paquete"),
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


@extend_schema(
    tags=["paquetes"],
    summary="Avanzar el estado de un paquete",
    request=PaqueteEstadoSerializer,
    responses={200: PaqueteSerializer},
)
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


@extend_schema(tags=["paquetes"], summary="Rastrear un paquete por guía (público)", auth=[])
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
