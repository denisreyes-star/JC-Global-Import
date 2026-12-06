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
        )

    def setUp(self):
        self.client.force_authenticate(self.vendedor)


class LeadEstadoTests(CrmApiTestCase):
    def url(self, pk=None):
        return reverse("lead_estado", args=[pk or self.lead.pk])

    def test_cambia_estado_y_devuelve_lead(self):
        resp = self.client.patch(self.url(), {"estado": "cotizado"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["estado"], "cotizado")
        self.assertEqual(resp.data["id"], self.lead.pk)
        self.lead.refresh_from_db()
        self.assertEqual(self.lead.estado, "cotizado")

    def test_rn01_no_permite_ganado_sin_interaccion(self):
        resp = self.client.patch(self.url(), {"estado": "ganado"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("estado", resp.data)
        self.lead.refresh_from_db()
        self.assertEqual(self.lead.estado, "nuevo")

    def test_rn01_permite_ganado_con_interaccion(self):
        Interaccion.objects.create(
            lead=self.lead, tipo="llamada", nota="Confirmó la compra",
            registrado_por=self.vendedor, fecha=timezone.now(),
        )
        resp = self.client.patch(self.url(), {"estado": "ganado"}, format="json")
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

    def test_rn05_vendedor_no_puede_ver_metricas(self):
        self.client.force_authenticate(self.vendedor)
        self.assertEqual(self.client.get(self.url).status_code, 403)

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


class SeedDemoTests(APITestCase):
    def seed(self, *args):
        call_command("seed_demo", *args, stdout=StringIO())

    def test_carga_los_datos_esperados(self):
        self.seed()
        self.assertEqual(Lead.objects.count(), 15)
        self.assertEqual(Interaccion.objects.count(), 13)
        self.assertEqual(Lead.objects.filter(estado="ganado").count(), 3)
        self.assertEqual(Lead.objects.filter(asignado_a__username="admin").count(), 4)

    def test_es_idempotente(self):
        self.seed()
        self.seed()
        self.assertEqual(Lead.objects.count(), 15)
        self.assertEqual(Interaccion.objects.count(), 13)
        self.assertEqual(User.objects.filter(username__in=["admin", "vendedor1"]).count(), 2)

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
        self.assertEqual(Lead.objects.count(), 16)
        self.seed("--reset")
        self.assertEqual(Lead.objects.count(), 15)
        self.assertFalse(Lead.objects.filter(correo="prueba@example.com").exists())
        self.assertEqual(Interaccion.objects.count(), 13)

    def test_metricas_reflejan_los_datos_semilla(self):
        self.seed()
        self.client.force_authenticate(User.objects.get(username="admin"))
        d = self.client.get("/api/metricas/").data
        self.assertEqual(d["total_leads"], 15)
        self.assertEqual(
            d["por_estado"],
            {"nuevo": 4, "contactado": 3, "cotizado": 3, "ganado": 3, "perdido": 2},
        )
        self.assertEqual(
            d["por_fuente"],
            {"landing": 4, "instagram": 4, "facebook": 2, "whatsapp": 3, "referido": 1, "otro": 1},
        )
        self.assertEqual(d["tasa_conversion"], 20.0)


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
