import json
import re
import socket
import threading
from contextlib import contextmanager
from urllib.parse import urlparse

from playwright.sync_api import Page, expect, sync_playwright
from werkzeug.serving import make_server


# ---------------------------------------------------------------------------
# Infraestructura
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Helpers de UI
# ---------------------------------------------------------------------------

def _limpiar_interferencias_ui(page: Page) -> None:
    """Oculta menús flotantes o backdrops que puedan interceptar clics."""
    page.evaluate(
        """() => {
            document.querySelectorAll('.notif-menu, .dropdown-menu.show').forEach(el => {
                el.classList.remove('show');
                el.style.display = 'none';
            });
            document.querySelectorAll('.modal-backdrop').forEach(el => el.remove());
        }"""
    )


def _confirmar_sweetalert_si_existe(page: Page, timeout_ms: int = 3000) -> None:
    """Confirma un diálogo SweetAlert2 si aparece visible en pantalla."""
    boton_confirmar = page.locator(".swal2-confirm")
    try:
        boton_confirmar.first.wait_for(state="visible", timeout=timeout_ms)
    except Exception:
        return
    boton_confirmar.first.click()


def _consultar_reels_json(page: Page) -> list[dict]:
    """Consulta el endpoint POST `consultar=1` en /reels/ y devuelve la lista JSON."""
    reels = page.evaluate(
        """async () => {
            const form = new URLSearchParams();
            form.append('consultar', '1');
            const res = await fetch('/reels/', { method: 'POST', body: form });
            return await res.json();
        }"""
    )
    assert isinstance(reels, list)
    return reels


def _obtener_id_reel_por_nombre(page: Page, nombre: str) -> str | None:
    """Devuelve el `id` del reel con `nombre`, o None si no existe."""
    for item in _consultar_reels_json(page):
        if item.get("nombre") == nombre:
            return str(item["id"])
    return None


def _formatear_duracion_video_ui(duracion) -> str:
    """Convierte duración en segundos o 'm,ss' al formato 'm,ss' que espera el input."""
    texto = str(duracion or "20").strip()
    if "," in texto:
        return texto
    try:
        total_seg = int(float(texto))
    except ValueError:
        total_seg = 20
    mins, segs = divmod(max(1, total_seg), 60)
    return f"{mins},{segs:02d}"


def _garantizar_video_en_formulario(page: Page, video: dict) -> None:
    """Agrega el video en la UI usando el flujo real del formulario.

    Flujo real (ver plantilla /reels/crear y /reels/editar/<id>):
      1. Botón "Agregar video" (id=agregarVideoBtn)  -> crea un bloque .video-input-group
      2. Se rellenan .temp-nombre / .temp-duracion / .temp-patrocinador
      3. Botón verde .agregar-temp-video             -> vuelca el video a la tabla
    """
    nombre_video = str(video.get("nombre", "Video Inicial Alfa"))
    duracion_ui = _formatear_duracion_video_ui(video.get("duracion", 20))

    fila_vacia = page.locator("#videos-tbody tr", has_text="No hay videos agregados aún.")
    if fila_vacia.count() == 0:
        return  # ya hay videos en la tabla

    # 1) Crear el bloque de inputs temporales
    page.get_by_role("button", name="Agregar video").first.click()

    grupo = page.locator(".video-input-group").last
    expect(grupo).to_be_visible()

    # 2) Rellenar los inputs temporales (dentro del grupo recién creado)
    grupo.locator(".temp-nombre").fill(nombre_video)
    grupo.locator(".temp-duracion").fill(duracion_ui)

    patrocinador = video.get("patrocinador")
    if patrocinador is not None:
        grupo.locator(".temp-patrocinador").select_option(str(patrocinador))

    # 3) Confirmar con el check verde -> esto SÍ agrega el video a la tabla
    grupo.locator(".agregar-temp-video").click()

    # 4) Verificar que la fila vacía desapareció
    expect(fila_vacia).to_have_count(0)


