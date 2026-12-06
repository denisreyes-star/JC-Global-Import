"""Datos semilla para la demostración del CRM de JC Global Import.

Uso (dentro del contenedor del backend):

    python manage.py seed_demo            # crea lo que falte, sin tocar lo existente
    python manage.py seed_demo --reset    # BORRA todos los leads e interacciones y recarga
    python manage.py seed_demo --reset-passwords   # restablece las claves de admin/vendedor1/vendedor2

Es idempotente: ejecutarlo varias veces no duplica leads ni interacciones.
"""

from django.contrib.auth.models import Group, User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.dateparse import parse_datetime

from crm.models import Interaccion, Lead, Paquete

USUARIOS = [
    {
        "username": "admin",
        "password": "Admin123!",
        "email": "admin@jcglobalimport.com",
        "grupo": "Administrador",
        "is_staff": True,
        "is_superuser": True,
    },
    {
        "username": "vendedor1",
        "password": "Vendedor123!",
        "email": "vendedor1@jcglobalimport.com",
        "grupo": "Vendedor",
        "is_staff": False,
        "is_superuser": False,
    },
    {
        "username": "vendedor2",
        "password": "Vendedor123!",
        "email": "vendedor2@jcglobalimport.com",
        "grupo": "Vendedor",
        "is_staff": False,
        "is_superuser": False,
    },
]

