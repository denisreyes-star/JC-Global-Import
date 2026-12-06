from io import StringIO

from django.contrib.auth.models import Group, User
from django.core.management import call_command
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Interaccion, Lead, Paquete


class CrmApiTestCase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.vendedor = User.objects.create_user("vendedor1", password="Vendedor123!")
        cls.vendedor.groups.add(Group.objects.create(name="Vendedor"))
        cls.admin = User.objects.create_user("admin", password="Admin123!")
        cls.admin.groups.add(Group.objects.create(name="Administrador"))
        cls.lead = Lead.objects.create(
            nombre="Maria Lopez",
            correo="maria@example.com",
            telefono="88887777",
            interes="Casillero Miami",
            fuente="instagram",
            asignado_a=cls.vendedor,
        )
        cls.vendedor2 = User.objects.create_user("vendedor2", password="Vendedor123!")
        cls.vendedor2.groups.add(Group.objects.get(name="Vendedor"))

    def setUp(self):
        self.client.force_authenticate(self.vendedor)

    def crear_lead(self, estado="nuevo", asignado_a=None, **extra):
        datos = dict(
            nombre="Lead de prueba", correo="prueba@example.com", telefono="1",
            interes="x", fuente="otro", estado=estado, asignado_a=asignado_a,
        )
        datos.update(extra)
        return Lead.objects.create(**datos)


