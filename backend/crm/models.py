from django.contrib.auth.models import User
from django.db import models


class Lead(models.Model):
    ESTADOS = [
        ("nuevo", "Nuevo"),
        ("contactado", "Contactado"),
        ("cotizado", "Cotizado"),
        ("ganado", "Ganado"),
        ("perdido", "Perdido"),
    ]
    FUENTES = [
        ("landing", "Landing"),
        ("instagram", "Instagram"),
        ("facebook", "Facebook"),
        ("whatsapp", "WhatsApp"),
        ("referido", "Referido"),
        ("otro", "Otro"),
    ]

    nombre = models.CharField(max_length=120)
    correo = models.EmailField(max_length=150)
    telefono = models.CharField(max_length=30)
    interes = models.CharField(max_length=200)
    mensaje = models.TextField(blank=True, default="")
    fuente = models.CharField(max_length=20, choices=FUENTES)
    estado = models.CharField(max_length=20, choices=ESTADOS, default="nuevo")
    asignado_a = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="leads",
    )
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-creado_en"]

    def __str__(self):
        return f"{self.nombre} ({self.estado})"


class Interaccion(models.Model):
    TIPOS = [
        ("llamada", "Llamada"),
        ("whatsapp", "WhatsApp"),
        ("correo", "Correo"),
        ("reunion", "Reunion"),
    ]

    lead = models.ForeignKey(
        Lead,
        on_delete=models.CASCADE,
        related_name="interacciones",
    )
    registrado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="interacciones",
    )
    tipo = models.CharField(max_length=20, choices=TIPOS)
    nota = models.TextField()
    fecha = models.DateTimeField()

    class Meta:
        ordering = ["-fecha"]
        verbose_name = "Interaccion"
        verbose_name_plural = "Interacciones"

    def __str__(self):
        return f"{self.tipo} - {self.lead.nombre}"
