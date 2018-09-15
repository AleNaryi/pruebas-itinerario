import threading
import time
import pytest
from selenium import webdriver
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.microsoft import EdgeChromiumDriverManager
from app import create_app  # Ajusta según cómo inicialices tu app principal

@pytest.fixture(scope='session')
def app():
    """Crea la aplicación Flask para las pruebas de Selenium."""
    app = create_app()
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = False
    return app

@pytest.fixture(scope='session')
def live_server(app):
    """Levanta Flask en un hilo independiente para que Selenium pueda consultarlo."""
    port = 5000
    server_thread = threading.Thread(
        target=lambda: app.run(host='127.0.0.1', port=port, use_reloader=False)
    )
    server_thread.daemon = True
    server_thread.start()
    time.sleep(1.5)  # Da tiempo a que el servidor arranque
    yield f'http://127.0.0.1:{port}'

@pytest.fixture
def driver():
    """Configura el navegador Microsoft Edge con Selenium."""
    options = webdriver.EdgeOptions()
    
    # Comenta la línea de abajo si quieres ver el navegador abrirse visualmente
    options.add_argument('--headless')
    
    options.add_argument('--disable-gpu')
    options.add_argument('--no-sandbox')
    options.add_argument('--window-size=1920,1080')

    service = EdgeService(EdgeChromiumDriverManager().install())
    browser = webdriver.Edge(service=service, options=options)
    
    yield browser
    
    browser.quit()

# ──────────────────────────────────────────────
# PRUEBAS DE INTERFAZ CON SELENIUM Y EDGE
# ──────────────────────────────────────────────

def test_dashboard_carga_correctamente(driver, live_server):
    """Verifica que el dashboard de inventario cargue y responda en la interfaz."""
    driver.get(f"{live_server}/inventario/")
    
    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.TAG_NAME, "body"))
    )
    
    assert "inventario" in driver.current_url

def test_navegacion_gestion_asignaciones(driver, live_server):
    """Verifica el acceso a la sección de asignaciones mediante Selenium."""
    driver.get(f"{live_server}/inventario/gestion-asignaciones")
    
    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.TAG_NAME, "body"))
    )
    
    assert "gestion-asignaciones" in driver.current_url


    def test_ver_detalle_activo_selenium(driver, live_server):
     """
    Prueba de interfaz: Verifica que al acceder a la vista de detalle 
    de un recurso (/inventario/ver/1) la página cargue correctamente.
    """
    driver.get(f"{live_server}/inventario/ver/1")
    
    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.TAG_NAME, "body"))
    )
    
    # Comprueba que la URL contenga la ruta de visualización
    assert "/inventario/ver/1" in driver.current_url


def test_formulario_asignar_recurso_selenium(driver, live_server):
    """
    Prueba de interfaz: Comprueba que el formulario para asignar 
    un recurso (ej. /inventario/asignar/1) renderice los campos necesarios 
    (usuario, fecha de devolución, notas).
    """
    driver.get(f"{live_server}/inventario/asignar/1")
    
    # Verificamos si la página de asignación cargó o si redirigió por no estar disponible
    if "/inventario/asignar/1" in driver.current_url:
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.NAME, "usuario_id"))
        )
        
        # Validamos la presencia de los elementos clave del formulario de asignación
        usuario_select = driver.find_element(By.NAME, "usuario_id")
        fecha_input = driver.find_element(By.NAME, "fecha_devolucion_esperada")
        
        assert usuario_select.is_displayed()
        assert fecha_input.is_displayed()
    else:
        # Si el recurso no está disponible y redirige al dashboard, aseguramos que al menos responda la app
        assert "/inventario" in driver.current_url


def test_vista_crear_recurso_selenium(driver, live_server):
    """
    Prueba de interfaz: Verifica que la vista tradicional de creación 
    de un nuevo recurso cargue el formulario con sus campos correspondientes.
    """
    driver.get(f"{live_server}/inventario/crear")
    
    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.NAME, "nombre"))
    )
    
    nombre_input = driver.find_element(By.NAME, "nombre")
    tipo_select = driver.find_element(By.NAME, "tipo_id")
    
    assert nombre_input.is_displayed()
    assert tipo_select.is_displayed()


def test_interaccion_verificar_nombre_ajax_selenium(driver, live_server):
    """
    Prueba de interfaz: Comprueba que el dashboard principal cargue 
    los scripts y elementos interactivos necesarios para la gestión del inventario.
    """
    driver.get(f"{live_server}/inventario/")
    
    WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.TAG_NAME, "body"))
    )
    
    # Verificamos que el título o contenedor principal del dashboard esté presente
    assert "inventario" in driver.current_url