# (nombre, correo, telefono, interes, mensaje, fuente, estado, asignado_a, creado_en, actualizado_en)
LEADS = [
    ("Ana Lucía López", "ana.lopez@correo.com", "88887777",
     "Casillero aéreo para compras en Amazon",
     "Quiero traer accesorios de electrónica a León esta semana.",
     "instagram", "contactado", "vendedor1", "2026-11-24T10:30:00Z", "2026-11-25T09:15:00Z"),
    ("Luis Fernando Martínez", "luis.martinez@correo.com", "87654321",
     "Carga marítima de repuestos automotrices",
     "Necesito cotizar 45 libras desde Miami hasta León.",
     "whatsapp", "cotizado", "vendedor1", "2026-11-23T14:20:00Z", "2026-11-26T16:00:00Z"),
    ("Sofía Alejandra Castro", "sofia.castro@correo.com", "85551234",
     "Importación de ropa desde SHEIN",
     "Compro cada quincena para mi tienda local.",
     "landing", "nuevo", "vendedor1", "2026-11-29T08:15:00Z", "2026-11-29T08:15:00Z"),
    ("Carlos Eduardo Mendoza", "carlos.mendoza@correo.com", "88451230",
     "Envío aéreo de componentes de PC",
     "Cotizar SSD y memoria RAM desde Newegg.",
     "instagram", "ganado", "vendedor1", "2026-11-18T11:00:00Z", "2026-11-22T17:40:00Z"),
    ("Valeria Morales Ruiz", "valeria.morales@correo.com", "84129876",
     "Casillero personal para cosméticos",
     "Busco tarifa por libra sin cargos ocultos.",
     "facebook", "nuevo", "vendedor1", "2026-11-29T12:10:00Z", "2026-11-29T12:10:00Z"),
    ("Javier Antonio Palacios", "javier.palacios@correo.com", "89012345",
     "Compra asistida en eBay",
     "No tengo tarjeta internacional, necesito que hagan la compra.",
     "whatsapp", "cotizado", "admin", "2026-11-21T15:45:00Z", "2026-11-24T13:10:00Z"),
    ("María José Herrera", "maria.herrera@correo.com", "86334455",
     "Importación de calzado deportivo",
     "Quiero traer 4 pares desde Nike US.",
     "landing", "ganado", "vendedor1", "2026-11-15T09:00:00Z", "2026-11-20T18:20:00Z"),
    ("Roberto José Salgado", "roberto.salgado@correo.com", "83216549",
     "Carga consolidada para ferretería",
     "Herramientas eléctricas en modalidad marítima.",
     "referido", "contactado", "admin", "2026-11-25T16:30:00Z", "2026-11-27T10:00:00Z"),
    ("Gabriela Fernanda Ortiz", "gabriela.ortiz@correo.com", "87112299",
     "Paquetes de Amazon Prime",
     "Solo consultaba el precio por libra aérea.",
     "instagram", "perdido", "vendedor1", "2026-11-12T13:20:00Z", "2026-11-19T11:30:00Z"),
    ("Diego Alejandro Rivas", "diego.rivas@correo.com", "88776611",
     "Envío aéreo de suplementos deportivos",
     "Proteína y creatina desde Bodybuilding.com.",
     "landing", "cotizado", "vendedor1", "2026-11-26T10:05:00Z", "2026-11-28T09:45:00Z"),
    ("Kenia Paola Jirón", "kenia.jiron@correo.com", "84990011",
     "Casillero para pedidos de Temu y SHEIN",
     "Necesito dirección en Miami cuanto antes.",
     "whatsapp", "ganado", "vendedor1", "2026-11-17T17:10:00Z", "2026-11-23T14:50:00Z"),
    ("Óscar Manuel Blanco", "oscar.blanco@correo.com", "82345678",
     "Importación de perfumes originales",
     "Cotización de envío seguro para frascos de vidrio.",
     "facebook", "contactado", "vendedor1", "2026-11-27T11:40:00Z", "2026-11-28T15:00:00Z"),
    ("Elena Patricia Vargas", "elena.vargas@correo.com", "86543219",
     "Artículos escolares y papelería",
     "Pedido grande para inicio de año escolar.",
     "landing", "nuevo", "admin", "2026-11-29T15:00:00Z", "2026-11-29T15:00:00Z"),
    ("Fernando José Zeledón", "fernando.zeledon@correo.com", "89443322",
     "Carga aérea de equipo fotográfico",
     "Lentes y trípode desde B&H Photo.",
     "instagram", "nuevo", "vendedor1", "2026-11-29T16:45:00Z", "2026-11-29T16:45:00Z"),
    ("Andrea Carolina Silva", "andrea.silva@correo.com", "85119988",
     "Envío de muebles pequeños por mar",
     "Buscaba envío express en 24 horas y canceló solicitud.",
     "otro", "perdido", "admin", "2026-11-10T10:15:00Z", "2026-11-14T16:30:00Z"),
    # Leads de vendedor2 y leads sin responsable (se ven en el listado de ambos vendedores).
    ("Marcela Judith Obando", "marcela.obando@correo.com", "88123400",
     "Casillero para compras de ropa infantil",
     "Quiero saber cuánto cuesta por libra.",
     "facebook", "nuevo", "vendedor2", "2026-11-30T09:20:00Z", "2026-11-30T09:20:00Z"),
    ("Pablo Enrique Reyes", "pablo.reyes@correo.com", "87001122",
     "Repuestos de motocicleta desde eBay",
     "Necesito cotizar un lote de 20 libras.",
     "whatsapp", "contactado", "vendedor2", "2026-11-28T13:10:00Z", "2026-11-29T10:30:00Z"),
    ("Daniela Sofía Núñez", "daniela.nunez@correo.com", "85667788",
     "Envío aéreo de equipo de maquillaje",
     "Pedido mensual para mi negocio de belleza.",
     "instagram", "cotizado", "vendedor2", "2026-11-22T16:00:00Z", "2026-11-27T11:15:00Z"),
    ("Henry Alberto Cruz", "henry.cruz@correo.com", "84556677",
     "Carga marítima de llantas",
     "Referido por un cliente de León.",
     "referido", "ganado", "vendedor2", "2026-11-14T10:00:00Z", "2026-11-21T15:40:00Z"),
    ("Lucía Mariela Tórrez", "lucia.torrez@correo.com", "86778899",
     "Casillero aéreo personal",
     "Escribí desde la página, espero su llamada.",
     "landing", "nuevo", None, "2026-12-01T08:00:00Z", "2026-12-01T08:00:00Z"),
    ("Wilmer Josué Aguilar", "wilmer.aguilar@correo.com", "82990011",
     "Compra asistida de zapatos en Amazon",
     "No tengo tarjeta internacional.",
     "landing", "nuevo", None, "2026-12-02T09:30:00Z", "2026-12-02T09:30:00Z"),
    ("Yadira Concepción Pineda", "yadira.pineda@correo.com", "83001122",
     "Envío de electrodomésticos pequeños",
     "Consultó precios y no continuó.",
     "otro", "perdido", "vendedor2", "2026-11-09T14:00:00Z", "2026-11-16T10:20:00Z"),
]

