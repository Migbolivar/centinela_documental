"""
Generador de salida JSON para el proyecto Centinela Documental.

Genera el archivo salida.json con el formato obligatorio especificado
en el enunciado del reto individual 2.
"""

import json
from datetime import datetime
from pathlib import Path


class SalidaJSONGenerator:
    """Generador del archivo de salida JSON estructurado."""
    
    def __init__(self, repositorio="hackathon-ia/participante-017", commit="a1b2c3d4e5f67890123456789abcdef012345678"):
        self.repositorio = repositorio
        self.commit = commit
        self.ruta_salida = Path("outputs/salida.json")
    
    def generar(self, procesados, casos, reto="centinela_documental"):
        """
        Generar el contenido del archivo salida.json.
        
        Args:
            procesados (list): Lista de diccionarios con archivos procesados y horas.
            casos (list): Lista de diccionarios con resultados por caso.
            reto (str): Nombre del reto (por defecto: "centinela_documental").
        
        Returns:
            dict: Diccionario con el contenido del JSON generado.
        """
        inicio = datetime.now().strftime("%Y-%m-%dT%H:%M:%S-04:00")
        fin = datetime.now().strftime("%Y-%m-%dT%H:%M:%S-04:00")
        
        salida = {
            "reto": reto,
            "repositorio": self.repositorio,
            "commit": self.commit,
            "inicio": inicio,
            "fin": fin,
            "procesados": procesados,
            "casos": casos
        }
        
        # Escribir archivo
        with open(self.ruta_salida, "w", encoding="utf-8") as f:
            json.dump(salida, f, indent=2, ensure_ascii=False)
        
        return salida
    
    def actualizar_fechas(self, inicio_str=None, fin_str=None):
        """
        Actualizar las fechas de inicio y fin del reporte.
        
        Args:
            inicio_str: Cadena de fecha inicio formateada.
            fin_str: Cadena de fecha fin formateada.
        """
        if inicio_str:
            self._datos["inicio"] = inicio_str
        if fin_str:
            self._datos["fin"] = fin_str
    
    def obtener_ruta(self):
        """Retornar la ruta del archivo de salida."""
        return self.ruta_salida
