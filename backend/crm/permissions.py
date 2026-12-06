from django.db.models import Q
from rest_framework.exceptions import PermissionDenied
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
    """Endpoints reservados al rol Administrador (p. ej. listado de usuarios)."""

    message = "Solo el Administrador puede realizar esta acción."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user and user.is_authenticated and rol_de(user) == ROL_ADMINISTRADOR
        )


def es_administrador(user):
    return rol_de(user) == ROL_ADMINISTRADOR


def leads_visibles(queryset, user):
    """RN-05: el Administrador ve todos los leads; el Vendedor, solo los
    asignados a él y los que aún no tienen responsable."""
    if es_administrador(user):
        return queryset
    return queryset.filter(Q(asignado_a=user) | Q(asignado_a__isnull=True))


def exigir_lead_propio(user, lead):
    """RN-06: cambiar el estado o registrar interacciones solo sobre leads
    propios (Vendedor) o sobre cualquiera (Administrador). Responde 403."""
    if es_administrador(user) or lead.asignado_a_id == user.id:
        return
    if lead.asignado_a_id is None:
        raise PermissionDenied(
            "Este lead aún no tiene responsable. Asígnatelo para poder gestionarlo."
        )
    raise PermissionDenied("Solo puedes gestionar los leads asignados a ti.")


def exigir_asignacion_permitida(user, nuevo_responsable, actual=None):
    """RN-07: solo el Administrador asigna leads a otros usuarios. El Vendedor
    únicamente puede dejar el responsable como está o asignarse a sí mismo un
    lead que no tiene responsable."""
    if es_administrador(user):
        return
    nuevo_id = nuevo_responsable.id if nuevo_responsable else None
    actual_id = actual.id if actual else None
    if nuevo_id == actual_id:
        return
    if actual_id is None and nuevo_id == user.id:
        return
    raise PermissionDenied("Solo el Administrador puede asignar o reasignar leads a otros usuarios.")
