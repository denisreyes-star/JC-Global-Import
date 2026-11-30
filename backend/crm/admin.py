from django.contrib import admin

from .models import Interaccion, Lead


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    list_display = ("id", "nombre", "correo", "telefono", "interes", "fuente", "estado", "asignado_a", "creado_en")
    list_filter = ("estado", "fuente", "asignado_a")
    search_fields = ("nombre", "correo", "interes")


@admin.register(Interaccion)
class InteraccionAdmin(admin.ModelAdmin):
    list_display = ("id", "lead", "tipo", "fecha", "registrado_por")
    list_filter = ("tipo", "fecha")
    search_fields = ("lead__nombre", "nota")
