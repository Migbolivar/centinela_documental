"""
Módulo de detección de anomalías para el proyecto Centinela Documental.

Implementa la detección de anomalías médicas basándose en la taxonomía
oficial proporcionada en taxonomia_anomalias.json.
"""

import json
from pathlib import Path


def cargar_taxonomia(ruta=None):
    """
    Cargar la taxonomía oficial de anomalías desde el archivo JSON.
    
    Args:
        ruta: Ruta opcional al archivo taxonomia_anomalias.json.
                Si no se proporciona, usa la ruta por defecto.
    
    Returns:
        dict: Diccionario con códigos de anomalía y definiciones.
    """
    if ruta is None:
        ruta = Path(__file__).parent.parent.parent / "data" / "taxonomia_anomalias.json"
    
    with open(ruta, "r", encoding="utf-8") as f:
        return json.load(f)


def detectar_anomalias(texto, taxonomy=None):
    """
    Detectar anomalías en un texto dado usando la taxonomía.
    
    Args:
        texto (str): Texto donde buscar anomalías.
        taxonomy (dict, optional): Taxonomía de anomalías. Si no se proporciona,
                                  se carga la por defecto.
    
    Returns:
        list: Lista de códigos de anomalía detectados (ordenados).
    """
    if taxonomy is None:
        taxonomy = cargar_taxonomia()
    
    anomalias_encontradas = []
    
    for codigo, definicion in taxonomy.items():
        # Cada definición es un diccionario con "codigo" y "definicion"
        if isinstance(definicion, dict):
            definicion_texto = definicion.get("definicion", "")
            if definicion_texto and definicion_texto.lower() in texto.lower():
                if codigo not in anomalias_encontradas:
                    anomalias_encontradas.append(codigo)
        elif isinstance(definicion, str):
            if definicion.lower() in texto.lower():
                if codigo not in anomalias_encontradas:
                    anomalias_encontradas.append(codigo)
    
    return sorted(anomalias_encontradas)


def obtener_codigo_anomalia(codigo):
    """
    Obtener la definición de una anomalía por su código.
    
    Args:
        codigo (str): Código de la anomalía (ej. "incoherencia_temporal").
    
    Returns:
        dict: Información de la anomalía o None si no existe.
    """
    taxonomy = cargar_taxonomia()
    return taxonomy.get(codigo)


def validar_against_taxonomy(texto, codes=None):
    """
    Validar texto contra códigos específicos de la taxonomía.
    
    Args:
        texto (str): Texto a validar.
        codes (list, optional): Lista de códigos a buscar. Si None, busca todos.
    
    Returns:
        dict: Mapeo de código a bool indicando si fue encontrado.
    """
    if codes is None:
        codes = []
    
    taxonomy = cargar_taxonomia()
    resultados = {}
    
    for codigo in codes:
        if codigo in taxonomy:
            definicion = taxonomy[codigo].get("definicion", "").lower()
            resultados[codigo] = definicion.lower() in texto.lower()
    
    return resultados