class LeadEstadoTests(CrmApiTestCase):
    def url(self, pk=None):
        return reverse("lead_estado", args=[pk or self.lead.pk])

    def cambiar(self, estado, lead=None):
        lead = lead or self.lead
        return self.client.patch(self.url(lead.pk), {"estado": estado}, format="json")

    def test_cambia_estado_y_devuelve_lead(self):
        resp = self.cambiar("contactado")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["estado"], "contactado")
        self.assertEqual(resp.data["id"], self.lead.pk)
        self.lead.refresh_from_db()
        self.assertEqual(self.lead.estado, "contactado")

    def test_recorre_el_pipeline_completo_hasta_ganado(self):
        self.assertEqual(self.cambiar("contactado").status_code, 200)
        self.assertEqual(self.cambiar("cotizado").status_code, 200)
        self.client.post(
            reverse("lead_interacciones", args=[self.lead.pk]),
            {"tipo": "llamada", "nota": "Confirmó la compra"},
            format="json",
        )
        resp = self.cambiar("ganado")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["estado"], "ganado")

    def test_transiciones_permitidas_y_prohibidas(self):
        permitidas = {
            "nuevo": ["contactado", "perdido"],
            "contactado": ["cotizado", "perdido"],
            "cotizado": ["ganado", "perdido"],
            "ganado": [],
            "perdido": [],
        }
        todos = ["nuevo", "contactado", "cotizado", "ganado", "perdido"]
        for origen, destinos in permitidas.items():
            for destino in todos:
                lead = self.crear_lead(
                    estado=origen, asignado_a=self.vendedor, correo=f"{origen}-{destino}@example.com"
                )
                Interaccion.objects.create(
                    lead=lead, tipo="llamada", nota="seguimiento",
                    registrado_por=self.vendedor, fecha=timezone.now(),
                )
                resp = self.cambiar(destino, lead)
                if destino in destinos:
                    self.assertEqual(resp.status_code, 200, f"{origen}->{destino}")
                else:
                    self.assertEqual(resp.status_code, 400, f"{origen}->{destino}")
                    self.assertIn("estado", resp.data)
                    lead.refresh_from_db()
                    self.assertEqual(lead.estado, origen)

    def test_transicion_invalida_explica_el_motivo(self):
        resp = self.cambiar("ganado")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        mensaje = resp.data["estado"][0]
        self.assertIn("Transición no permitida", mensaje)
        self.assertIn("Contactado", mensaje)

    def test_estados_finales_no_admiten_cambios(self):
        lead = self.crear_lead(estado="perdido", asignado_a=self.vendedor)
        resp = self.cambiar("nuevo", lead)
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("estado final", resp.data["estado"][0])

    def test_cada_cambio_registra_una_interaccion_automatica(self):
        self.cambiar("contactado")
        autos = Interaccion.objects.filter(lead=self.lead, tipo="cambio_estado")
        self.assertEqual(autos.count(), 1)
        auto = autos.first()
        self.assertEqual(auto.registrado_por, self.vendedor)
        self.assertIn("Nuevo", auto.nota)
        self.assertIn("Contactado", auto.nota)
        resp = self.client.get(reverse("lead_interacciones", args=[self.lead.pk]))
        self.assertEqual(resp.data[0]["tipo"], "cambio_estado")

    def test_transicion_rechazada_no_registra_interaccion(self):
        self.cambiar("ganado")
        self.assertEqual(Interaccion.objects.filter(lead=self.lead).count(), 0)

    def test_rn01_no_permite_ganado_sin_interaccion_manual(self):
        self.cambiar("contactado")
        self.cambiar("cotizado")
        resp = self.cambiar("ganado")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("seguimiento", resp.data["estado"][0])
        self.lead.refresh_from_db()
        self.assertEqual(self.lead.estado, "cotizado")

    def test_rn01_permite_ganado_con_interaccion(self):
        lead = self.crear_lead(estado="cotizado", asignado_a=self.vendedor)
        Interaccion.objects.create(
            lead=lead, tipo="llamada", nota="Confirmó la compra",
            registrado_por=self.vendedor, fecha=timezone.now(),
        )
        resp = self.cambiar("ganado", lead)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["estado"], "ganado")

    def test_estado_invalido_devuelve_400(self):
        resp = self.client.patch(self.url(), {"estado": "inexistente"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("estado", resp.data)

    def test_estado_faltante_devuelve_400(self):
        resp = self.client.patch(self.url(), {}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_lead_inexistente_devuelve_404(self):
        resp = self.client.patch(self.url(99999), {"estado": "cotizado"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)

    def test_requiere_autenticacion(self):
        self.client.force_authenticate(None)
        resp = self.client.patch(self.url(), {"estado": "ganado"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)


class InteraccionTests(CrmApiTestCase):
    def url(self, pk=None):
        return reverse("lead_interacciones", args=[pk or self.lead.pk])

    def test_crea_interaccion_con_usuario_autenticado(self):
        payload = {
            "tipo": "whatsapp",
            "nota": "Se envio cotizacion",
            "fecha": "2026-12-01T10:30:00Z",
        }
        resp = self.client.post(self.url(), payload, format="json")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["registrado_por"], "vendedor1")
        self.assertEqual(resp.data["lead"], self.lead.pk)
        self.assertEqual(resp.data["tipo"], "whatsapp")
        self.assertEqual(Interaccion.objects.filter(lead=self.lead).count(), 1)

    def test_ignora_registrado_por_y_lead_enviados_por_el_cliente(self):
        otro = Lead.objects.create(
            nombre="Otro",
            correo="otro@example.com",
            telefono="1",
            interes="x",
            fuente="otro",
        )
        payload = {
            "tipo": "llamada",
            "nota": "Llamada de seguimiento",
            "registrado_por": "admin",
            "lead": otro.pk,
        }
        resp = self.client.post(self.url(), payload, format="json")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["registrado_por"], "vendedor1")
        self.assertEqual(resp.data["lead"], self.lead.pk)

    def test_fecha_opcional_usa_hora_actual(self):
        resp = self.client.post(
            self.url(), {"tipo": "correo", "nota": "Correo enviado"}, format="json"
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertIsNotNone(resp.data["fecha"])

    def test_tipo_invalido_y_nota_vacia_devuelven_400(self):
        resp = self.client.post(self.url(), {"tipo": "sms", "nota": "x"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        resp = self.client.post(self.url(), {"tipo": "correo", "nota": "  "}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_lista_solo_las_del_lead_ordenadas_por_fecha_desc(self):
        otro = Lead.objects.create(
            nombre="Otro",
            correo="otro@example.com",
            telefono="1",
            interes="x",
            fuente="otro",
            asignado_a=self.vendedor,
        )
        self.client.post(
            self.url(),
            {"tipo": "llamada", "nota": "primera", "fecha": "2026-11-01T10:00:00Z"},
            format="json",
        )
        self.client.post(
            self.url(),
            {"tipo": "correo", "nota": "segunda", "fecha": "2026-11-02T10:00:00Z"},
            format="json",
        )
        self.client.post(
            self.url(otro.pk),
            {"tipo": "reunion", "nota": "de otro lead"},
            format="json",
        )
        resp = self.client.get(self.url())
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual([i["nota"] for i in resp.data], ["segunda", "primera"])

    def test_lead_inexistente_devuelve_404(self):
        self.assertEqual(self.client.get(self.url(99999)).status_code, 404)
        resp = self.client.post(
            self.url(99999), {"tipo": "correo", "nota": "x"}, format="json"
        )
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)


class MetricasTests(CrmApiTestCase):
    url = "/api/metricas/"

    def setUp(self):
        super().setUp()
        self.client.force_authenticate(self.admin)

    def test_rn08_vendedor_ve_solo_las_metricas_de_sus_leads(self):
        self.crear_lead(estado="ganado", asignado_a=self.vendedor, correo="a@example.com", fuente="landing")
        self.crear_lead(estado="ganado", asignado_a=self.vendedor2, correo="b@example.com")
        self.crear_lead(estado="perdido", asignado_a=None, correo="c@example.com")
        self.client.force_authenticate(self.vendedor)
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["total_leads"], 2)  # el lead base y el ganado propio
        self.assertEqual(resp.data["por_estado"]["ganado"], 1)
        self.assertEqual(resp.data["tasa_conversion"], 50.0)
        self.client.force_authenticate(self.admin)
        self.assertEqual(self.client.get(self.url).data["total_leads"], 4)

    def test_sin_leads_devuelve_ceros_con_todas_las_claves(self):
        Lead.objects.all().delete()
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["total_leads"], 0)
        self.assertEqual(resp.data["tasa_conversion"], 0)
        self.assertEqual(
            set(resp.data["por_estado"]),
            {"nuevo", "contactado", "cotizado", "ganado", "perdido"},
        )
        self.assertEqual(
            set(resp.data["por_fuente"]),
            {"landing", "instagram", "facebook", "whatsapp", "referido", "otro"},
        )

    def test_calcula_totales_agrupaciones_y_conversion(self):
        # El lead de setUpTestData es "nuevo"/"instagram".
        datos = [
            ("ganado", "landing"),
            ("ganado", "whatsapp"),
            ("contactado", "instagram"),
            ("cotizado", "facebook"),
            ("perdido", "referido"),
            ("nuevo", "otro"),
            ("nuevo", "landing"),
        ]
        for i, (estado, fuente) in enumerate(datos):
            Lead.objects.create(
                nombre=f"Lead {i}",
                correo=f"l{i}@example.com",
                telefono="1",
                interes="x",
                fuente=fuente,
                estado=estado,
            )
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        d = resp.data
        self.assertEqual(d["total_leads"], 8)
        self.assertEqual(d["leads_ganados"], 2)
        self.assertEqual(d["leads_en_negociacion"], 2)
        self.assertEqual(d["tasa_conversion"], 25.0)
        self.assertEqual(
            d["por_estado"],
            {"nuevo": 3, "contactado": 1, "cotizado": 1, "ganado": 2, "perdido": 1},
        )
        self.assertEqual(d["por_fuente"]["landing"], 2)
        self.assertEqual(d["por_fuente"]["instagram"], 2)
        self.assertEqual(d["por_fuente"]["facebook"], 1)

    def test_reacciona_al_cambio_de_estado(self):
        self.assertEqual(self.client.get(self.url).data["por_estado"]["ganado"], 0)
        Lead.objects.filter(pk=self.lead.pk).update(estado="cotizado")
        Interaccion.objects.create(
            lead=self.lead, tipo="correo", nota="Cierre confirmado",
            registrado_por=self.vendedor, fecha=timezone.now(),
        )
        self.client.patch(
            reverse("lead_estado", args=[self.lead.pk]),
            {"estado": "ganado"},
            format="json",
        )
        d = self.client.get(self.url).data
        self.assertEqual(d["por_estado"]["ganado"], 1)
        self.assertEqual(d["tasa_conversion"], 100.0)

    def test_requiere_autenticacion(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(self.url).status_code, 401)


class PermisosPorRolTests(CrmApiTestCase):
    """Semana 5: visibilidad de leads, gestión propia y asignación por rol."""

    def setUp(self):
        super().setUp()
        self.ajeno = self.crear_lead(asignado_a=self.vendedor2, correo="ajeno@example.com")
        self.sin_dueno = self.crear_lead(asignado_a=None, correo="libre@example.com")

    def ids(self, resp):
        return {lead["id"] for lead in resp.data}

    def test_vendedor_lista_propios_y_sin_asignar_pero_no_ajenos(self):
        resp = self.client.get("/api/leads/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(self.ids(resp), {self.lead.pk, self.sin_dueno.pk})

    def test_administrador_lista_todos_los_leads(self):
        self.client.force_authenticate(self.admin)
        resp = self.client.get("/api/leads/")
        self.assertEqual(self.ids(resp), {self.lead.pk, self.ajeno.pk, self.sin_dueno.pk})

    def test_lead_ajeno_responde_404_en_detalle_estado_e_interacciones(self):
        self.assertEqual(self.client.get(f"/api/leads/{self.ajeno.pk}/").status_code, 404)
        self.assertEqual(
            self.client.patch(
                f"/api/leads/{self.ajeno.pk}/estado/", {"estado": "contactado"}, format="json"
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(f"/api/leads/{self.ajeno.pk}/interacciones/").status_code, 404
        )
        self.assertEqual(
            self.client.patch(f"/api/leads/{self.ajeno.pk}/", {"nombre": "X"}, format="json").status_code,
            404,
        )

    def test_el_404_responde_en_espanol(self):
        resp = self.client.get(f"/api/leads/{self.ajeno.pk}/")
        self.assertEqual(resp.status_code, 404)
        self.assertEqual(resp.data["detail"], "No encontramos este recurso o no tienes acceso a él.")

    def test_vendedor_no_cambia_estado_de_lead_sin_responsable_403(self):
        resp = self.client.patch(
            f"/api/leads/{self.sin_dueno.pk}/estado/", {"estado": "contactado"}, format="json"
        )
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)
        self.sin_dueno.refresh_from_db()
        self.assertEqual(self.sin_dueno.estado, "nuevo")

    def test_vendedor_no_registra_interaccion_en_lead_sin_responsable_403(self):
        resp = self.client.post(
            f"/api/leads/{self.sin_dueno.pk}/interacciones/",
            {"tipo": "llamada", "nota": "x"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_administrador_gestiona_cualquier_lead(self):
        self.client.force_authenticate(self.admin)
        resp = self.client.patch(
            f"/api/leads/{self.ajeno.pk}/estado/", {"estado": "contactado"}, format="json"
        )
        self.assertEqual(resp.status_code, 200)
        resp = self.client.post(
            f"/api/leads/{self.ajeno.pk}/interacciones/",
            {"tipo": "correo", "nota": "Seguimiento del administrador"},
            format="json",
        )
        self.assertEqual(resp.status_code, 201)
        self.assertEqual(resp.data["registrado_por"], "admin")

    def test_vendedor_se_asigna_un_lead_sin_responsable_y_luego_lo_gestiona(self):
        resp = self.client.patch(
            f"/api/leads/{self.sin_dueno.pk}/", {"asignado_a": "vendedor1"}, format="json"
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["asignado_a"], "vendedor1")
        resp = self.client.patch(
            f"/api/leads/{self.sin_dueno.pk}/estado/", {"estado": "contactado"}, format="json"
        )
        self.assertEqual(resp.status_code, 200)

    def test_vendedor_no_asigna_leads_a_otros_403(self):
        resp = self.client.patch(
            f"/api/leads/{self.lead.pk}/", {"asignado_a": "vendedor2"}, format="json"
        )
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)
        self.lead.refresh_from_db()
        self.assertEqual(self.lead.asignado_a, self.vendedor)

    def test_vendedor_no_crea_leads_asignados_a_otro_403(self):
        payload = {
            "nombre": "Nuevo", "correo": "nuevo@example.com", "telefono": "88880000",
            "interes": "Casillero", "fuente": "referido", "asignado_a": "vendedor2",
        }
        resp = self.client.post("/api/leads/", payload, format="json")
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(Lead.objects.filter(correo="nuevo@example.com").exists())

    def test_vendedor_crea_lead_y_queda_asignado_a_el(self):
        payload = {
            "nombre": "Nuevo", "correo": "nuevo@example.com", "telefono": "88880000",
            "interes": "Casillero", "fuente": "referido",
        }
        resp = self.client.post("/api/leads/", payload, format="json")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["asignado_a"], "vendedor1")
        self.assertEqual(resp.data["estado"], "nuevo")

    def test_administrador_asigna_leads_a_cualquier_vendedor(self):
        self.client.force_authenticate(self.admin)
        resp = self.client.patch(
            f"/api/leads/{self.sin_dueno.pk}/", {"asignado_a": "vendedor2"}, format="json"
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data["asignado_a"], "vendedor2")

    def test_solo_el_administrador_lista_usuarios(self):
        self.assertEqual(self.client.get("/api/usuarios/").status_code, status.HTTP_403_FORBIDDEN)
        self.client.force_authenticate(self.admin)
        resp = self.client.get("/api/usuarios/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(
            {(u["username"], u["rol"]) for u in resp.data},
            {("admin", "Administrador"), ("vendedor1", "Vendedor"), ("vendedor2", "Vendedor")},
        )

    def test_sin_token_todo_responde_401(self):
        self.client.force_authenticate(None)
        for ruta in ["/api/leads/", "/api/metricas/", "/api/usuarios/"]:
            self.assertEqual(self.client.get(ruta).status_code, 401, ruta)


class DocumentacionApiTests(APITestCase):
    def test_esquema_openapi_y_docs_publicados(self):
        resp = self.client.get("/api/schema/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"/estado/", resp.content)
        self.assertIn(b"/api/metricas/", resp.content)
        self.assertEqual(self.client.get("/api/docs/").status_code, 200)


class SeedDemoTests(APITestCase):
    def seed(self, *args):
        call_command("seed_demo", *args, stdout=StringIO())

    def test_carga_los_datos_esperados(self):
        self.seed()
        self.assertGreaterEqual(Lead.objects.count(), 20)
        self.assertEqual(Lead.objects.count(), 22)
        self.assertEqual(Interaccion.objects.count(), 17)
        self.assertEqual(Lead.objects.filter(estado="ganado").count(), 4)
        self.assertEqual(Lead.objects.filter(asignado_a__username="admin").count(), 4)

    def test_es_idempotente(self):
        self.seed()
        self.seed()
        self.assertEqual(Lead.objects.count(), 22)
        self.assertEqual(Interaccion.objects.count(), 17)
        self.assertEqual(
            User.objects.filter(username__in=["admin", "vendedor1", "vendedor2"]).count(), 3
        )

    def test_conserva_las_fechas_historicas(self):
        self.seed()
        lead = Lead.objects.get(correo="ana.lopez@correo.com")
        self.assertTrue(lead.creado_en.isoformat().startswith("2026-11-24T10:30"))
        self.assertTrue(lead.actualizado_en.isoformat().startswith("2026-11-25T09:15"))

    def test_login_devuelve_rol_de_cada_usuario(self):
        self.seed()
        casos = [
            ("admin", "Admin123!", "Administrador"),
            ("vendedor1", "Vendedor123!", "Vendedor"),
            ("vendedor2", "Vendedor123!", "Vendedor"),
        ]
        for username, password, rol in casos:
            resp = self.client.post(
                "/api/auth/token/",
                {"username": username, "password": password},
                format="json",
            )
            self.assertEqual(resp.status_code, status.HTTP_200_OK)
            self.assertEqual(resp.data["user"]["rol"], rol)

    def test_no_cambia_claves_existentes_salvo_que_se_pida(self):
        User.objects.create_user("vendedor1", password="otra-clave")
        self.seed()
        self.assertTrue(User.objects.get(username="vendedor1").check_password("otra-clave"))
        self.seed("--reset-passwords")
        self.assertTrue(User.objects.get(username="vendedor1").check_password("Vendedor123!"))

    def test_reset_borra_datos_previos_y_recarga(self):
        self.seed()
        Lead.objects.create(
            nombre="Prueba",
            correo="prueba@example.com",
            telefono="1",
            interes="x",
            fuente="otro",
        )
        self.assertEqual(Lead.objects.count(), 23)
        self.seed("--reset")
        self.assertEqual(Lead.objects.count(), 22)
        self.assertFalse(Lead.objects.filter(correo="prueba@example.com").exists())
        self.assertEqual(Interaccion.objects.count(), 17)

    def test_metricas_reflejan_los_datos_semilla(self):
        self.seed()
        self.client.force_authenticate(User.objects.get(username="admin"))
        d = self.client.get("/api/metricas/").data
        self.assertEqual(d["total_leads"], 22)
        self.assertEqual(
            d["por_estado"],
            {"nuevo": 7, "contactado": 4, "cotizado": 4, "ganado": 4, "perdido": 3},
        )
        self.assertEqual(
            d["por_fuente"],
            {"landing": 6, "instagram": 5, "facebook": 3, "whatsapp": 4, "referido": 2, "otro": 2},
        )
        self.assertEqual(d["tasa_conversion"], 18.2)


class LeadPublicoTests(APITestCase):
    url = "/api/leads/publico/"
    payload = {
        "nombre": "Marta Gómez",
        "correo": "marta.gomez@example.com",
        "telefono": "+505 8888-7777",
        "interes": "Casillero aéreo para compras en Amazon",
        "mensaje": "Quiero cotizar 10 libras.",
    }

    def test_crea_lead_sin_sesion_como_landing_nuevo_sin_asignar(self):
        resp = self.client.post(self.url, self.payload, format="json")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("correo", resp.data)  # no expone datos del lead
        lead = Lead.objects.get(correo="marta.gomez@example.com")
        self.assertEqual(lead.fuente, "landing")
        self.assertEqual(lead.estado, "nuevo")
        self.assertIsNone(lead.asignado_a)
        self.assertEqual(lead.mensaje, "Quiero cotizar 10 libras.")

    def test_ignora_fuente_estado_y_asignado_enviados_por_el_visitante(self):
        resp = self.client.post(
            self.url,
            {**self.payload, "fuente": "referido", "estado": "ganado", "asignado_a": "admin"},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        lead = Lead.objects.get()
        self.assertEqual((lead.fuente, lead.estado), ("landing", "nuevo"))
        self.assertIsNone(lead.asignado_a)

    def test_campos_obligatorios_vacios_devuelven_400_con_mensajes(self):
        resp = self.client.post(
            self.url,
            {"nombre": "", "correo": "", "telefono": "", "interes": ""},
            format="json",
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        for campo in ("nombre", "correo", "telefono", "interes"):
            self.assertIn(campo, resp.data)
        self.assertEqual(Lead.objects.count(), 0)

    def test_correo_invalido_devuelve_400(self):
        resp = self.client.post(
            self.url, {**self.payload, "correo": "no-es-un-correo"}, format="json"
        )
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("correo", resp.data)

    def test_telefono_invalido_devuelve_400(self):
        for malo in ("123", "abcdefgh", "8888-7777 ext 5"):
            resp = self.client.post(
                self.url, {**self.payload, "telefono": malo}, format="json"
            )
            self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST, malo)
            self.assertIn("telefono", resp.data)

    def test_token_vencido_no_bloquea_el_formulario(self):
        resp = self.client.post(
            self.url,
            self.payload,
            format="json",
            HTTP_AUTHORIZATION="Bearer token-invalido",
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)

    def test_el_lead_publico_aparece_en_el_listado_del_crm(self):
        self.client.post(self.url, self.payload, format="json")
        vendedor = User.objects.create_user("vendedor1", password="Vendedor123!")
        self.client.force_authenticate(vendedor)
        resp = self.client.get("/api/leads/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data[0]["correo"], "marta.gomez@example.com")
        self.assertEqual(resp.data[0]["fuente"], "landing")


class PaqueteTests(CrmApiTestCase):
    url = "/api/paquetes/"
    payload = {
        "cliente_nombre": "Ana López",
        "cliente_correo": "ana@example.com",
        "descripcion": "Ropa de SHEIN",
        "peso_lb": "12.5",
        "modalidad": "aereo",
    }

    def crear(self, **extra):
        return self.client.post(self.url, {**self.payload, **extra}, format="json")

    def test_requiere_autenticacion(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(self.url).status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(self.client.post(self.url, self.payload, format="json").status_code, 401)

    def test_registra_paquete_con_guia_costo_y_estado_inicial(self):
        resp = self.crear()
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertRegex(resp.data["guia"], r"^JCG-\d{6}$")
        self.assertEqual(resp.data["costo_usd"], "87.50")  # 12.5 lb × $7.00
        self.assertEqual(resp.data["estado"], "bodega_eeuu")
        self.assertEqual(resp.data["registrado_por"], "vendedor1")

    def test_costo_maritimo(self):
        resp = self.crear(modalidad="maritimo")
        self.assertEqual(resp.data["costo_usd"], "37.50")  # 12.5 lb × $3.00

    def test_rn04_peso_menor_a_1_lb_se_cobra_como_1_lb(self):
        resp = self.crear(peso_lb="0.5")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["costo_usd"], "7.00")
        self.assertEqual(resp.data["peso_lb"], "0.50")

    def test_peso_cero_o_negativo_devuelve_400(self):
        for malo in ("0", "-2"):
            resp = self.crear(peso_lb=malo)
            self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST, malo)
            self.assertIn("peso_lb", resp.data)

    def test_campos_obligatorios(self):
        resp = self.client.post(self.url, {}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        for campo in ("cliente_nombre", "descripcion", "peso_lb", "modalidad"):
            self.assertIn(campo, resp.data)

    def test_el_personal_no_puede_fijar_estado_ni_costo_al_crear(self):
        resp = self.crear(estado="aduana", costo_usd="1.00", guia="JCG-000001")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["estado"], "bodega_eeuu")
        self.assertEqual(resp.data["costo_usd"], "87.50")
        self.assertNotEqual(resp.data["guia"], "JCG-000001")

    def test_listado_filtra_por_estado_y_texto(self):
        a = self.crear().data
        self.crear(cliente_nombre="Carlos Mendoza", descripcion="Repuestos")
        self.client.patch(f"/api/paquetes/{a['id']}/estado/", {"estado": "aduana"}, format="json")
        self.assertEqual(len(self.client.get(self.url).data), 2)
        self.assertEqual(len(self.client.get(self.url, {"estado": "aduana"}).data), 1)
        self.assertEqual(len(self.client.get(self.url, {"q": "carlos"}).data), 1)
        self.assertEqual(len(self.client.get(self.url, {"q": a["guia"]}).data), 1)

    def test_avanza_estado(self):
        pid = self.crear().data["id"]
        resp = self.client.patch(f"/api/paquetes/{pid}/estado/", {"estado": "en_transito"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["estado"], "en_transito")
        self.assertEqual(Paquete.objects.get(pk=pid).estado, "en_transito")

    def test_estado_invalido_devuelve_400(self):
        pid = self.crear().data["id"]
        resp = self.client.patch(f"/api/paquetes/{pid}/estado/", {"estado": "volando"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("estado", resp.data)

    def test_rn07_el_personal_no_puede_retroceder_un_estado(self):
        pid = self.crear().data["id"]
        self.client.patch(f"/api/paquetes/{pid}/estado/", {"estado": "aduana"}, format="json")
        resp = self.client.patch(f"/api/paquetes/{pid}/estado/", {"estado": "bodega_eeuu"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Paquete.objects.get(pk=pid).estado, "aduana")

    def test_rn07_el_administrador_si_puede_retroceder(self):
        pid = self.crear().data["id"]
        self.client.patch(f"/api/paquetes/{pid}/estado/", {"estado": "aduana"}, format="json")
        self.client.force_authenticate(self.admin)
        resp = self.client.patch(f"/api/paquetes/{pid}/estado/", {"estado": "bodega_eeuu"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["estado"], "bodega_eeuu")

    def test_paquete_inexistente_devuelve_404(self):
        resp = self.client.patch("/api/paquetes/99999/estado/", {"estado": "aduana"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)


class RastreoTests(APITestCase):
    def setUp(self):
        self.paquete = Paquete.objects.create(
            guia="JCG-100001",
            cliente_nombre="Ana López",
            cliente_correo="ana@example.com",
            descripcion="Ropa de SHEIN",
            peso_lb="12.5",
            modalidad="aereo",
            estado="aduana",
        )

    def test_consulta_publica_sin_sesion(self):
        resp = self.client.get("/api/rastreo/JCG-100001/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["estado"], "aduana")
        self.assertEqual(resp.data["estado_display"], "Aduana")
        self.assertEqual(resp.data["costo_usd"], "87.50")
        self.assertEqual(resp.data["peso_lb"], "12.50")

    def test_no_expone_datos_personales(self):
        resp = self.client.get("/api/rastreo/JCG-100001/")
        for campo in ("cliente_nombre", "cliente_correo", "descripcion", "registrado_por"):
            self.assertNotIn(campo, resp.data)

    def test_acepta_minusculas_y_espacios(self):
        self.assertEqual(self.client.get("/api/rastreo/jcg-100001/").status_code, 200)

    def test_guia_inexistente_devuelve_404_con_mensaje(self):
        resp = self.client.get("/api/rastreo/JCG-999999/")
        self.assertEqual(resp.status_code, status.HTTP_404_NOT_FOUND)
        self.assertIn("No encontramos", resp.data["detail"])

    def test_token_vencido_no_bloquea_la_consulta(self):
        resp = self.client.get("/api/rastreo/JCG-100001/", HTTP_AUTHORIZATION="Bearer token-invalido")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)


class PaqueteSeedTests(APITestCase):
    def test_semilla_carga_paquetes_y_es_idempotente(self):
        call_command("seed_demo", stdout=StringIO())
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual(Paquete.objects.count(), 6)
        self.assertEqual(Paquete.objects.get(guia="JCG-100006").costo_usd, 7)  # 0.8 lb → mínimo 1 lb
        self.assertEqual(Paquete.objects.filter(estado="aduana").count(), 1)
