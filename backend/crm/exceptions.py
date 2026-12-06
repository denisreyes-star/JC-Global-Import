from django.http import Http404
from rest_framework.exceptions import NotFound
from rest_framework.views import exception_handler


def manejador_de_errores(exc, context):
    """Un recurso inexistente o fuera de la visibilidad del rol responde 404 con un
    mensaje en español (Django lo genera en inglés: «No Lead matches the given query»)."""
    if isinstance(exc, Http404):
        exc = NotFound("No encontramos este recurso o no tienes acceso a él.")
    return exception_handler(exc, context)