def _agregar_video_extra_en_edicion(page: Page, nombre_video: str, duracion_ui: str) -> None:
    """Agrega un video adicional desde el formulario de edición."""
    page.get_by_role("button", name="Agregar video").first.click()

    grupo = page.locator(".video-input-group").last
    expect(grupo).to_be_visible()
    grupo.locator(".temp-nombre").fill(nombre_video)
    grupo.locator(".temp-duracion").fill(duracion_ui)
    grupo.locator(".agregar-temp-video").click()

    # Verificar que la fila del video aparece en la tabla en memoria
    expect(page.locator("#videos-tbody tr", has_text=nombre_video)).to_be_visible()


def _crear_reel_ui(
    page: Page,
    nombre: str,
    duracion_total: str = "2,30",
    videos: list[dict] | None = None,
) -> str:
    """Crea un reel en /reels/crear agregando al menos un video y retorna su ID."""
    page.goto("/reels/crear")
    _limpiar_interferencias_ui(page)

    nombre_input = page.locator('input[name="nombre"]')
    if nombre_input.count() > 0:
        nombre_input.first.fill(nombre)
    else:
        page.get_by_label(re.compile("Nombre del Reel", re.I)).first.fill(nombre)

    duracion_input = page.locator('input[name="duracion_total"]')
    if duracion_input.count() > 0:
        duracion_input.first.fill(duracion_total)
    else:
        page.get_by_label(re.compile("Duración total", re.I)).first.fill(duracion_total)

    primer_video = (
        videos[0]
        if videos
        else {"nombre": "Video Inicial Alfa", "duracion": 20, "patrocinador": None}
    )
    _garantizar_video_en_formulario(page, primer_video)

    boton_guardar = page.get_by_role("button", name="Guardar Reel")
    if boton_guardar.count() > 0:
        boton_guardar.first.click()
    else:
        page.locator('button[type="submit"]').last.click()

    _confirmar_sweetalert_si_existe(page)
    expect(page).to_have_url(re.compile(r"/reels/?$"))

    reel_id = _obtener_id_reel_por_nombre(page, nombre)
    assert reel_id is not None, f"No se encontró el reel '{nombre}' tras crearlo."
    return reel_id


def _eliminar_reel_ui(page: Page, reel_id: str) -> None:
    """Elimina un reel vía POST /reels/eliminar/<id> (form si existe, si no fetch)."""
    page.goto(f"/reels/ver/{reel_id}")
    _limpiar_interferencias_ui(page)

    form_eliminar = page.locator(f'form[action*="/reels/eliminar/{reel_id}"]')
    if form_eliminar.count() > 0:
        form_eliminar.first.locator('button[type="submit"]').first.click()
        _confirmar_sweetalert_si_existe(page)
    else:
        page.evaluate(
            """(reelId) => {
                const form = document.createElement('form');
                form.method = 'POST';
                form.action = `/reels/eliminar/${reelId}`;
                const csrf = document.querySelector('input[name="csrf_token"]');
                if (csrf) {
                    const hidden = document.createElement('input');
                    hidden.type = 'hidden';
                    hidden.name = 'csrf_token';
                    hidden.value = csrf.value;
                    form.appendChild(hidden);
                }
                document.body.appendChild(form);
                form.submit();
            }""",
            reel_id,
        )

    page.wait_for_url(re.compile(r"/reels/?$"))


def _guardar_formulario_reel(page: Page) -> None:
    """Pulsa 'Guardar Reel' (o el submit) y confirma SweetAlert si aparece."""
    boton_guardar = page.get_by_role("button", name="Guardar Reel")
    if boton_guardar.count() > 0:
        boton_guardar.first.click()
    else:
        page.locator('button[type="submit"]').last.click()
    _confirmar_sweetalert_si_existe(page)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

def test_reel_alfa_01_dashboard_y_consulta_ajax(app, client, superadmin):
    """Verifica carga de /reels/ y respuesta JSON en POST consultar."""
    with _levantar_servidor_temporal(app) as url:
        with _contexto_playwright_autenticado(app, client, url) as page:
            page.goto("/reels/")
            expect(page).to_have_url(re.compile(r"/reels/?$"))

            reels = _consultar_reels_json(page)
            for item in reels:
                assert "id" in item
                assert "nombre" in item
                assert "duracion_total" in item
                assert "videos_count" in item


