from django.contrib.auth.models import User
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Interaccion, Lead


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        grupo = self.user.groups.first()
        rol = grupo.name if grupo else ("Administrador" if self.user.is_superuser else "Vendedor")
        data["user"] = {
            "id": self.user.id,
            "username": self.user.username,
            "rol": rol,
        }
        return data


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
