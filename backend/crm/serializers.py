from django.contrib.auth.models import User
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from .models import Lead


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
