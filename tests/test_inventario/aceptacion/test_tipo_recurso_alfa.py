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


def _consultar_tipos_json(page: Page) -> list[dict]:
    """Consulta el endpoint POST `consultar_tipos` y retorna la lista JSON."""
    tipos = page.evaluate(
        """async () => {
            const form = new URLSearchParams();
            form.append('consultar_tipos', '1');
            const res = await fetch('/inventario/', { method: 'POST', body: form });
            return await res.json();
        }"""
    )
    assert isinstance(tipos, list)
    return tipos


def _agregar_tipo_recurso(page: Page, nombre: str, descripcion: str = "Tipo prueba alfa") -> dict:
    """Agrega un tipo de recurso vía POST `agregar_tipo_activo` y retorna la respuesta JSON."""
    data = page.evaluate(
        """async ({ nombre, descripcion }) => {
            const form = new URLSearchParams();
            form.append('agregar_tipo_activo', '1');
            form.append('nombre_tipo_activo', nombre);
            form.append('descripcion_tipo_activo', descripcion);
            const res = await fetch('/inventario/', { method: 'POST', body: form });
            return await res.json();
        }""",
        {"nombre": nombre, "descripcion": descripcion},
    )
    assert isinstance(data, dict)
    return data


def _buscar_tipo_recurso(page: Page, id_tipo: str) -> dict:
    """Busca un tipo de recurso por ID vía POST `buscar_tipos`."""
    data = page.evaluate(
        """async (idTipo) => {
            const form = new URLSearchParams();
            form.append('buscar_tipos', '1');
            form.append('idTipo', String(idTipo));
            const res = await fetch('/inventario/', { method: 'POST', body: form });
            return await res.json();
        }""",
        id_tipo,
    )
    assert isinstance(data, dict)
    return data


def _editar_tipo_recurso(page: Page, id_tipo: str, nombre: str, descripcion: str) -> dict:
    """Edita un tipo de recurso vía POST `editar_tipo_activo`."""
    data = page.evaluate(
        """async ({ idTipo, nombre, descripcion }) => {
            const form = new URLSearchParams();
            form.append('editar_tipo_activo', String(idTipo));
            form.append('nombre_tipo_activo', nombre);
            form.append('descripcion_tipo_activo', descripcion);
            const res = await fetch('/inventario/', { method: 'POST', body: form });
            return await res.json();
        }""",
        {"idTipo": id_tipo, "nombre": nombre, "descripcion": descripcion},
    )
    assert isinstance(data, dict)
    return data


def _eliminar_tipo_recurso(page: Page, id_tipo: str) -> dict:
    """Elimina un tipo de recurso vía POST `eliminar_tipo_activo`."""
    data = page.evaluate(
        """async (idTipo) => {
            const form = new URLSearchParams();
            form.append('eliminar_tipo_activo', String(idTipo));
            const res = await fetch('/inventario/', { method: 'POST', body: form });
            return await res.json();
        }""",
        id_tipo,
    )
    assert isinstance(data, dict)
    return data


def _obtener_id_tipo_por_nombre(page: Page, nombre: str) -> str | None:
    """Busca en `consultar_tipos` el `id_tipo_activo` correspondiente a `nombre`."""
    for item in _consultar_tipos_json(page):
        if item.get("Nombre") == nombre:
            return str(item["id_tipo_activo"])
    return None


def test_tipo_alfa_01_dashboard_y_consultar_tipos(app, client, superadmin):
    """Verifica carga de /inventario/ y respuesta JSON en POST consultar_tipos."""
    with _levantar_servidor_temporal(app) as url:
        with _contexto_playwright_autenticado(app, client, url) as page:
            page.goto("/inventario/")
            expect(page).to_have_url(re.compile(r"/inventario/?$"))

            tipos = _consultar_tipos_json(page)
            for tipo in tipos:
                assert "id_tipo_activo" in tipo
                assert "Nombre" in tipo
                assert "Descripcion_tipo" in tipo


def test_tipo_alfa_02_agregar_y_buscar_tipo_recurso(app, client, superadmin):
    """Verifica alta con `agregar_tipo_activo` y consulta puntual con `buscar_tipos`."""
    nombre_tipo = "Tipo Recurso Alfa 01"
    descripcion_tipo = "Descripcion tipo recurso alfa 01"

    with _levantar_servidor_temporal(app) as url:
        with _contexto_playwright_autenticado(app, client, url) as page:
            page.goto("/inventario/")
            resp_alta = _agregar_tipo_recurso(page, nombre_tipo, descripcion_tipo)
            assert resp_alta.get("mensaje") == "Tipo de recurso registrado correctamente"

            id_tipo = _obtener_id_tipo_por_nombre(page, nombre_tipo)
            assert id_tipo is not None

            try:
                busqueda = _buscar_tipo_recurso(page, id_tipo)
                assert busqueda.get("status") is True
                assert busqueda["datos"]["Nombre"] == nombre_tipo
                assert busqueda["datos"]["Descripcion_tipo"] == descripcion_tipo
            finally:
                _eliminar_tipo_recurso(page, id_tipo)


def test_tipo_alfa_03_editar_y_eliminar_tipo_recurso(app, client, superadmin):
    """Verifica edición con `editar_tipo_activo` y eliminación con `eliminar_tipo_activo`."""
    nombre_inicial = "Tipo Recurso Alfa Editar"
    nombre_editado = "Tipo Recurso Alfa Editado"
    desc_editada = "Descripcion actualizada tipo recurso"

    with _levantar_servidor_temporal(app) as url:
        with _contexto_playwright_autenticado(app, client, url) as page:
            page.goto("/inventario/")
            _agregar_tipo_recurso(page, nombre_inicial, "Descripcion inicial")
            id_tipo = _obtener_id_tipo_por_nombre(page, nombre_inicial)
            assert id_tipo is not None

            resp_editar = _editar_tipo_recurso(page, id_tipo, nombre_editado, desc_editada)
            assert resp_editar.get("mensaje") == "Tipo de recurso actualizado correctamente"

            busqueda_editada = _buscar_tipo_recurso(page, id_tipo)
            assert busqueda_editada.get("status") is True
            assert busqueda_editada["datos"]["Nombre"] == nombre_editado
            assert busqueda_editada["datos"]["Descripcion_tipo"] == desc_editada

            resp_eliminar = _eliminar_tipo_recurso(page, id_tipo)
            assert resp_eliminar.get("mensaje") == "Tipo de recurso eliminado correctamente"
            assert _obtener_id_tipo_por_nombre(page, nombre_editado) is None


def test_tipo_alfa_04_buscar_tipo_inexistente_retorna_status_false(app, client, superadmin):
    """Verifica que `buscar_tipos` con un ID inexistente devuelve `status: False`."""
    with _levantar_servidor_temporal(app) as url:
        with _contexto_playwright_autenticado(app, client, url) as page:
            page.goto("/inventario/")
            resultado = _buscar_tipo_recurso(page, "999999")
            assert resultado.get("status") is False
            assert resultado.get("datos") is None