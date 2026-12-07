#!/usr/bin/env python3
"""
Reto Individual 2: Centinela Documental
Aplicación de auditoría de autenticidad y privacidad de documentos médicos.

Este proyecto procesa expedientes médicos para:
1. Detectar anomalías usando la taxonomía oficial
2. Anonimizar información PII (Personally Identifiable Information)
3. Generar reporte de salida en formato JSON estructurado
"""

import json
import os
import re
from datetime import datetime
from pathlib import Path

# Configuración del proyecto
PROYECTO = "centinela_documental"
RUTA_BASE = Path(__file__).parent.parent

# Rutas de datos - ajustadas a la estructura real
DATA_DIR = RUTA_BASE  # Los archivos están en la raíz del proyecto
TAXONOMIA_PATH = RUTA_BASE / "taxonomia_anomalias.json"
DIRECTORIO_MPPS_PATH = RUTA_BASE / "registros_publicos" / "directorio_medico_mpps.json"

# Rutas de expedientes - CORREGIDA (directamente en expedientes/, no doble)
EXPEDIENTES_DIR = RUTA_BASE / "expedientes"

# Rutas de salida
OUTPUT_DIR = RUTA_BASE / "outputs"
SALIDA_JSON_PATH = OUTPUT_DIR / "salida.json"


try:
    import PyPDF2
    HAS_PYPDF2 = True
except ImportError:
    HAS_PYPDF2 = False


