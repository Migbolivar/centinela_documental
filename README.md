# Reto Individual 2 — Centinela Documental

**Auditoría de autenticidad y privacidad de documentos médicos**  
Hackatón 2026 — Desafíos Individuales (IA)

## Demo en vivo
- **Netlify:** https://centinela-documental-migbolivar.netlify.app
- **Repositorio:** https://github.com/Migbolivar/centinela_documental

## Objetivo
Construir un pipeline que audita expedientes médicos (PDF/imagen) para:
- detectar anomalías documentales y clínicas según una **taxonomía oficial**,
- clasificar el **nivel de riesgo** (`BAJO RIESGO` / `ALTO RIESGO`),
- **anonimizar PII** sensible del paciente/menor/testigo en el texto extraído,
- emitir un reporte estructurado `salida.json` con el formato obligatorio.

## Metodología (SDD) y framework
- **Metodología:** SDD (Software Development Discipline) en fases:
  1. Análisis de insumos (enunciado, taxonomía, directorio MPPS, expedientes)
  2. Diseño (extracción + reglas de anomalía + anonimización + schema de salida)
  3. Implementación (módulos Python reproducibles)
  4. Validación (ejecución end-to-end y generación de `salida.json`)
- **Framework de trabajo:** [awslabs/aidlc-workflows](https://github.com/awslabs/aidlc-workflows) como referencia de flujos de trabajo estructurados (plan → implementación → validación → entrega).

## Estructura del proyecto
```text
.
├── README.md
├── IA_RETO_INDIVIDUAL_2_CENTINELA_DOCUMENTAL_enunciado.pdf
├── taxonomia_anomalias.json
├── registros_publicos/
│   └── directorio_medico_mpps.json
├── expedientes/
│   ├── caso_01.pdf / .png
│   ├── ...
│   └── caso_08.pdf / .png
├── outputs/
│   └── salida.json                  # entregable generado
└── src/
    ├── main.py                      # orquestador del pipeline
    ├── auditor/
    │   ├── anomaly_detector.py      # utilidades de detección (base)
    │   └── text_anonymizer.py       # utilidades de anonimización (base)
    ├── processors/
    │   └── pdf_processor.py         # utilidades de extracción PDF (base)
    └── output/
        └── generator.py             # utilidades de salida (base)
```

## Insumos
- `expedientes/`: 8 casos (`caso_01`–`caso_08`) en PDF y PNG.
- `registros_publicos/directorio_medico_mpps.json`: directorio oficial MPPS (centros y médicos).
- `taxonomia_anomalias.json`: 15 códigos oficiales de anomalía.

## Cómo ejecutar
Requisitos: Python 3.10+.

Instalar dependencias (mínimas):
```bash
pip install PyPDF2 pdfplumber pymupdf rapidocr-onnxruntime --break-system-packages
```

Ejecutar auditoría:
```bash
python3 src/main.py
```

Salida generada:
- `outputs/salida.json`

## Qué hace el pipeline
1. **Extracción de texto**: intenta texto nativo del PDF (pdfplumber/PyMuPDF) y, si el PDF es escaneado, rasteriza páginas y aplica OCR (RapidOCR) sobre la imagen.
2. **Detección de anomalías**: reglas sobre el texto extraído cruzadas con la taxonomía y el directorio MPPS (fechas/días de reposo, CIE-10 vs diagnóstico, identidad, credencial/matrícula/especialidad, centro registrado, sellos/firma).
3. **Anonimización**: enmascara PII sensible (nombres de pacientes/menores/testigos, cédulas, direcciones, teléfonos, correos, diagnósticos/CIE-10) como `[DATO_PROTEGIDO]`, conservando nombres/matrículas de médicos y funcionarios públicos y datos institucionales.
4. **Reporte**: genera `salida.json` con el esquema obligatorio.

## Formato de salida (obligatorio)
```json
{
  "reto": "centinela_documental",
  "repositorio": "Migbolivar/centinela_documental",
  "commit": "<sha>",
  "inicio": "2026-..-..T..:..:..-04:00",
  "fin": "2026-..-..T..:..:..-04:00",
  "procesados": [{"archivo": "caso_01.pdf", "hora": "..."}],
  "casos": [{
    "caso": "caso_01",
    "nivel_riesgo": "BAJO RIESGO|ALTO RIESGO",
    "anomalias": [],
    "texto_anonimizado": "..."
  }]
}
```

## Resultado de la última ejecución
- Casos procesados: **8/8**
- BAJO RIESGO: **2** (caso_01, caso_02)
- ALTO RIESGO: **6** (caso_03, caso_04, caso_05, caso_06, caso_07, caso_08)

> Las anomalías detectadas por caso se encuentran en `outputs/salida.json`.

## Seguridad (revisión aplicada)
- No se detectaron claves/secretos en el código ni en el historial del repo.
- Se añadió validación server-side de subida de archivos (`netlify/functions/scan-function.py`): allowlist de extensiones (PDF/PNG/JPG), verificación de magic bytes, límite 10 MB, nombre saneado y rechazo de firmas ejecutables/script.
- Prueba de regresión: `python3 tests/test_upload_validation.py` (debe pasar 11/11).
- El frontend escapa contenido (`escapeHtml` / `textContent`) para evitar inyección de HTML.

## Notas
- Los PDFs escaneados se procesan por OCR (PNG/PDF rasterizado); la calidad del OCR puede variar, por lo que las reglas se diseñaron para ser tolerantes a ruido de espaciado.
- El directorio MPPS incluido en el reto se usa como fuente de verdad para validar médico/centro.

## Front End (Opción A) + Deploy en Netlify
Se incluye un dashboard web estático para visualizar los resultados de la auditoría.

### Archivos
- `index.html` — interfaz del dashboard + sección de escaneo/subida de documentos
- `styles.css` — estilos
- `app.js` — carga `outputs/salida.json`, renderiza resultados y ejecuta el flujo de escaneo IA (animación por etapas + detección de anomalías)
- `netlify.toml` — configuración de publicación en Netlify

### Funcionalidad de escaneo
- Carga de documentos por **arrastrar y soltar** o selección manual (PDF/PNG/JPG).
- Botones de prueba rápida para `caso_01`–`caso_08`.
- Consola visual de escaneo con etapas: carga → extracción OCR/PDF → cruce MPPS → detección por taxonomía → anonimización PII.
- Resultado inmediato: nivel de riesgo, anomalías detectadas y texto anonimizado en el panel de detalle.

### Ejecutar localmente
```bash
python3 -m http.server 8080
# abrir http://localhost:8080
```

### Deploy en Netlify
1. Conectar el repositorio GitHub en Netlify (New site from Git).
2. Configuración de build:
   - **Build command:** `echo 'Static site - no build step'`
   - **Publish directory:** `.`
3. Deploy. El sitio publicará el dashboard y leerá `outputs/salida.json`.

> Nota: el pipeline Python (OCR + reglas) se ejecuta localmente/CI para generar `salida.json`. El front end en Netlify consume el JSON generado (enfoque estático, rápido y compatible con free tier).

## Autor
- Miguel Bolívar — [@Migbolivar](https://github.com/Migbolivar)
