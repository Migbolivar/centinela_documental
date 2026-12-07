import os, sys
# Allow running from repo root
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'netlify', 'functions'))

# Import the module by path name with hyphen workaround
import importlib.util, pathlib
mod_path = pathlib.Path(__file__).resolve().parents[1] / 'netlify' / 'functions' / 'scan-function.py'
spec = importlib.util.spec_from_file_location('scan_function', mod_path)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

validate_upload = mod.validate_upload
sanitize_filename = mod.sanitize_filename


def test_accepts_valid_pdf():
    ok, err = validate_upload("caso_01.pdf", b"%PDF-1.4 fake pdf content")
    assert ok, err

def test_accepts_valid_png():
    ok, err = validate_upload("img.png", b"\x89PNG\r\n\x1a\n....")
    assert ok, err

def test_accepts_valid_jpg():
    ok, err = validate_upload("img.jpg", b"\xff\xd8\xff\xe0....")
    assert ok, err

def test_rejects_exe_extension():
    ok, err = validate_upload("malware.exe", b"MZ....")
    assert not ok

def test_rejects_pdf_extension_but_exe_content():
    ok, err = validate_upload("fake.pdf", b"MZ....")
    assert not ok

def test_rejects_script_content():
    ok, err = validate_upload("x.pdf", b"#!/bin/bash\necho pwned")
    assert not ok

def test_rejects_php_content():
    ok, err = validate_upload("x.pdf", b"<?php system('id');")
    assert not ok

def test_rejects_oversized():
    ok, err = validate_upload("big.pdf", b"%PDF-" + b"a" * (11 * 1024 * 1024))
    assert not ok

def test_rejects_empty():
    ok, err = validate_upload("empty.pdf", b"")
    assert not ok

def test_rejects_bad_extension():
    ok, err = validate_upload("notes.txt", b"hello")
    assert not ok

def test_sanitize_filename():
    assert ".." not in sanitize_filename("../../etc/passwd")
    assert "/" not in sanitize_filename("a/b/c.pdf")
    assert sanitize_filename("") in ("upload.bin", "upload_") or sanitize_filename("").startswith("upload")

if __name__ == "__main__":
    tests = [
        test_accepts_valid_pdf,
        test_accepts_valid_png,
        test_accepts_valid_jpg,
        test_rejects_exe_extension,
        test_rejects_pdf_extension_but_exe_content,
        test_rejects_script_content,
        test_rejects_php_content,
        test_rejects_oversized,
        test_rejects_empty,
        test_rejects_bad_extension,
        test_sanitize_filename,
    ]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"OK  {t.__name__}")
        except Exception as e:
            print(f"FAIL {t.__name__}: {e}")
            failed += 1
    print(f"\n{len(tests)-failed}/{len(tests)} passed")
    sys.exit(1 if failed else 0)
