import pytest
import time

def test_api_consultar_tipos(client):
    """
    Prueba de Backend/API: Verifica que el endpoint devuelva la lista de tipos de recurso correctamente
    simulando la petición POST que hace el frontend (AJAX con 'consultar_tipos').
    """
    response = client.post('/inventario/', data={'consultar_tipos': '1'})
    
    assert response.status_code == 200
    # Verificamos que devuelva una estructura JSON válida (lista)
    data = response.get_json()
    assert isinstance(data, list), "La respuesta de tipos de recurso debe ser una lista JSON."


def test_api_agregar_y_buscar_tipo_recurso(client):
    """
    Prueba de Backend/API: Valida el registro exitoso de un nuevo tipo de recurso 
    usando un identificador de timestamp único, y luego comprueba que se pueda buscar.
    """
    timestamp = int(time.time())
    nombre_tipo = f"API Tipo Test {timestamp}"
    descripcion = "Creado mediante prueba automatizada de API Backend"

    # 1. Enviar la petición POST para registrar el nuevo tipo de recurso
    response_registro = client.post('/inventario/', data={
        'agregar_tipo_activo': '1',
        'nombre_tipo_activo': nombre_tipo,
        'descripcion_tipo_activo': descripcion
    })
    
    assert response_registro.status_code == 200
    json_registro = response_registro.get_json()
    assert json_registro is not None, "El servidor no devolvió una respuesta JSON."
    assert "registrado correctamente" in json_registro.get('mensaje', '').lower()

    # 2. Consultar la lista completa para extraer el ID generado del nuevo tipo
    response_lista = client.post('/inventario/', data={'consultar_tipos': '1'})
    tipos = response_lista.get_json()
    
    tipo_creado = next((t for t in tipos if t['Nombre'] == nombre_tipo), None)
    assert tipo_creado is not None, "El tipo de recurso recién creado no se encontró en el listado general."
    
    id_creado = tipo_creado['id_tipo_activo']

    # 3. Probar la búsqueda individual del tipo por su ID ('buscar_tipos')
    response_buscar = client.post('/inventario/', data={
        'buscar_tipos': '1',
        'idTipo': id_creado
    })
    
    assert response_buscar.status_code == 200
    json_buscar = response_buscar.get_json()
    assert json_buscar.get('status') is True
    assert json_buscar['datos']['Nombre'] == nombre_tipo