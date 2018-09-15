import threading
import time
import pytest
from selenium import webdriver
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.microsoft import EdgeChromiumDriverManager
from app import create_app


@pytest.fixture(scope="session")
def reels_app():
    """Crea la aplicación Flask para las pruebas de Selenium de reels."""
    flask_app = create_app()
    flask_app.config["TESTING"] = True
    flask_app.config["WTF_CSRF_ENABLED"] = False
    return flask_app


@pytest.fixture(scope="session")
def live_server(reels_app):
    """Levanta Flask en un hilo independiente para que Selenium pueda consultarlo."""
    port = 5000
    server_thread = threading.Thread(
        target=lambda: reels_app.run(host="127.0.0.1", port=port, use_reloader=False),
        daemon=True,
    )
    server_thread.start()
    time.sleep(1.5)
    yield f"http://127.0.0.1:{port}"


@pytest.fixture
def driver():
    """Configura el navegador Microsoft Edge con Selenium."""
    options = webdriver.EdgeOptions()
    # Comenta la línea de abajo si quieres ver el navegador abrirse visualmente
    options.add_argument("--headless")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--window-size=1920,1080")

    service = EdgeService(EdgeChromiumDriverManager().install())
    browser = webdriver.Edge(service=service, options=options)

    yield browser
    browser.quit()


@pytest.fixture(autouse=True)
def iniciar_sesion(driver, live_server, crear_usuario):
    """Inicia sesión con un Superadmin temporal de la base de pruebas."""
    usuario = crear_usuario(rol="Superadmin")
    driver.get(f"{live_server}/auth/login")
    driver.find_element(By.NAME, "email").send_keys(usuario.email)
    driver.find_element(By.NAME, "password").send_keys(usuario._password)
    driver.find_element(By.NAME, "captcha_text").send_keys("ABCD")
    driver.find_element(By.ID, "btnLogin").click()
    WebDriverWait(driver, 20).until(EC.url_contains("/dashboard"))


# ──────────────────────────────────────────────
# PRUEBAS DE INTERFAZ CON SELENIUM Y EDGE (/reels)
# ──────────────────────────────────────────────

def test_dashboard_reels_carga_correctamente(driver, live_server):
    """Verifica que el dashboard de reels cargue y responda en la interfaz."""
    driver.get(f"{live_server}/reels/")
    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.TAG_NAME, "body"))
    )
    assert "/reels" in driver.current_url


def test_vista_crear_reel_renderiza_campos(driver, live_server):
    """Verifica que /reels/crear muestre los campos principales del formulario."""
    driver.get(f"{live_server}/reels/crear")
    nombre_input = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.NAME, "nombre"))
    )
    duracion_input = driver.find_element(By.NAME, "duracion_total")

    assert nombre_input.is_displayed()
    assert duracion_input.is_displayed()


def test_crear_reel_valida_nombre_obligatorio(driver, live_server):
    """Verifica que el formulario rechace un reel sin nombre."""
    driver.get(f"{live_server}/reels/crear")
    nombre_input = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.NAME, "nombre"))
    )
    nombre_input.clear()

    driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()

    alerta = WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, ".swal2-popup"))
    )
    assert "Nombre requerido" in alerta.text


def test_crear_reel_parsea_duracion_coma(driver, live_server):
    """Verifica creación de reel con duración en formato 'min,seg' y redirección."""
    driver.get(f"{live_server}/reels/crear")
    nombre_input = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.NAME, "nombre"))
    )
    nombre_input.clear()
    nombre_input.send_keys("Reel Selenium Edge")

    duracion_input = driver.find_element(By.NAME, "duracion_total")
    duracion_input.clear()
    duracion_input.send_keys("2,15")

    driver.find_element(By.ID, "agregarVideoBtn").click()
    grupo_video = driver.find_element(By.CSS_SELECTOR, ".video-input-group")
    grupo_video.find_element(By.CSS_SELECTOR, ".temp-nombre").send_keys("Video Selenium")
    grupo_video.find_element(By.CSS_SELECTOR, ".temp-duracion").send_keys("0,30")
    grupo_video.find_element(By.CSS_SELECTOR, ".agregar-temp-video").click()
    driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()
    WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, ".swal2-confirm"))
    ).click()

    WebDriverWait(driver, 10).until(EC.url_to_be(f"{live_server}/reels/"))
    alerta = WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, ".alert-success"))
    )
    assert "Reel Selenium Edge" in alerta.text


def test_ver_reel_inexistente_redirige_con_alerta(driver, live_server):
    """Verifica que /reels/ver/<id_inexistente> redirija a /reels/ con mensaje."""
    driver.get(f"{live_server}/reels/ver/999999")
    WebDriverWait(driver, 10).until(EC.url_to_be(f"{live_server}/reels/"))

    alerta = WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, ".alert-danger"))
    )
    assert "Reel no encontrado" in alerta.text


def test_editar_reel_renderiza_y_redirige(driver, live_server):
    """Verifica que /reels/editar/<id> cargue el formulario y redirija a /reels/ver/<id>."""
    driver.get(f"{live_server}/reels/")
    enlaces_editar = driver.find_elements(By.CSS_SELECTOR, "a[href*='/reels/editar/']")
    if not enlaces_editar:
        pytest.skip("No hay reels disponibles para probar la edición")

    enlaces_editar[0].click()
    WebDriverWait(driver, 10).until(EC.url_contains("/reels/editar/"))

    nombre_input = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.NAME, "nombre"))
    )
    assert nombre_input.is_displayed()

    driver.find_element(By.CSS_SELECTOR, "button[type='submit']").click()
    WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, ".swal2-confirm"))
    ).click()
    WebDriverWait(driver, 10).until(EC.url_contains("/reels/ver/"))

    alerta = WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, ".alert-success"))
    )
    assert "Reel actualizado exitosamente" in alerta.text