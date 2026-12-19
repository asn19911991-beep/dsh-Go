#!/usr/bin/env python3
"""Validate that every native library in an APK is a 32-bit ARM ELF."""
import struct
import sys
import zipfile
from pathlib import Path

apk = Path(sys.argv[1] if len(sys.argv) > 1 else
           "app/build/app/outputs/flutter-apk/app-armv7-debug.apk")
if not apk.is_file() or apk.stat().st_size == 0:
    raise SystemExit(f"APK is missing or empty: {apk}")

with zipfile.ZipFile(apk) as archive:
    entries = archive.infolist()
    native = [item for item in entries
              if item.filename.startswith("lib/") and item.filename.endswith(".so")]
    if not native:
        raise SystemExit("APK contains no native .so libraries")

    errors = []
    for item in native:
        parts = item.filename.split("/")
        if len(parts) != 3 or parts[1] != "armeabi-v7a":
            errors.append(f"unexpected ABI path: {item.filename}")
            continue
        data = archive.read(item)
        if len(data) < 20 or data[:4] != b"\\x7fELF":
            errors.append(f"not a valid ELF file: {item.filename}")
            continue
        elf_class, elf_data = data[4], data[5]
        if elf_class != 1:
            errors.append(f"not ELF32 (class={elf_class}): {item.filename}")
            continue
        if elf_data != 1:
            errors.append(f"not little-endian ELF (data={elf_data}): {item.filename}")
            continue
        machine = struct.unpack_from("<H", data, 18)[0]
        if machine != 40:
            errors.append(f"not ARM (e_machine={machine}): {item.filename}")

    if errors:
        raise SystemExit("ARMv7 ELF verification failed:\n- " + "\n- ".join(errors))

print(f"Verified {len(native)} native libraries: all are 32-bit little-endian ARM ELF.")