# (correo del lead, tipo, nota, fecha, registrado_por)
# Paquetes de demostración con guía fija (cliente, descripción, peso lb, modalidad, estado).
PAQUETES = [
    ("JCG-100001", "Ana López", "Ropa de SHEIN (3 cajas)", "14.50", "aereo", "en_sucursal"),
    ("JCG-100002", "Carlos Mendoza", "Repuestos de motor", "42.00", "maritimo", "aduana"),
    ("JCG-100003", "Elena Vargas", "Artículos de papelería", "22.00", "maritimo", "en_transito"),
    ("JCG-100004", "Diego Rivas", "Suplementos deportivos", "6.50", "aereo", "en_transito"),
    ("JCG-100005", "Valeria Morales", "Cosméticos", "3.20", "aereo", "bodega_eeuu"),
    ("JCG-100006", "Óscar Blanco", "Perfumes originales", "0.80", "aereo", "bodega_eeuu"),
]

INTERACCIONES = [
    ("ana.lopez@correo.com", "whatsapp",
     "Se envió tarifa aérea vigente ($6.50/lb) y pasos para abrir casillero.",
     "2026-11-25T09:15:00Z", "vendedor1"),
    ("ana.lopez@correo.com", "llamada",
     "Confirmó que realizará su primera compra en Amazon el lunes.",
     "2026-11-26T14:30:00Z", "vendedor1"),
    ("luis.martinez@correo.com", "correo",
     "Se remitió cotización formal por 45 lb en carga marítima.",
     "2026-11-26T16:00:00Z", "vendedor1"),
    ("carlos.mendoza@correo.com", "reunion",
     "Visitó la sucursal en León, activó su casillero JCG-041 y pagó primer envío.",
     "2026-11-22T17:40:00Z", "vendedor1"),
    ("javier.palacios@correo.com", "whatsapp",
     "Se compartió presupuesto de compra asistida con comisión del 10%.",
     "2026-11-24T13:10:00Z", "admin"),
    # Interacciones adicionales para que el detalle de cada lead avanzado no aparezca vacío.
    ("carlos.mendoza@correo.com", "whatsapp",
     "Cotización aceptada: SSD y RAM por vía aérea, 3 libras estimadas.",
     "2026-11-20T10:05:00Z", "vendedor1"),
    ("maria.herrera@correo.com", "correo",
     "Se envió guía para comprar en Nike US y dirección del casillero.",
     "2026-11-17T15:20:00Z", "vendedor1"),
    ("maria.herrera@correo.com", "llamada",
     "Confirmó pago del envío; entrega programada en León.",
     "2026-11-20T18:20:00Z", "vendedor1"),
    ("kenia.jiron@correo.com", "whatsapp",
     "Se entregó dirección en Miami y tarifa por libra para pedidos de Temu.",
     "2026-11-17T18:00:00Z", "vendedor1"),
    ("diego.rivas@correo.com", "whatsapp",
     "Se cotizó envío aéreo de 12 libras de suplementos; pendiente respuesta.",
     "2026-11-28T09:45:00Z", "vendedor1"),
    ("roberto.salgado@correo.com", "llamada",
     "Primer contacto: interesado en carga marítima consolidada mensual.",
     "2026-11-27T10:00:00Z", "admin"),
    ("oscar.blanco@correo.com", "correo",
     "Se explicó el empaque especial para frascos de vidrio y su costo adicional.",
     "2026-11-28T15:00:00Z", "vendedor1"),
    ("gabriela.ortiz@correo.com", "whatsapp",
     "Sin respuesta tras dos intentos; se marca como perdido.",
     "2026-11-19T11:30:00Z", "vendedor1"),
    ("pablo.reyes@correo.com", "whatsapp",
     "Primer contacto: se confirmó el lote de 20 libras y la modalidad aérea.",
     "2026-11-29T10:30:00Z", "vendedor2"),
    ("daniela.nunez@correo.com", "correo",
     "Se envió cotización mensual para maquillaje; espera aprobación.",
     "2026-11-27T11:15:00Z", "vendedor2"),
    ("henry.cruz@correo.com", "llamada",
     "Aceptó la cotización marítima y coordinó el pago en sucursal.",
     "2026-11-21T15:40:00Z", "vendedor2"),
    ("yadira.pineda@correo.com", "whatsapp",
     "Comparó con otra empresa y decidió no continuar.",
     "2026-11-16T10:20:00Z", "vendedor2"),
]


