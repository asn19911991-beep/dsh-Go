# Android ARMv7 local runtime port

## Current status

The `armv7` Android flavor is intentionally remote-only. It builds an
`armeabi-v7a` APK, but it does not bundle a Linux rootfs or native runtime.
Do not enable local-runtime startup for this flavor until every item below
has been implemented and verified.

## Required port work

1. **Ubuntu root filesystem**
   - Add a verified Ubuntu Base armhf (32-bit ARM hard-float) input.
   - Resolve and pin the complete package closure for Ubuntu `armhf`.
   - Verify the extracted userspace ELF files are ARM EABI5, hard-float.
2. **Node.js and Python**
   - Select a supported Node.js `linux-armv7l` distribution (or build and
     reproducibly package one); do not reuse the arm64 binary.
   - Select a compatible CPython armhf build if Python is part of the runtime.
   - Record upstream provenance and SHA-256 pins.
3. **Termux native libraries**
   - Add armhf Termux package resolution for `proot`, `libtalloc`, and
     `libandroid-shmem`, including exact package versions and hashes.
   - Build or obtain matching `armeabi-v7a` JNI libraries and audit their
     Android API-level requirements.
4. **DSH dependency tree**
   - Verify every npm dependency and optional native module for 32-bit ARM.
   - Build with npm's `arm` CPU target and reject incompatible prebuilt
     binaries rather than silently packaging them.
5. **App and plugin compatibility**
   - Audit all Flutter plugins that contain Android native code, especially
     ONNX Runtime / sherpa-onnx and WebRTC, for `armeabi-v7a` artifacts.
   - Confirm the final APK contains no arm64-only shared libraries.
6. **Runtime integration**
   - Add the armv7 asset/JNI source sets only after a complete runtime build
     exists.
   - Enable the local-runtime UI only when the packaged manifest reports a
     validated armv7 runtime.
7. **Validation**
   - Run ELF architecture and dependency audits on every packaged executable
     and shared library.
   - Install and launch on a physical Android 9 ARMv7 device; test startup,
     storage, process signals, networking, terminal, and clean shutdown.
   - Publish a release APK only after physical-device validation.

## Current source-code blockers

`runtime/build-runtime.sh` currently maps only `arm64-v8a` and `x86_64`.
Its pinned inputs include Ubuntu arm64/amd64, Node arm64/x64, and Termux
aarch64/x86_64 packages. Its manifest index also enumerates only those two
ABIs. These are deliberate blockers, not just missing flavor declarations.

The Android `armv7` flavor currently filters to `armeabi-v7a` and has no
runtime asset or JNI source set. The debug APK is therefore a remote-only
compatibility build, not a local Linux runtime build.

## Acceptance criteria

The port is complete only when the runtime builder produces
`runtime/out/armeabi-v7a` with a manifest, rootfs archive, and matching JNI
libraries; the manifest and ELF audit pass; the Android APK includes those
assets; and a physical Android 9 ARMv7 device successfully starts the local
runtime. Until then, keep ARMv7 release builds blocked.

## Dependency audit notes (2026-12-19)

The current Flutter lockfile resolves `sherpa_onnx` 1.13.4,
`sherpa_onnx_android_arm64` 1.13.4,
`sherpa_onnx_android_armeabi` 1.13.4,
`sherpa_onnx_android_x86` 1.13.4,
`sherpa_onnx_android_x86_64` 1.13.4, and `flutter_webrtc` 1.6.3.
The Android Gradle file also directly includes ONNX Runtime Android 1.27.0,
Conscrypt Android 2.8.0, and libadb-android 3.1.1.

This confirms that a package named `sherpa_onnx_android_armeabi` is present
in the dependency graph; it does **not** by itself prove that all transitive
native libraries are packaged as `armeabi-v7a`, nor that their minimum API
and linker dependencies match Android 9. The ARMv7 build must inspect the
actual AAR/JAR contents and final APK, then run `readelf -h` and
`readelf -d` against every ELF object. In particular, validate
`libonnxruntime.so`, Sherpa ONNX libraries, WebRTC libraries, Conscrypt,
and libadb native libraries. Do not infer ABI compatibility from a package
name or from a successful Gradle build.

The current app's runtime source sets intentionally attach bundled Linux
assets/JNI only to `arm64` and `x64`; there is no ARMv7 runtime source set.
Keep it that way until the complete armhf runtime and the dependency audit
both pass. A remote-only APK can still be useful without these local assets.
