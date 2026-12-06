from django.contrib.auth.models import User
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Interaccion, Lead, Paquete
from .permissions import rol_de


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        data["user"] = {
            "id": self.user.id,
            "username": self.user.username,
            "rol": rol_de(self.user),
        }
        return data


class UsuarioSerializer(serializers.ModelSerializer):
    rol = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "rol"]

    def get_rol(self, obj) -> str:
        return rol_de(obj)


class LeadSerializer(serializers.ModelSerializer):
    nombre = serializers.CharField(required=True, allow_blank=False, max_length=120)
    correo = serializers.EmailField(required=True, allow_blank=False, max_length=150)
    telefono = serializers.CharField(required=True, allow_blank=False, max_length=30)
    interes = serializers.CharField(required=True, allow_blank=False, max_length=200)
    fuente = serializers.ChoiceField(choices=Lead.FUENTES, required=True)
    asignado_a = serializers.SlugRelatedField(
        slug_field="username",
        queryset=User.objects.all(),
        required=False,
        allow_null=True,
    )

    class Meta:
        model = Lead
        fields = [
            "id",
            "nombre",
            "correo",
            "telefono",
            "interes",
            "mensaje",
            "fuente",
            "estado",
            "asignado_a",
            "creado_en",
            "actualizado_en",
        ]
        read_only_fields = ["id", "estado", "creado_en", "actualizado_en"]


class LeadEstadoSerializer(serializers.Serializer):
    """Valida el nuevo estado del pipeline para PATCH /leads/<id>/estado/."""

    estado = serializers.ChoiceField(
        choices=Lead.ESTADOS,
        error_messages={
            "required": "El campo estado es obligatorio.",
            "invalid_choice": (
                "Estado no válido. Valores permitidos: "
                + ", ".join(valor for valor, _ in Lead.ESTADOS)
                + "."
            ),
        },
    )


class InteraccionSerializer(serializers.ModelSerializer):
    tipo = serializers.ChoiceField(choices=Interaccion.TIPOS, required=True)
    nota = serializers.CharField(required=True, allow_blank=False)
    # Si el cliente no envía fecha, la vista usa la hora actual.
    fecha = serializers.DateTimeField(required=False)
    registrado_por = serializers.SlugRelatedField(slug_field="username", read_only=True)

    class Meta:
        model = Interaccion
        fields = ["id", "lead", "tipo", "nota", "fecha", "registrado_por"]
        # `lead` viene de la URL y `registrado_por` del usuario autenticado.
        read_only_fields = ["id", "lead", "registrado_por"]


class LeadPublicoSerializer(serializers.ModelSerializer):
    """Formulario público de la landing (RN-04): siempre entra como fuente Landing,
    estado Nuevo y sin vendedor asignado; el visitante no puede cambiar esos campos."""

    nombre = serializers.CharField(
        max_length=120,
        error_messages={
            "required": "Escribe tu nombre.",
            "blank": "Escribe tu nombre.",
            "max_length": "El nombre no puede superar 120 caracteres.",
        },
    )
    correo = serializers.EmailField(
        max_length=150,
        error_messages={
            "required": "Escribe tu correo.",
            "blank": "Escribe tu correo.",
            "invalid": "Escribe un correo válido, por ejemplo nombre@correo.com.",
        },
    )
    telefono = serializers.CharField(
        max_length=30,
        error_messages={
            "required": "Escribe tu teléfono.",
            "blank": "Escribe tu teléfono.",
        },
    )
    interes = serializers.CharField(
        max_length=200,
        error_messages={
            "required": "Cuéntanos qué quieres importar.",
            "blank": "Cuéntanos qué quieres importar.",
        },
    )
    mensaje = serializers.CharField(
        required=False, allow_blank=True, max_length=1000, default=""
    )

    class Meta:
        model = Lead
        fields = ["nombre", "correo", "telefono", "interes", "mensaje"]

    def validate_telefono(self, value):
        digitos = [c for c in value if c.isdigit()]
        if not 8 <= len(digitos) <= 15 or any(
            not (c.isdigit() or c in " +-()") for c in value
        ):
            raise serializers.ValidationError(
                "Escribe un teléfono válido de 8 a 15 dígitos."
            )
        return value

    def create(self, validated_data):
        return Lead.objects.create(fuente="landing", estado="nuevo", **validated_data)


class PaqueteSerializer(serializers.ModelSerializer):
    """Panel del personal. La guía, el costo, el estado inicial y quién registra los fija el sistema."""

    registrado_por = serializers.SlugRelatedField(slug_field="username", read_only=True)
    estado_display = serializers.CharField(source="get_estado_display", read_only=True)

    class Meta:
        model = Paquete
        fields = [
            "id", "guia", "cliente_nombre", "cliente_correo", "descripcion", "peso_lb",
            "modalidad", "costo_usd", "estado", "estado_display", "registrado_por",
            "creado_en", "actualizado_en",
        ]
        read_only_fields = [
            "id", "guia", "costo_usd", "estado", "registrado_por", "creado_en", "actualizado_en",
        ]
        extra_kwargs = {
            "cliente_nombre": {"error_messages": {"blank": "Escribe el nombre del cliente.", "required": "Escribe el nombre del cliente."}},
            "descripcion": {"error_messages": {"blank": "Describe el contenido del paquete.", "required": "Describe el contenido del paquete."}},
            "peso_lb": {"error_messages": {"invalid": "Escribe un peso válido en libras.", "required": "Escribe el peso en libras."}},
        }

    def validate_peso_lb(self, value):
        if value <= 0:
            raise serializers.ValidationError("El peso debe ser mayor a 0 libras.")
        return value


class PaqueteEstadoSerializer(serializers.Serializer):
    estado = serializers.ChoiceField(
        choices=Paquete.ESTADOS,
        error_messages={
            "required": "Indica el nuevo estado.",
            "invalid_choice": "Elige un estado logístico válido.",
        },
    )


class PaqueteRastreoSerializer(serializers.ModelSerializer):
    """Consulta pública por guía: no incluye datos personales del cliente."""

    estado_display = serializers.CharField(source="get_estado_display", read_only=True)
    modalidad_display = serializers.CharField(source="get_modalidad_display", read_only=True)

    class Meta:
        model = Paquete
        fields = [
            "guia", "estado", "estado_display", "modalidad", "modalidad_display",
            "peso_lb", "costo_usd", "actualizado_en",
        ]


class MetricasSerializer(serializers.Serializer):
    """Forma de la respuesta de GET /api/metricas/ (solo documentación)."""

    total_leads = serializers.IntegerField()
    leads_ganados = serializers.IntegerField()
    leads_en_negociacion = serializers.IntegerField()
    tasa_conversion = serializers.FloatField(help_text="ganados / total × 100, un decimal")
    por_estado = serializers.DictField(child=serializers.IntegerField())
    por_fuente = serializers.DictField(child=serializers.IntegerField())


class DetalleSerializer(serializers.Serializer):
    """Respuesta simple {"detail": "..."} (solo documentación)."""

    detail = serializers.CharField()