class Command(BaseCommand):
    help = "Carga usuarios, leads e interacciones de demostración (idempotente)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="BORRA todos los leads e interacciones existentes antes de cargar los datos de demo.",
        )
        parser.add_argument(
            "--reset-passwords",
            action="store_true",
            help="Restablece la contraseña de admin, vendedor1 y vendedor2 a las credenciales de demo.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["reset"]:
            total = Lead.objects.count()
            Lead.objects.all().delete()  # las interacciones se eliminan en cascada
            total_paquetes = Paquete.objects.count()
            Paquete.objects.all().delete()
            self.stdout.write(
                self.style.WARNING(
                    f"--reset: se eliminaron {total} leads y sus interacciones, y {total_paquetes} paquetes."
                )
            )

        usuarios = self._cargar_usuarios(reset_passwords=options["reset_passwords"])
        leads_nuevos, leads = self._cargar_leads(usuarios)
        inter_nuevas = self._cargar_interacciones(leads, usuarios)
        paquetes_nuevos = self._cargar_paquetes(usuarios)

        self.stdout.write(
            self.style.SUCCESS(
                f"Listo. Leads nuevos: {leads_nuevos} (total en BD: {Lead.objects.count()}). "
                f"Interacciones nuevas: {inter_nuevas} (total en BD: {Interaccion.objects.count()}). "
                f"Paquetes nuevos: {paquetes_nuevos} (total en BD: {Paquete.objects.count()})."
            )
        )

    def _cargar_paquetes(self, usuarios):
        nuevos = 0
        for guia, cliente, descripcion, peso, modalidad, estado in PAQUETES:
            _, creado = Paquete.objects.get_or_create(
                guia=guia,
                defaults={
                    "cliente_nombre": cliente,
                    "descripcion": descripcion,
                    "peso_lb": peso,
                    "modalidad": modalidad,
                    "estado": estado,
                    "registrado_por": usuarios["vendedor1"],
                },
            )
            nuevos += int(creado)
        return nuevos

    def _cargar_usuarios(self, reset_passwords):
        usuarios = {}
        for datos in USUARIOS:
            user, creado = User.objects.get_or_create(
                username=datos["username"],
                defaults={
                    "email": datos["email"],
                    "is_staff": datos["is_staff"],
                    "is_superuser": datos["is_superuser"],
                },
            )
            if creado or reset_passwords:
                user.set_password(datos["password"])
                user.save()
            grupo, _ = Group.objects.get_or_create(name=datos["grupo"])
            if not user.groups.exists():
                user.groups.add(grupo)
            estado = "creado" if creado else ("clave restablecida" if reset_passwords else "ya existía")
            self.stdout.write(f"Usuario {user.username}: {estado}.")
            usuarios[user.username] = user
        return usuarios

    def _cargar_leads(self, usuarios):
        nuevos = 0
        leads = {}
        for (nombre, correo, telefono, interes, mensaje, fuente, estado,
             asignado, creado, actualizado) in LEADS:
            lead = Lead.objects.filter(correo=correo).first()
            if lead is None:
                lead = Lead.objects.create(
                    nombre=nombre,
                    correo=correo,
                    telefono=telefono,
                    interes=interes,
                    mensaje=mensaje,
                    fuente=fuente,
                    estado=estado,
                    asignado_a=usuarios[asignado] if asignado else None,
                )
                # creado_en/actualizado_en son automáticos; update() evita auto_now
                # y conserva las fechas históricas para que las métricas se vean reales.
                Lead.objects.filter(pk=lead.pk).update(
                    creado_en=parse_datetime(creado),
                    actualizado_en=parse_datetime(actualizado),
                )
                nuevos += 1
            leads[correo] = lead
        return nuevos, leads

    def _cargar_interacciones(self, leads, usuarios):
        nuevas = 0
        for correo, tipo, nota, fecha, autor in INTERACCIONES:
            lead = leads.get(correo)
            if lead is None:
                continue
            _, creada = Interaccion.objects.get_or_create(
                lead=lead,
                tipo=tipo,
                fecha=parse_datetime(fecha),
                defaults={"nota": nota, "registrado_por": usuarios[autor]},
            )
            if creada:
                nuevas += 1
        return nuevas
