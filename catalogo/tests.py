from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from catalogo.models import MAPA_EMBED_POR_DEFECTO, Contacto, Favorito, ItemPedido, Pedido, Ramo, TipoFlor

User = get_user_model()
CLAVE = "x-Segura-123"


def crear_usuario(nombre="Ana", email="ana@example.com", clave=CLAVE, **extra):
    return User.objects.create_user(username=nombre, email=email, password=clave, **extra)


class Base(TestCase):
    def get(self, nombre, **kw):
        return self.client.get(reverse(f"catalogo:{nombre}"), secure=True, **kw)

    def post(self, nombre, args=None, data=None):
        return self.client.post(reverse(f"catalogo:{nombre}", args=args), data or {}, secure=True)


class PantallasTests(Base):
    def test_carga_idempotente(self):
        call_command("cargar_datos")
        call_command("cargar_datos")
        self.assertEqual((TipoFlor.objects.count(), Ramo.objects.count(), Contacto.objects.count()), (9, 7, 1))

    def test_pantallas_individuales(self):
        call_command("cargar_datos")
        r = self.get("inicio")
        self.assertContains(r, "Convierte un día ordinario")
        self.assertNotContains(r, "Ramo Dulce Amanecer")
        r = self.get("catalogo")
        for t in ("Ramo Dulce Amanecer", "Ramo Ternura", "Gerberas", "Ramos disponibles", "Flores disponibles"):
            self.assertContains(r, t)
        r = self.get("contacto")
        for t in ("C. Mexicali 9021, Magisterial, 22470 Tijuana, B.C.", "facebook.com/share/18A2WsrtXo", "instagram.com/flormia_gift"):
            self.assertContains(r, t)
        self.assertContains(self.get("cuenta"), "Crear cuenta nueva")

    def test_nav_cambia_con_sesion(self):
        self.assertContains(self.get("inicio"), "Iniciar sesión")
        crear_usuario()
        self.client.login(username="ana@example.com", password=CLAVE)
        self.assertContains(self.get("inicio"), "Mi cuenta")


class SesionTests(Base):
    def setUp(self):
        call_command("cargar_datos")
        self.ramo = Ramo.objects.first()

    def test_anonimo_redirige_y_no_guarda(self):
        for nombre in ("favorito_alternar", "pedido_agregar"):
            r = self.post(nombre, [self.ramo.pk])
            self.assertEqual(r.status_code, 302)
            self.assertTrue(r["Location"].startswith(reverse("catalogo:cuenta")))
        self.assertEqual((Favorito.objects.count(), Pedido.objects.count(), ItemPedido.objects.count()), (0, 0, 0))

    def test_registro_y_login(self):
        r = self.post("cuenta", data={"accion": "registro", "username": "Luz María", "email": "Luz@Example.com",
                                      "password1": "Flor-segura-2026", "password2": "Flor-segura-2026"})
        self.assertEqual(r.status_code, 302)
        self.assertContains(self.get("cuenta"), "Hola, Luz María")
        self.assertEqual(User.objects.get().email, "luz@example.com")  # se guarda en minúsculas
        self.post("salir")
        r = self.post("cuenta", data={"accion": "login", "username": "LUZ@example.com", "password": "Flor-segura-2026"})
        self.assertEqual(r.status_code, 302)
        self.assertContains(self.get("cuenta"), "Hola, Luz María")

    def test_login_incorrecto_mensaje_claro(self):
        crear_usuario()
        for correo, clave in (("ana@example.com", "mala"), ("nadie@example.com", CLAVE)):
            r = self.post("cuenta", data={"accion": "login", "username": correo, "password": clave})
            self.assertEqual(r.status_code, 200)
            self.assertContains(r, "El correo electrónico o la contraseña son incorrectos.")

    def test_login_no_acepta_el_nombre(self):
        crear_usuario()
        r = self.post("cuenta", data={"accion": "login", "username": "Ana", "password": CLAVE})
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, "Hola, Ana")


