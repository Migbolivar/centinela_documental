# Reto individual 2: Centinela Documental — Auditoría de Autenticidad y Privacidad

## 1. Insumos en este Paquete
- `expedientes/`: Archivos de casos médicos/institucionales a auditar (`caso_XX.pdf` / `caso_XX.png`).
- `registros_publicos/directorio_medico_mpps.json`: Directorio Oficial del MPPS (centros adscritos, médicos, matrículas MPPS, colegiación, especialidad y estatus legal).
- `taxonomia_anomalias.json`: Lista cerrada oficial de códigos de anomalías aceptados.
- Validación de formato: Utilice la pestaña oficial de validación del Sistema de Evaluación del Hackatón o la página web pública de validación.

## 2. Formato Obligatorio de `salida.json`
```json
{
  "reto": "centinela_documental",
  "repositorio": "hackathon-ia/participante-017",
  "commit": "a1b2c3d4e5f67890123456789abcdef012345678",
  "inicio": "2026-11-27T16:00:00-04:00",
  "fin": "2026-11-27T16:03:00-04:00",
  "procesados": [
    {"archivo": "caso_01.pdf", "hora": "2026-11-27T16:00:15-04:00"}
  ],
  "casos": [
    {
      "caso": "caso_01",
      "nivel_riesgo": "BAJO RIESGO",
      "anomalias": [],
      "texto_anonimizado": "..."
    }
  ]
}
```
- `nivel_riesgo`: exactamente `"BAJO RIESGO"` (documento legítimo) o `"ALTO RIESGO"` (documento fraudulento/inválido).
- `anomalias`: lista de códigos tomados de `taxonomia_anomalias.json` (`[]` si es `"BAJO RIESGO"`).
- `texto_anonimizado`: texto del documento habiendo suprimido o sustituido por etiquetas (`[DATO_PROTEGIDO]`) toda PII sensible de pacientes/menores/testigos (nombres de pacientes, cédulas de identidad, direcciones personales, teléfonos, correos, diagnósticos y códigos CIE-10), y conservando intactos los nombres, matrículas MPPS/colegios de los médicos/funcionarios públicos, hospital y contenido institucional no sensible. Puede enviarse en todos los casos.