def test_reel_alfa_02_crear_y_ver_detalle_reel(app, client, superadmin):
    """Verifica creación de reel con video y visualización en /reels/ver/<id>."""
    nombre_reel = "Reel Alfa Detalle"
    videos_iniciales = [{"nombre": "Spot Apertura", "duracion": 20, "patrocinador": None}]

    with _levantar_servidor_temporal(app) as url:
        with _contexto_playwright_autenticado(app, client, url) as page:
            reel_id = _crear_reel_ui(page, nombre_reel, duracion_total="1,30", videos=videos_iniciales)
            try:
                page.goto(f"/reels/ver/{reel_id}")
                expect(page).to_have_url(re.compile(rf"/reels/ver/{reel_id}$"))
                expect(page.get_by_text(nombre_reel)).to_be_visible()
            finally:
                _eliminar_reel_ui(page, reel_id)


def test_reel_alfa_03_editar_y_eliminar_reel(app, client, superadmin):
    """Verifica edición de reel en /reels/editar/<id> y eliminación en /reels/eliminar/<id>."""
    nombre_inicial = "Reel Alfa Editar"
    nombre_editado = "Reel Alfa Editado"

    with _levantar_servidor_temporal(app) as url:
        with _contexto_playwright_autenticado(app, client, url) as page:
            reel_id = _crear_reel_ui(page, nombre_inicial, duracion_total="2")

            page.goto(f"/reels/editar/{reel_id}")
            page.fill('input[name="nombre"]', nombre_editado)

            _guardar_formulario_reel(page)
            expect(page).to_have_url(re.compile(rf"/reels/ver/{reel_id}$"))
            expect(page.get_by_text("Reel actualizado exitosamente")).to_be_visible()
            expect(page.get_by_text(nombre_editado)).to_be_visible()

            _eliminar_reel_ui(page, reel_id)
            assert _obtener_id_reel_por_nombre(page, nombre_editado) is None


def test_reel_alfa_04_agregar_y_eliminar_video_en_reel(app, client, superadmin):
    """Verifica agregar y eliminar un video usando el formulario de edición.

    La vista de detalle (/reels/ver/<id>) es de solo lectura: solo lista los
    videos y enlaza a /reels/editar/<id>. El alta/baja de videos se hace en el
    formulario de edición (mismo JS que /reels/crear: .temp-* + .agregar-temp-video,
    y .eliminar-video en la tabla para quitarlos).
    """
    nombre_reel = "Reel Alfa Videos"
    nombre_video = "Video Comercial Alfa"

    with _levantar_servidor_temporal(app) as url:
        with _contexto_playwright_autenticado(app, client, url) as page:
            reel_id = _crear_reel_ui(page, nombre_reel, duracion_total="3")
            try:
                # 1) Agregar un video extra desde la edición
                page.goto(f"/reels/editar/{reel_id}")
                _limpiar_interferencias_ui(page)

                _agregar_video_extra_en_edicion(page, nombre_video, "0,45")

                _guardar_formulario_reel(page)
                expect(page).to_have_url(re.compile(rf"/reels/ver/{reel_id}$"))

                # 2) Verificar en el detalle que el video está
                expect(page.get_by_text(nombre_video)).to_be_visible()

                # 3) Eliminar el video desde la edición
                page.goto(f"/reels/editar/{reel_id}")
                _limpiar_interferencias_ui(page)

                fila_video = page.locator("#videos-tbody tr", has_text=nombre_video)
                expect(fila_video).to_be_visible()
                fila_video.locator(".eliminar-video").click()
                expect(page.locator("#videos-tbody tr", has_text=nombre_video)).to_have_count(0)

                _guardar_formulario_reel(page)
                expect(page).to_have_url(re.compile(rf"/reels/ver/{reel_id}$"))

                # 4) Verificar que el video ya no está en el detalle
                expect(page.get_by_text(nombre_video)).to_have_count(0)
            finally:
                _eliminar_reel_ui(page, reel_id)


def test_reel_alfa_05_reel_inexistente_redirige_a_dashboard(app, client, superadmin):
    """Verifica redirección a /reels/ con mensaje flash cuando el reel no existe."""
    with _levantar_servidor_temporal(app) as url:
        with _contexto_playwright_autenticado(app, client, url) as page:
            page.goto("/reels/ver/999999")
            expect(page).to_have_url(re.compile(r"/reels/?$"))
            expect(page.get_by_text("Reel no encontrado")).to_be_visible()