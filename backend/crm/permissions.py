from rest_framework.permissions import BasePermission

ROL_ADMINISTRADOR = "Administrador"
ROL_VENDEDOR = "Vendedor"


def rol_de(user):
    """Rol del usuario: su primer grupo; sin grupo, Administrador si es superusuario."""
    grupo = user.groups.first()
    if grupo:
        return grupo.name
    return ROL_ADMINISTRADOR if user.is_superuser else ROL_VENDEDOR


class EsAdministrador(BasePermission):
    """RN-05: solo el rol Administrador consulta las métricas del embudo."""

    message = "Solo el Administrador puede consultar las métricas."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user and user.is_authenticated and rol_de(user) == ROL_ADMINISTRADOR
        )