class UsuarioPersonalizadoTests(Base):
    def test_modelo_configurado(self):
        from django.conf import settings
        self.assertEqual(settings.AUTH_USER_MODEL, "catalogo.Usuario")
        self.assertEqual(User.USERNAME_FIELD, "email")
        self.assertEqual(User.REQUIRED_FIELDS, ["username"])
        self.assertTrue(User._meta.get_field("email").unique)
        self.assertFalse(User._meta.get_field("username").unique)
        for modelo in (Favorito, Pedido):
            self.assertIs(modelo._meta.get_field("usuario").remote_field.model, User)

    def test_nombres_repetidos_si_correos_distintos_no(self):
        crear_usuario("Ana", "ana1@example.com")
        crear_usuario("Ana", "ana2@example.com")
        self.assertEqual(User.objects.filter(username="Ana").count(), 2)
        with self.assertRaises(Exception):
            crear_usuario("Otra", "ANA1@example.com")  # mismo correo en otra capitalización

    def test_correo_obligatorio(self):
        with self.assertRaises(ValueError):
            User.objects.create_user(username="Sin correo", email="", password=CLAVE)

    def test_registro_nombre_repetido_permitido(self):
        crear_usuario("Ana", "ana1@example.com")
        r = self.post("cuenta", data={"accion": "registro", "username": "Ana", "email": "ana2@example.com",
                                      "password1": "Flor-segura-2026", "password2": "Flor-segura-2026"})
        self.assertEqual(r.status_code, 302)
        self.assertEqual(User.objects.filter(username="Ana").count(), 2)

    def test_registro_correo_repetido_muestra_error_en_espanol(self):
        crear_usuario()
        for correo in ("ana@example.com", "ANA@Example.com"):
            r = self.post("cuenta", data={"accion": "registro", "username": "Otra", "email": correo,
                                          "password1": "Flor-segura-2026", "password2": "Flor-segura-2026"})
            self.assertEqual(r.status_code, 200)
            self.assertContains(r, "Este correo electrónico ya está registrado.")
        self.assertEqual(User.objects.count(), 1)

    def test_registro_campos_obligatorios_y_contrasenas(self):
        r = self.post("cuenta", data={"accion": "registro", "username": "", "email": "",
                                      "password1": "", "password2": ""})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(User.objects.count(), 0)
        r = self.post("cuenta", data={"accion": "registro", "username": "Luz", "email": "luz@example.com",
                                      "password1": "Flor-segura-2026", "password2": "otra-distinta-99"})
        self.assertContains(r, "Las contraseñas no coinciden.")
        r = self.post("cuenta", data={"accion": "registro", "username": "Luz", "email": "no-es-correo",
                                      "password1": "Flor-segura-2026", "password2": "Flor-segura-2026"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(User.objects.count(), 0)

    def test_formularios_piden_nombre_correo_y_contrasena(self):
        r = self.get("cuenta")
        for t in ("Nombre", "Correo electrónico", "Contraseña", 'type="email"', 'name="username"'):
            self.assertContains(r, t)

    def test_createsuperuser_con_correo(self):
        import os
        from unittest import mock
        with mock.patch.dict(os.environ, {"DJANGO_SUPERUSER_PASSWORD": "Admin-segura-2026"}):
            call_command("createsuperuser", interactive=False, email="Admin@Flormia.mx", username="Admin Flormia")
        u = User.objects.get()
        self.assertEqual((u.email, u.username, u.is_staff, u.is_superuser), ("admin@flormia.mx", "Admin Flormia", True, True))

    def test_admin_login_con_correo(self):
        crear_usuario("Admin", "admin@flormia.mx", is_staff=True, is_superuser=True)
        r = self.client.post("/admin/login/", {"username": "ADMIN@flormia.mx", "password": CLAVE, "next": "/admin/"}, secure=True)
        self.assertEqual(r.status_code, 302)
        self.assertEqual(self.client.get("/admin/", secure=True).status_code, 200)

    def test_admin_login_incorrecto(self):
        crear_usuario("Admin", "admin@flormia.mx", is_staff=True, is_superuser=True)
        r = self.client.post("/admin/login/", {"username": "admin@flormia.mx", "password": "mala", "next": "/admin/"}, secure=True)
        self.assertEqual(r.status_code, 200)

    def test_admin_lista_alta_y_edicion_de_usuarios(self):
        crear_usuario("Admin", "admin@flormia.mx", is_staff=True, is_superuser=True)
        cliente = crear_usuario("Clienta", "clienta@example.com")
        self.client.login(username="admin@flormia.mx", password=CLAVE)
        self.assertContains(self.client.get("/admin/catalogo/usuario/", secure=True), "clienta@example.com")
        self.assertEqual(self.client.get("/admin/catalogo/usuario/add/", secure=True).status_code, 200)
        r = self.client.post("/admin/catalogo/usuario/add/", {
            "email": "NUEVA@example.com", "username": "Clienta", "password1": "Flor-segura-2026",
            "password2": "Flor-segura-2026"}, secure=True)
        self.assertEqual(r.status_code, 302)
        self.assertTrue(User.objects.filter(email="nueva@example.com", username="Clienta").exists())  # nombre repetido
        self.assertEqual(self.client.get(f"/admin/catalogo/usuario/{cliente.pk}/change/", secure=True).status_code, 200)
        # correo duplicado en el admin
        r = self.client.post("/admin/catalogo/usuario/add/", {
            "email": "clienta@example.com", "username": "X", "password1": "Flor-segura-2026",
            "password2": "Flor-segura-2026"}, secure=True)
        self.assertContains(r, "ya está registrado")


class UsuarioTests(Base):
    def setUp(self):
        call_command("cargar_datos")
        self.user = crear_usuario()
        self.client.login(username="ana@example.com", password=CLAVE)
        self.ramo = Ramo.objects.first()

    def test_favoritos(self):
        self.post("favorito_alternar", [self.ramo.pk])
        self.assertEqual(Favorito.objects.filter(usuario=self.user).count(), 1)
        self.assertContains(self.get("cuenta"), self.ramo.nombre)
        self.post("favorito_alternar", [self.ramo.pk])
        self.assertEqual(Favorito.objects.count(), 0)

    def test_pedido_sumar_restar_quitar_confirmar(self):
        self.post("pedido_agregar", [self.ramo.pk])
        self.post("pedido_agregar", [self.ramo.pk])
        item = ItemPedido.objects.get()
        self.assertEqual(item.cantidad, 2)
        self.post("item_sumar", [item.pk])
        item.refresh_from_db()
        self.assertEqual(item.cantidad, 3)
        self.post("item_restar", [item.pk])
        item.refresh_from_db()
        self.assertEqual(item.cantidad, 2)
        r = self.client.get(reverse("catalogo:cuenta") + "?tab=pedidos", secure=True)
        self.assertContains(r, "Ir al espacio de pagos")
        self.post("pago", data={"forma_pago": "efectivo", "entrega": "recoger"})
        self.assertEqual(Pedido.objects.get().estado, Pedido.CONFIRMADO)
        self.post("item_sumar", [item.pk])
        self.assertEqual(Pedido.objects.get().estado, Pedido.PENDIENTE)
        self.post("item_quitar", [item.pk])
        self.assertEqual(ItemPedido.objects.count(), 0)

    def test_restar_a_cero_elimina(self):
        self.post("pedido_agregar", [self.ramo.pk])
        self.post("item_restar", [ItemPedido.objects.get().pk])
        self.assertEqual(ItemPedido.objects.count(), 0)

    def test_favorito_a_pedido(self):
        self.post("favorito_alternar", [self.ramo.pk])
        self.post("favorito_a_pedido", [self.ramo.pk])
        self.assertEqual((Favorito.objects.count(), ItemPedido.objects.count()), (0, 1))

    def test_no_toca_items_ajenos(self):
        otro = crear_usuario("Otro", "otro@example.com")
        p = Pedido.objects.create(usuario=otro)
        item = ItemPedido.objects.create(pedido=p, ramo=self.ramo)
        self.assertEqual(self.post("item_sumar", [item.pk]).status_code, 404)

    def test_get_no_permitido(self):
        r = self.client.get(reverse("catalogo:pedido_agregar", args=[self.ramo.pk]), secure=True)
        self.assertEqual(r.status_code, 405)


class CatalogoPedidoYPagoTests(Base):
    def setUp(self):
        call_command("cargar_datos")
        self.user = crear_usuario()
        self.ramo = Ramo.objects.first()

    def entrar(self):
        self.client.login(username="ana@example.com", password=CLAVE)

    def test_panel_sin_sesion_y_boton_pago_deshabilitado(self):
        r = self.get("catalogo")
        self.assertContains(r, "Tu pedido")
        self.assertContains(r, "Inicia sesión para añadir ramos")
        self.assertContains(r, "disabled>Ir al espacio de pagos")
        self.assertNotContains(r, reverse("catalogo:pago"))

    def test_nav_solo_cuatro_enlaces(self):
        r = self.get("catalogo")
        nav = r.content.decode().split("<nav")[1].split("</nav>")[0]
        self.assertEqual(nav.count("<a "), 4)

    def test_panel_en_catalogo_con_acciones_y_retorno(self):
        self.entrar()
        self.assertContains(self.get("catalogo"), "Aún no has añadido ramos")
        destino = reverse("catalogo:catalogo") + "#ramos"
        r = self.post("pedido_agregar", [self.ramo.pk])
        self.assertEqual(r["Location"], destino)
        r = self.get("catalogo")
        self.assertContains(r, "Eliminar")
        self.assertContains(r, 'href="%s">Ir al espacio de pagos' % reverse("catalogo:pago"))
        item = ItemPedido.objects.get()
        for nombre, cantidad in (("item_sumar", 2), ("item_restar", 1)):
            r = self.client.post(reverse(f"catalogo:{nombre}", args=[item.pk]), {"next": destino}, secure=True)
            self.assertEqual(r["Location"], destino)
            item.refresh_from_db()
            self.assertEqual(item.cantidad, cantidad)
        r = self.client.post(reverse("catalogo:item_quitar", args=[item.pk]), {"next": destino}, secure=True)
        self.assertEqual(r["Location"], destino)
        self.assertEqual(ItemPedido.objects.count(), 0)

    def test_next_externo_se_ignora(self):
        self.entrar()
        self.post("pedido_agregar", [self.ramo.pk])
        item = ItemPedido.objects.get()
        r = self.client.post(reverse("catalogo:item_sumar", args=[item.pk]), {"next": "https://malo.example/"}, secure=True)
        self.assertEqual(r["Location"], reverse("catalogo:cuenta") + "?tab=pedidos")

    def test_pago_sin_sesion_redirige_y_no_guarda(self):
        r = self.get("pago")
        self.assertTrue(r["Location"].startswith(reverse("catalogo:cuenta")))
        r = self.post("pago", data={"forma_pago": "efectivo", "entrega": "recoger"})
        self.assertTrue(r["Location"].startswith(reverse("catalogo:cuenta")))
        self.assertEqual(Pedido.objects.count(), 0)

    def test_pago_vacio_regresa_al_catalogo(self):
        self.entrar()
        r = self.get("pago")
        self.assertEqual(r["Location"], reverse("catalogo:catalogo") + "#ramos")

    def test_pago_desglose_y_confirmacion(self):
        self.entrar()
        self.post("pedido_agregar", [self.ramo.pk])
        self.post("pedido_agregar", [self.ramo.pk])
        r = self.get("pago")
        self.assertContains(r, "Espacio de pagos")
        self.assertContains(r, self.ramo.nombre)
        self.assertContains(r, "Total a pagar")
        self.assertContains(r, "Transferencia bancaria")
        self.assertContains(r, "Confirmar y guardar pedido")
        # Datos incompletos: no confirma.
        self.post("pago", data={"forma_pago": "efectivo"})
        self.assertEqual(Pedido.objects.get().estado, Pedido.PENDIENTE)
        # Domicilio exige dirección.
        r = self.post("pago", data={"forma_pago": "efectivo", "entrega": "domicilio"})
        self.assertContains(r, "Escribe la dirección")
        self.assertEqual(Pedido.objects.get().estado, Pedido.PENDIENTE)
        # Confirmación válida.
        r = self.post("pago", data={"forma_pago": "transferencia", "entrega": "domicilio",
                                    "direccion_entrega": "Calle 1, Centro"})
        self.assertEqual(r.status_code, 302)
        p = Pedido.objects.get()
        self.assertEqual((p.estado, p.forma_pago, p.entrega, p.direccion_entrega),
                         (Pedido.CONFIRMADO, "transferencia", "domicilio", "Calle 1, Centro"))
        self.assertIsNotNone(p.confirmado_en)
        self.assertEqual(p.total, self.ramo.precio * 2)


class InspeccionarRamoTests(Base):
    def setUp(self):
        call_command("cargar_datos")
        self.ramo = Ramo.objects.get(nombre="Ramo Primavera")
        self.url = reverse("catalogo:detalle_ramo", args=[self.ramo.pk])

    def test_carga_idempotente_de_flores_por_ramo(self):
        self.assertEqual(sorted(self.ramo.flores.values_list("nombre", flat=True)), ["Peonías", "Tulipanes"])
        self.assertTrue(all(r.flores.exists() for r in Ramo.objects.all()))
        # No sobrescribe lo editado en el admin ni duplica.
        self.ramo.flores.set(TipoFlor.objects.filter(nombre="Rosas"))
        call_command("cargar_datos")
        self.assertEqual(list(self.ramo.flores.values_list("nombre", flat=True)), ["Rosas"])
        self.assertEqual(Ramo.objects.count(), 7)

    def test_catalogo_tiene_boton_y_no_muestra_flores_del_ramo(self):
        r = self.get("catalogo")
        self.assertContains(r, self.url)
        self.assertContains(r, "Inspeccionar ramo", count=7)
        self.assertNotContains(r, "Flores que contiene este ramo")
        html = r.content.decode()
        seccion_ramos = html.split('id="ramos"')[1].split('id="flores"')[0]
        # Descripción de Peonías: solo existe en "Flores disponibles" y en el detalle.
        self.assertNotIn("románticas y exuberantes", seccion_ramos)
        self.assertIn("Me gusta", seccion_ramos)
        self.assertIn("Pedir / Añadir", seccion_ramos)

    def test_detalle_muestra_datos_y_flores(self):
        r = self.client.get(self.url, secure=True)
        for t in (self.ramo.nombre, self.ramo.descripcion, "Flores que contiene este ramo",
                  "Tulipanes", "Peonías", "románticas y exuberantes", "Me gusta", "Pedir / Añadir",
                  reverse("catalogo:catalogo") + "#ramos"):
            self.assertContains(r, t)
        self.assertNotContains(r, "Girasoles")
        nav = r.content.decode().split("<nav")[1].split("</nav>")[0]
        self.assertEqual(nav.count("<a "), 4)

    def test_detalle_sin_flores_o_inactivas(self):
        self.ramo.flores.clear()
        self.assertContains(self.client.get(self.url, secure=True), "Aún no hay flores asignadas")
        peonias = TipoFlor.objects.get(nombre="Peonías")
        self.ramo.flores.add(peonias)
        TipoFlor.objects.filter(pk=peonias.pk).update(activo=False)
        r = self.client.get(self.url, secure=True)
        self.assertNotContains(r, "románticas y exuberantes")
        self.assertContains(r, "Aún no hay flores asignadas")

    def test_detalle_404(self):
        self.assertEqual(self.client.get(reverse("catalogo:detalle_ramo", args=[99999]), secure=True).status_code, 404)
        Ramo.objects.filter(pk=self.ramo.pk).update(activo=False)
        self.assertEqual(self.client.get(self.url, secure=True).status_code, 404)

    def test_anonimo_desde_detalle_va_a_cuenta_sin_guardar(self):
        for nombre in ("favorito_alternar", "pedido_agregar"):
            r = self.client.post(reverse(f"catalogo:{nombre}", args=[self.ramo.pk]), {"next": self.url}, secure=True)
            self.assertEqual(r.status_code, 302)
            self.assertTrue(r["Location"].startswith(reverse("catalogo:cuenta")))
            self.assertIn(self.url, r["Location"])
        self.assertEqual((Favorito.objects.count(), Pedido.objects.count(), ItemPedido.objects.count()), (0, 0, 0))

    def test_login_regresa_al_detalle(self):
        crear_usuario()
        r = self.client.post(reverse("catalogo:cuenta"), {"accion": "login", "username": "ana@example.com",
                             "password": CLAVE, "next": self.url}, secure=True)
        self.assertEqual(r["Location"], self.url)

    def test_con_sesion_regresa_al_mismo_detalle(self):
        crear_usuario()
        self.client.login(username="ana@example.com", password=CLAVE)
        for nombre in ("favorito_alternar", "pedido_agregar"):
            r = self.client.post(reverse(f"catalogo:{nombre}", args=[self.ramo.pk]), {"next": self.url}, secure=True)
            self.assertEqual(r["Location"], self.url)
        self.assertEqual((Favorito.objects.count(), ItemPedido.objects.get().cantidad), (1, 1))
        r = self.client.get(self.url, secure=True)
        self.assertContains(r, "Te gusta")
        self.assertContains(r, "En tus pedidos: 1")


MAPA_URL_EXACTA = (
    "https://www.google.com/maps/embed?pb=!1m18!1m12!1m3!1d3363.342344589897!2d-116.90261643471327!3d32.54370742916644"
    "!2m3!1f0!2f0!3f0!3m2!1i1024!2i768!4f13.1!3m3!1m2!1s0x80d947004e0b7bc7%3A0x252f621244cb005d"
    "!2sFloreria%20y%20papeler%C3%ADa!5e0!3m2!1ses!2smx!4v1796455063775!5m2!1ses!2smx"
)


class PortadaTests(Base):
    def test_portada_una_sola_vista_con_flor_decorativa(self):
        r = self.get("inicio")
        html = r.content.decode()
        self.assertIn('<body class="pagina-inicio">', html)
        self.assertContains(r, 'class="hero-flor"')
        self.assertContains(r, "flor-ramo-decorativo.svg")
        self.assertContains(r, 'alt="" aria-hidden="true"')
        self.assertContains(r, "Ver ramos")
        self.assertContains(r, "Ver flores")
        self.assertNotContains(r, "Ramo Dulce Amanecer")

    def test_otras_pantallas_no_son_portada(self):
        for nombre in ("catalogo", "contacto", "cuenta"):
            self.assertNotIn("pagina-inicio", self.get(nombre).content.decode())

    def test_svg_decorativo_existe_y_es_valido(self):
        from pathlib import Path
        import xml.etree.ElementTree as ET
        ruta = Path(__file__).resolve().parent / "static" / "catalogo" / "img" / "flor-ramo-decorativo.svg"
        self.assertEqual(ET.parse(ruta).getroot().tag, "{http://www.w3.org/2000/svg}svg")

    def test_css_portada(self):
        from pathlib import Path
        css = (Path(__file__).resolve().parent / "static" / "catalogo" / "css" / "styles.css").read_text(encoding="utf-8")
        for t in ("pointer-events:none", "overflow:hidden", "max-width:768px"):
            self.assertIn(t, css)


class MapaContactoTests(Base):
    def setUp(self):
        call_command("cargar_datos")
        self.contacto = Contacto.objects.get()

    def test_valor_por_defecto_exacto(self):
        self.assertEqual(MAPA_EMBED_POR_DEFECTO, MAPA_URL_EXACTA)
        self.assertEqual(self.contacto.mapa_embed, MAPA_URL_EXACTA)

    def test_carga_de_datos_no_pisa_el_mapa_editado(self):
        Contacto.objects.update(mapa_embed="")
        call_command("cargar_datos")
        self.assertEqual(Contacto.objects.get().mapa_embed, "")

    def test_iframe_y_boton_de_google_maps(self):
        r = self.get("contacto")
        self.assertContains(r, "<iframe")
        self.assertContains(r, 'loading="lazy"')
        self.assertContains(r, 'referrerpolicy="strict-origin-when-cross-origin"')
        self.assertContains(r, 'width="100%" height="350"')
        self.assertContains(r, "!2sFloreria%20y%20papeler%C3%ADa!5e0")
        self.assertContains(r, 'href="https://maps.app.goo.gl/89q8dYodAQjtkzys7" target="_blank"')
        self.assertContains(r, "Abrir en Google Maps")

    def test_mapa_vacio_oculta_iframe_pero_deja_el_boton(self):
        Contacto.objects.update(mapa_embed="")
        r = self.get("contacto")
        self.assertNotContains(r, "<iframe")
        self.assertContains(r, "https://maps.app.goo.gl/89q8dYodAQjtkzys7")

    def test_acepta_codigo_iframe_pegado(self):
        Contacto.objects.update(mapa_embed='<iframe src="%s" width="600" height="450"></iframe>' % MAPA_URL_EXACTA)
        self.assertContains(self.get("contacto"), "!2sFloreria%20y%20papeler%C3%ADa!5e0")

    def test_rechaza_urls_que_no_son_de_google_maps(self):
        for malo in ("javascript:alert(1)", "https://sitio-malo.example/mapa", '<iframe src="https://malo.example/"></iframe>'):
            Contacto.objects.update(mapa_embed=malo)
            r = self.get("contacto")
            self.assertNotContains(r, "<iframe")
            self.assertNotContains(r, "malo.example")