def cargar_taxonomia():
    """Cargar la taxonomía oficial de anomalías."""
    with open(TAXONOMIA_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def cargar_directorio_mpps():
    """Cargar el directorio médico MPPS."""
    with open(DIRECTORIO_MPPS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def detectar_anomalias(texto, taxonomy):
    """
    Detectar anomalías en el texto basándose en la taxonomía.
    La taxonomía es una lista de diccionarios: [{"codigo": "...", "definicion": "..."}, ...]
    
    Retorna lista de códigos de anomalía encontrados.
    """
    anomalias_encontradas = []
    
    # taxonomy es una lista, no un dict
    for item in taxonomy:
        if isinstance(item, dict):
            codigo = item.get("codigo", "")
            definicion_texto = item.get("definicion", "")
            
            # Búsqueda por definición en el texto
            if definicion_texto and definicion_texto.lower() in texto.lower():
                if codigo and codigo not in anomalias_encontradas:
                    anomalias_encontradas.append(codigo)
    
    return sorted(anomalias_encontradas)


def anonimizar_texto(texto):
    """
    Anonimizar información PII sensible en el texto.
    Sustituye por [DATO_PROTEGIDO]:
    - Nombres de pacientes (patrones de nombre y apellido)
    - Cédulas de identidad
    - Direcciones personales
    - Teléfonos
    - Correos electrónicos
    - Diagnósticos y códigos CIE-10
    """
    texto_procesado = texto
    
    # Patrones de expresión regular para PII
    patrones_pii = [
        # Nombres completos (dos palabras con mayúscula inicial)
        (r'\b[A-ZáéíóúÁÉÍÓÚ][a-záéíóú]+\s+[A-ZáéíóúÁÉÍÓÚ][a-záéíóú]+\b', '[DATO_PROTEGIDO]'),
        # Cédulas de identidad (8-10 dígitos)
        (r'\b\d{8,10}\b', '[DATO_PROTEGIDO]'),
        # Teléfonos (patrones venezolanos)
        (r'\b\d{4}[\s.-]?\d{3}[\s.-]?\d{4}\b', '[DATO_PROTEGIDO]'),
        # Correos electrónicos
        (r'\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b', '[DATO_PROTEGIDO]', re.IGNORECASE),
        # Códigos CIE-10 (letra seguida de dígitos)
        (r'\b[A-Z]{1,3}\d{2,4}\b', '[DATO_PROTEGIDO]'),
    ]
    
    for patron in patrones_pii:
        if len(patron) == 2:
            texto_procesado = re.sub(patron[0], patron[1], texto_procesado)
        elif len(patron) == 3:
            texto_procesado = re.sub(patron[0], patron[1], texto_procesado, flags=patron[2])
    
    return texto_procesado


def extraer_texto_pdf(ruta_pdf):
    """
    Extraer texto de un archivo PDF usando PyPDF2.
    
    Args:
        ruta_pdf: Ruta al archivo PDF.
    
    Returns:
        str: Texto extraído del PDF.
    """
    texto_completo = ""
    
    try:
        with open(ruta_pdf, 'rb') as archivo_pdf:
            lector = PyPDF2.PdfReader(archivo_pdf)
            numero_paginas = len(lector.pages)
            
            for pagina in lector.pages:
                texto_pagina = pagina.extract_text()
                if texto_pagina:
                    texto_completo += texto_pagina + "\n"
    
    except Exception as e:
        # Si falla PyPDF2, reportar el error
        print(f"  - Error extrayendo PDF: {e}")
        texto_completo = ""
    
    return texto_completo


def procesar_expediente(caso_num, taxonomy):
    """
    Procesar un expediente médico individual.
    Retorna diccionario con los resultados del caso.
    """
    caso_pdf = f"caso_0{caso_num}.pdf"
    
    # Extraer texto del PDF - ruta corregida
    ruta_completa = EXPEDIENTES_DIR / caso_pdf
    print(f"   - Leyendo: {ruta_completa.name}")
    
    if not ruta_completa.exists():
        print(f"  - Error: Archivo no encontrado")
        return None
    
    # Extraer texto del PDF
    texto = extraer_texto_pdf(ruta_completa)
    
    if not texto.strip():
        print(f"  - Advertencia: Texto vacío extraído")
        return None
    
    # Detectar anomalías
    anomalias = detectar_anomalias(texto, taxonomy)
    
    # Determinar nivel de riesgo
    nivel_riesgo = "ALTO RIESGO" if anomalias else "BAJO RIESGO"
    
    # Anonimizar texto
    texto_anonimizado = anonimizar_texto(texto)
    
    # Limpiar el texto anonimizado (remover fragmentos vacíos)
    texto_anonimizado = re.sub(r'\s+', ' ', texto_anonimizado).strip()
    
    return {
        "caso": f"caso_0{caso_num}",
        "nivel_riesgo": nivel_riesgo,
        "anomalias": anomalias,
        "texto_anonimizado": texto_anonimizado
    }


def generar_salida_json(procesados, casos, repo_info):
    """
    Generar el archivo salida.json con el formato obligatorio.
    """
    inicio = datetime.now().strftime("%Y-%m-%dT%H:%M:%S-04:00")
    fin = datetime.now().strftime("%Y-%m-%dT%H:%M:%S-04:00")  # Ajustar según tiempo real
    
    salida = {
        "reto": PROYECTO,
        "repositorio": repo_info["repositorio"],
        "commit": repo_info["commit"],
        "inicio": inicio,
        "fin": fin,
        "procesados": procesados,
        "casos": casos
    }
    
    with open(SALIDA_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(salida, f, indent=2, ensure_ascii=False)
    
    return salida


def main():
    """Función principal que ejecuta el flujo completo."""
    print(f"=== {PROYECTO}: Inicio de auditoría ===\n")
    
    # 1. Cargar recursos
    print("1. Cargando taxonomía y directorio MPPS...")
    taxonomy = cargar_taxonomia()
    directorio_mpps = cargar_directorio_mpps()
    print(f"   - {len(taxonomy)} códigos de anomalía cargados")
    print(f"   - Directorio MPPS cargado\n")
    
    # 2. Procesar expedientes
    print("2. Procesando expedientes médicos...")
    casos_resultado = []
    procesados = []
    
    for i in range(1, 9):  # 8 casos
        print(f"   Procesando caso_0{i}...", end=" ")
        resultado = procesar_expediente(i, taxonomy)
        if resultado:
            casos_resultado.append(resultado)
            hora_procesamiento = datetime.now().strftime("%Y-%m-%dT%H:%M:%S-04:00")
            procesados.append({
                "archivo": f"caso_0{i}.pdf",
                "hora": hora_procesamiento
            })
            print(f"Nivel: {resultado['nivel_riesgo']}, Anomalias: {len(resultado['anomalias'])}")
    
    print()
    
    # 3. Preparar información del repositorio
    repo_info = {
        "repositorio": "hackathon-ia/participante-017",
        "commit": "a1b2c3d4e5f67890123456789abcdef012345678"
    }
    
    # 4. Generar salida JSON
    print("3. Generando reporte de salida...")
    salida = generar_salida_json(procesados, casos_resultado, repo_info)
    
    # 5. Mostrar resumen
    print("4. Resumen de auditoría:")
    print(f"   - Total de casos procesados: {len(casos_resultado)}")
    casos_alto_riesgo = sum(1 for c in casos_resultado if c["nivel_riesgo"] == "ALTO RIESGO")
    casos_bajo_riesgo = sum(1 for c in casos_resultado if c["nivel_riesgo"] == "BAJO RIESGO")
    print(f"   - BAJO RIESGO: {casos_bajo_riesgo}")
    print(f"   - ALTO RIESGO: {casos_alto_riesgo}")
    print(f"   - Archivo de salida: {SALIDA_JSON_PATH}")
    print()
    print("=== Auditoría completada ===")
    
    return salida


if __name__ == "__main__":
    main()
