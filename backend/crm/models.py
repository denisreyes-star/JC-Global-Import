import secrets
from decimal import ROUND_HALF_UP, Decimal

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

    # Pipeline de ventas (RN-11): desde cada estado, a cuáles puede pasar un lead.
    # Ganado y Perdido son estados finales: no admiten más cambios.
    TRANSICIONES = {
        "nuevo": ["contactado", "perdido"],
        "contactado": ["cotizado", "perdido"],
        "cotizado": ["ganado", "perdido"],
        "ganado": [],
        "perdido": [],
    }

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
        ("cambio_estado", "Cambio de estado"),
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


class Paquete(models.Model):
    """Paquete en el trayecto Miami → León (HU-05, HU-06, HU-07)."""

    # RN-03: estados logísticos oficiales, en orden de recorrido.
    ESTADOS = [
        ("bodega_eeuu", "Bodega EE. UU."),
        ("en_transito", "En tránsito"),
        ("aduana", "Aduana"),
        ("en_sucursal", "En sucursal León"),
    ]
    ORDEN_ESTADOS = [clave for clave, _ in ESTADOS]
    MODALIDADES = [("aereo", "Aéreo"), ("maritimo", "Marítimo")]

    # Tarifas vigentes en USD por libra (aduana incluida) y RN-04: mínimo cobrable de 1 lb.
    TARIFAS_USD_POR_LIBRA = {"aereo": Decimal("7.00"), "maritimo": Decimal("3.00")}
    PESO_MINIMO_LB = Decimal("1")

    guia = models.CharField(max_length=20, unique=True, blank=True, editable=False)
    cliente_nombre = models.CharField(max_length=120)
    cliente_correo = models.EmailField(max_length=150, blank=True, default="")
    descripcion = models.CharField(max_length=200)
    peso_lb = models.DecimalField(max_digits=8, decimal_places=2)
    modalidad = models.CharField(max_length=20, choices=MODALIDADES)
    costo_usd = models.DecimalField(max_digits=10, decimal_places=2)
    estado = models.CharField(max_length=20, choices=ESTADOS, default="bodega_eeuu")
    registrado_por = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="paquetes_registrados",
    )
    creado_en = models.DateTimeField(auto_now_add=True)
    actualizado_en = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-creado_en"]

    def __str__(self):
        return f"{self.guia} ({self.estado})"

    @classmethod
    def calcular_costo(cls, peso_lb, modalidad):
        """RN-04: costo = max(peso, 1 lb) × tarifa por libra de la modalidad."""
        peso_cobrado = max(Decimal(str(peso_lb)), cls.PESO_MINIMO_LB)
        costo = peso_cobrado * cls.TARIFAS_USD_POR_LIBRA[modalidad]
        return costo.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @classmethod
    def _nueva_guia(cls):
        while True:
            guia = f"JCG-{secrets.randbelow(900000) + 100000}"
            if not cls.objects.filter(guia=guia).exists():
                return guia

    def save(self, *args, **kwargs):
        if not self.guia:
            self.guia = self._nueva_guia()
        self.costo_usd = self.calcular_costo(self.peso_lb, self.modalidad)
        super().save(*args, **kwargs)
