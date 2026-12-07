"""
Netlify Function: scan-function
Recibe un archivo subido, valida tipo/tamaño, lo procesa con el pipeline
Centinela Documental y devuelve el resultado en JSON.

Seguridad (arreglo #1):
- Validación de extensión permitida (pdf, png, jpg, jpeg)
- Validación de magic bytes / firma real del archivo
- Límite de tamaño (10 MB)
- Nombre de archivo saneado
"""
import json
import os
import sys
import re
import base64
import uuid

MAX_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_EXT = {".pdf", ".png", ".jpg", ".jpeg"}
ALLOWED_MAGIC = {
    ".pdf": [b"%PDF"],
    ".png": [b"\x89PNG\r\n\x1a\n"],
    ".jpg": [b"\xff\xd8\xff"],
    ".jpeg": [b"\xff\xd8\xff"],
}

def sanitize_filename(name: str) -> str:
    name = os.path.basename(name or "upload.bin")
    name = re.sub(r"[^A-Za-z0-9._-]", "_", name)
    if not name or name.startswith("."):
        name = "upload_" + name.lstrip(".")
    return name[:120]

def get_extension(name: str) -> str:
    return os.path.splitext(name.lower())[1]

def validate_upload(filename: str, content: bytes) -> tuple[bool, str]:
    """Returns (ok, error_message)."""
    if not filename:
        return False, "Nombre de archivo faltante."
    ext = get_extension(filename)
    if ext not in ALLOWED_EXT:
        return False, f"Extensión no permitida: {ext}"
    if not content:
        return False, "Archivo vacío."
    if len(content) > MAX_BYTES:
        return False, f"Archivo demasiado grande (máx {MAX_BYTES // (1024*1024)} MB)."
    # Magic bytes check
    magics = ALLOWED_MAGIC.get(ext, [])
    if magics and not any(content.startswith(m) for m in magics):
        return False, "El contenido no coincide con el tipo de archivo declarado."
    # Extra guard: reject obvious script/executable signatures even if renamed
    dangerous = [b"MZ", b"\x7fELF", b"#!/", b"<?php", b"<script"]
    for sig in dangerous:
        if content.startswith(sig):
            return False, "Contenido de archivo no permitido."
    return True, ""

def _parse_multipart(body: bytes, content_type: str):
    """Return (filename, file_bytes) or (None, None)."""
    m = re.search(r'boundary=([^;]+)', content_type or "")
    if not m:
        return None, None
    boundary = m.group(1).strip().strip('"')
    # body may be str
    if isinstance(body, str):
        body = body.encode('latin-1', errors='ignore')
    delimiter = ("--" + boundary).encode()
    parts = body.split(delimiter)
    for part in parts:
        if b"filename=" not in part:
            continue
        # split headers/content
        if b"\r\n\r\n" in part:
            headers_raw, content = part.split(b"\r\n\r\n", 1)
        elif b"\n\n" in part:
            headers_raw, content = part.split(b"\n\n", 1)
        else:
            continue
        # trim trailing boundary markers
        content = content.rstrip(b"\r\n")
        if content.endswith(b"--"):
            content = content[:-2].rstrip(b"\r\n")
        # filename
        fn_match = re.search(rb'filename="([^"]*)"', headers_raw)
        if not fn_match:
            fn_match = re.search(rb"filename=([^;\r\n]+)", headers_raw)
        filename = fn_match.group(1).decode('utf-8', errors='ignore').strip() if fn_match else "upload.bin"
        return filename, content
    return None, None

def handler(event, context):
    try:
        headers = event.get("headers") or {}
        # normalize header keys
        headers_l = {str(k).lower(): v for k, v in headers.items()}
        content_type = headers_l.get("content-type", "")
        body = event.get("body") or ""
        if event.get("isBase64Encoded"):
            body_bytes = base64.b64decode(body)
        else:
            body_bytes = body.encode("latin-1", errors="ignore") if isinstance(body, str) else body

        filename, content = _parse_multipart(body_bytes, content_type)
        if not filename or content is None:
            return {"statusCode": 400, "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
                    "body": json.dumps({"error": "No se encontró archivo en la petición."})}

        filename = sanitize_filename(filename)
        ok, err = validate_upload(filename, content)
        if not ok:
            return {"statusCode": 400, "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
                    "body": json.dumps({"error": err})}

        # Save to temp with safe name
        safe_name = f"{uuid.uuid4().hex}_{filename}"
        temp_path = os.path.join("/tmp", safe_name)
        with open(temp_path, "wb") as f:
            f.write(content)

        # Minimal safe response (full pipeline runs locally via python src/main.py)
        # We avoid executing untrusted content beyond basic metadata extraction here.
        ext = get_extension(filename)
        result = {
            "ok": True,
            "archivo": filename,
            "tamano_bytes": len(content),
            "tipo_detectado": ext.lstrip('.'),
            "mensaje": "Archivo recibido y validado correctamente. Para análisis completo con OCR/reglas, ejecuta el pipeline local (python3 src/main.py).",
        }

        try:
            os.remove(temp_path)
        except Exception:
            pass

        return {"statusCode": 200, "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
                "body": json.dumps(result, ensure_ascii=False)}
    except Exception as e:
        return {"statusCode": 500, "headers": {"Content-Type": "application/json", "Access-Control-Allow-Origin": "*"},
                "body": json.dumps({"error": "Error interno."})}
