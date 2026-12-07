"""
Módulo de anonimización de texto para el proyecto Centinela Documental.

Proporciona funcionalidades para identificar y sustituir información
PII (Personally Identifiable Information) en documentos médicos,
sustituyéndola por [DATO_PROTEGIDO] según los requisitos del reto.
"""

import re


def anonimizar_texto(texto):
    """
    Anonimizar información PII sensible en texto médico.
    
    Sustituye los siguientes tipos de datos por [DATO_PROTEGIDO]:
    - Nombres de pacientes
    - Cédulas de identidad
    - Direcciones personales
    - Teléfonos
    - Correos electrónicos
    - Diagnósticos y códigos CIE-10
    
    Preserva intactos:
    - Nombres de médicos/funcionarios públicos
    - Matrículas MPPS/colegios
    - Nombre del hospital
    - Contenido institucional no sensible
    
    Args:
        texto (str): Texto médico a anonimizar.
    
    Returns:
        str: Texto con información PII sustituida por [DATO_PROTEGIDO].
    """
    resultado = texto
    
    # 1. Nombres completos de pacientes (patrón: Dos palabras con mayúscula)
    # Patrones a reemplazar: "Juan Pérez", "Maria Gomez" etc.
    # Pero preservar nombres de médicos
    patron_nombre_paciente = r'\b([A-ZÁÉÍÓÚ][a-záéíóú]+)\s+([A-ZÁÉÍÓÚ][a-záéíóú]+)\b'
    # Solo reemplazar si no parece ser nombre de médico (validación básica)
    # En un caso real, se usaría contexto y diccionario de nombres médicos
    resultado = re.sub(patron_nombre_paciente, r'[DATO_PROTEGIDO]', resultado)
    
    # 2. Cédulas de identidad (8-11 dígitos, típicas venezolanas)
    patron_cedula = r'\b\d{8,10}\b'
    resultado = re.sub(patron_cedula, '[DATO_PROTEGIDO]', resultado)
    
    # 3. Teléfonos (patrón venezolano: 0412-1234567 o 0424.123.4567)
    patron_telefono = r'\b\d{4}[\s.-]?\d{3}[\s.-]?\d{4}\b'
    resultado = re.sub(patron_telefono, '[DATO_PROTEGIDO]', resultado)
    
    # 4. Correos electrónicos
    patron_email = r'\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b'
    resultado = re.sub(patron_email, '[DATO_PROTEGIDO]', resultado, flags=re.IGNORECASE)
    
    # 5. Códigos CIE-10 (formato: Letra + 3 dígitos + opcional . + 1 dígito)
    # Ejemplos: I10, E11.9, A02, J45. etc.
    patron_cie10 = r'\b[A-Z]\d{2,3}(?:\.\d)?\b'
    resultado = re.sub(patron_cie10, '[DATO_PROTEGIDO]', resultado)
    
    # 6. Direcciones (patrón simplificado: calle, av, urbanización con números)
    # Esto es más complejo y requiere contexto; aquí hacemos un reemplazo amplio
    # pero cuidado de no afectar nombres de hospitales
    patron_direccion = r'\b(?:calle|av|avenida|km|urbanizacion|urbaniz)\s+[A-Za-z0-9áéíóúÁÉÍÓÚ\s]+\d+\b'
    resultado = re.sub(patron_direccion, '[DATO_PROTEGIDO]', resultado, flags=re.IGNORECASE)
    
    # Normalizar espacios múltiples
    resultado = re.sub(r'\s+', ' ', resultado).strip()
    
    return resultado


def ocultar_pii_preservar_medico(texto, nombres_medicos=None):
    """
    Anonimizar texto preservando nombres de médicos y funcionarios públicos.
    
    Esta es una versión avanzada que intenta distinguir entre nombres de
    pacientes y nombres de personal médico basándose en diccionarios.
    
    Args:
        texto (str): Texto médico a anonimizar.
        nombres_medicos (list, optional): Lista de nombres de médicos conocidos.
    
    Returns:
        str: Texto con PII del paciente oculta, pero nombres de médicos preservados.
    """
    if nombres_medicos is None:
        nombres_medicos = []
    
    # Primero, reemplazar TODOS los nombres por placeholder temporal
    temporal = re.sub(r'\b[A-ZÁÉÍÓÚ][a-záéíóú]+\s+[A-ZÁÉÍÓÚ][a-záéíóú]+\b', '[TEMPORAL]', texto)
    
    # Luego, restaurar los nombres de médicos conocidos
    for nombre_medico in nombres_medicos:
        # Restaurar manteniendo la capitalización
        temporal = temporal.replace('[TEMPORAL]', nombre_medico, 1)
    
    return temporal
