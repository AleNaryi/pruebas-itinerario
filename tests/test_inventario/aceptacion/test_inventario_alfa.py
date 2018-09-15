import re
import socket
import threading
from contextlib import contextmanager
from urllib.parse import urlparse

from playwright.sync_api import Page, expect, sync_playwright
from werkzeug.serving import make_server


@contextmanager
def _levantar_servidor_temporal(app):
    """Levanta la instancia `app` (ya apuntando a *_test) en un puerto efímero."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()

    server = make_server("127.0.0.1", port, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
        thread.join(timeout=5)


def _cookie_sesion_firmada(app, client, host: str) -> dict | None:
    """Firma la sesión autenticada de `client` para inyectarla en Playwright."""
    with client.session_transaction() as flask_sess:
        session_data = dict(flask_sess)

    serializer = app.session_interface.get_signing_serializer(app)
    if not serializer:
        return None

    return {
        "name": app.config.get("SESSION_COOKIE_NAME", "session"),
        "value": serializer.dumps(session_data),
        "domain": host,
        "path": "/",
        "httpOnly": True,
        "secure": False,
    }


@contextmanager
def _contexto_playwright_autenticado(app, client, base_url: str):
    """Crea un contexto de Playwright autenticado con la sesión activa de `client`."""
    host = urlparse(base_url).hostname or "127.0.0.1"
    cookie = _cookie_sesion_firmada(app, client, host)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(base_url=base_url)
        if cookie:
            context.add_cookies([cookie])
        try:
            yield context.new_page()
        finally:
            context.close()
            browser.close()


def _limpiar_interferencias_ui(page: Page) -> None:
    """Oculta menús flotantes o backdrops que bloqueen el puntero en Playwright."""
    page.evaluate(
        """() => {
            document.querySelectorAll('.notif-menu, .dropdown-menu.show').forEach(el => {
                el.classList.remove('show');
                el.style.display = 'none';
            });
            document.querySelectorAll('.modal-backdrop').forEach(el => el.remove());
        }"""
    )


def _consultar_recursos_json(page: Page) -> list[dict]:
    """Consulta el endpoint POST `consultar` en /inventario/ y devuelve la lista JSON."""
    recursos = page.evaluate(
        """async () => {
            const form = new URLSearchParams();
            form.append('consultar', '1');
            const res = await fetch('/inventario/', { method: 'POST', body: form });
            return await res.json();
        }"""
    )
    assert isinstance(recursos, list)
    return recursos


def _obtener_id_recurso_por_nombre(page: Page, nombre: str) -> str | None:
    """Devuelve el `id_activo` del recurso con `nombre`, o None si no existe."""
    for item in _consultar_recursos_json(page):
        if item.get("Nombre_Activo") == nombre:
            return str(item["id_activo"])
    return None

def _registrar_recurso(page: Page, nombre: str, descripcion: str = "Prueba aceptacion alfa") -> str:
    """Crea un recurso desde /inventario/crear y devuelve su ID obtenido del backend."""
    page.goto("/inventario/crear")
    page.fill('input[name="nombre"]', nombre)

    desc = page.locator('textarea[name="descripcion"], input[name="descripcion"]')
    if desc.count() > 0:
        desc.first.fill(descripcion)

    tipo = page.locator('select[name="tipo_id"]')
    if tipo.count() > 0 and tipo.locator("option").count() > 1:
        tipo.select_option(index=1)

    page.locator('button[type="submit"]').first.click()
    expect(page).to_have_url(re.compile(r"/inventario/?$"))

    recurso_id = _obtener_id_recurso_por_nombre(page, nombre)
    assert recurso_id is not None, f"No se encontró el recurso '{nombre}' tras registrarlo."
    return recurso_id

def _dar_de_baja_recurso(page: Page, recurso_id: str) -> None:
    """Elimina un recurso desde /inventario/eliminar/<id> confirmando SweetAlert2 si aparece."""
    page.goto(f"/inventario/eliminar/{recurso_id}")
    _limpiar_interferencias_ui(page)
    page.locator('button[type="submit"]').first.click()

    boton_confirmar = page.locator(".swal2-confirm")
    if boton_confirmar.count() > 0 and boton_confirmar.first.is_visible():
        boton_confirmar.first.click()

    expect(page).to_have_url(re.compile(r"/inventario/?$"))


def test_alfa_01_dashboard_y_consulta_ajax_recursos(app, client, superadmin):
    """Verifica carga de /inventario/ y respuesta JSON en consulta POST."""
    with _levantar_servidor_temporal(app) as url:
        with _contexto_playwright_autenticado(app, client, url) as page:
            with page.expect_response(
                lambda res: "/inventario" in res.url and res.request.method == "POST"
            ) as resp_info:
                page.goto("/inventario/")

            expect(page).to_have_url(re.compile(r"/inventario/?$"))
            response = resp_info.value
            if response.request.post_data and "consultar" in response.request.post_data:
                assert response.status == 200
                assert isinstance(response.json(), list)


def test_alfa_02_verificar_nombre_retorna_booleano(app, client, superadmin):
    """Verifica el endpoint POST verificar_nombre devolviendo la clave booleana `existe`."""
    with _levantar_servidor_temporal(app) as url:
        with _contexto_playwright_autenticado(app, client, url) as page:
            page.goto("/inventario/")
            data = page.evaluate(
                """async () => {
                    const form = new URLSearchParams();
                    form.append('verificar_nombre', 'NombreInexistente_Alfa_999');
                    const res = await fetch('/inventario/', { method: 'POST', body: form });
                    return await res.json();
                }"""
            )
            assert "existe" in data
            assert isinstance(data["existe"], bool)


def test_alfa_03_crear_y_consultar_detalle_recurso(app, client, superadmin):
    """Verifica creación de recurso y visualización de detalle en /inventario/ver/<id>."""
    nombre = "Activo Alfa Detalle"
    with _levantar_servidor_temporal(app) as url:
        with _contexto_playwright_autenticado(app, client, url) as page:
            recurso_id = _registrar_recurso(page, nombre)
            try:
                page.goto(f"/inventario/ver/{recurso_id}")
                expect(page).to_have_url(re.compile(rf"/inventario/ver/{recurso_id}$"))
                expect(page.get_by_text(nombre)).to_be_visible()
            finally:
                _dar_de_baja_recurso(page, recurso_id)


def test_alfa_04_editar_y_eliminar_recurso(app, client, superadmin):
    """Verifica edición de recurso en /inventario/editar/<id> y baja en /inventario/eliminar/<id>."""
    nombre_original = "Activo Alfa Editar"
    nombre_editado = "Activo Alfa Editado"
    with _levantar_servidor_temporal(app) as url:
        with _contexto_playwright_autenticado(app, client, url) as page:
            recurso_id = _registrar_recurso(page, nombre_original)

            page.goto(f"/inventario/editar/{recurso_id}")
            page.fill('input[name="nombre"]', nombre_editado)
            page.locator('button[type="submit"]').first.click()

            expect(page).to_have_url(re.compile(rf"/inventario/ver/{recurso_id}$"))
            expect(page.get_by_text("Recurso actualizado exitosamente")).to_be_visible()
            expect(page.get_by_text(nombre_editado)).to_be_visible()

            _dar_de_baja_recurso(page, recurso_id)
            assert _obtener_id_recurso_por_nombre(page, nombre_editado) is None


def test_alfa_05_asignar_y_devolver_recurso(app, client, superadmin, crear_usuario):
    """Verifica asignación de recurso a un usuario y devolución desde /inventario/gestion-asignaciones."""
    usuario = crear_usuario(rol="Usuario")
    nombre_recurso = "Activo Alfa Asignacion"

    with _levantar_servidor_temporal(app) as url:
        with _contexto_playwright_autenticado(app, client, url) as page:
            recurso_id = _registrar_recurso(page, nombre_recurso)
            try:
                page.goto(f"/inventario/asignar/{recurso_id}")
                select_usuario = page.locator('select[name="usuario_id"]')
                expect(select_usuario).to_be_visible()
                select_usuario.select_option(value=str(usuario.id))
                page.locator('button[type="submit"]').first.click()

                expect(page).to_have_url(re.compile(rf"/inventario/ver/{recurso_id}$"))
                expect(page.get_by_text("asignado correctamente")).to_be_visible()

                page.goto("/inventario/gestion-asignaciones")
                _limpiar_interferencias_ui(page)

                fila = page.locator("tr", has_text=nombre_recurso).first
                expect(fila).to_be_visible()

                boton_devolver = fila.locator("button.btn-confirm-devolver").first
                boton_devolver.scroll_into_view_if_needed()
                boton_devolver.click()

                boton_confirmar = page.locator(".swal2-confirm")
                if boton_confirmar.count() > 0 and boton_confirmar.first.is_visible():
                    boton_confirmar.first.click()

                expect(page).to_have_url(re.compile(r"/inventario/gestion-asignaciones$"))
                expect(page.get_by_text("Devolución procesada correctamente")).to_be_visible()
            finally:
                _dar_de_baja_recurso(page, recurso_id)


def test_alfa_06_recurso_inexistente_redirige_a_dashboard(app, client, superadmin):
    """Verifica redirección a /inventario/ con mensaje flash ante un recurso inexistente."""
    with _levantar_servidor_temporal(app) as url:
        with _contexto_playwright_autenticado(app, client, url) as page:
            page.goto("/inventario/ver/999999")
            expect(page).to_have_url(re.compile(r"/inventario/?$"))
            expect(page.get_by_text("Recurso no encontrado")).to_be_visible()