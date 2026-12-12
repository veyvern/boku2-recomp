# Windows synthetic GS framebuffer smoke test

**Observed result** — the x64 Release build passed CTest 1/1 with MSVC 19.51.36246.0. The pinned PS2Recomp CPU backend processed a packed GIF packet containing two original rectangles. With one synchronous CPU raster thread, all 2,048 pixels in the 64×32 CT32 framebuffer matched. The optional PPM was independently checked byte for byte. SHA-256 `a834476d7f683845c63090052c2d48f11219e3638d8a4c5c62b6bba23ca1cbef`.

The executable links the unchanged GS frontend, CPU backend, and GS memory source files from the [pinned PS2Recomp revision](https://github.com/ran-j/PS2Recomp/tree/a25c97a4284aab547cbf6f50758238c8cf4ac827). It checks GIF decode, rasterization, and framebuffer readback. The capture uses generated geometry, and its dimensions keep the check focused. Title boot and integrated-GPU frame pacing and memory use remain unmeasured. No title startup blocker was observed because this test covers only the synthetic graphics path.

## Windows window presentation

**Observed result** — the x64 Release build opened a visible Win32 window. The `--window-smoke` mode read five pixels from the painted client area and matched both fixture colors. The headless CTest still passed, and the optional PPM retained its original hash.

The viewer converts the completed frame once to a top-down 32-bit DIB. GDI scales it to the client area during `WM_PAINT`. A blocking message loop keeps the window idle between paints. This fixture uses one CPU raster thread and has no GPU feature requirement. It exercises client painting and readback at small scale. Low-end performance for continuous rendering remains unmeasured.

## Reproduce

From the repository root, use an unmodified checkout of the pin and the Visual Studio C++ toolchain.

```powershell
$upstream = 'C:/path/to/PS2Recomp-at-a25c97a'
$build = Join-Path $env:TEMP ('gs-frame-smoke-' + [guid]::NewGuid())
cmake -S tests/gs-frame-smoke -B $build -G 'Visual Studio 18 2026' -A x64 "-DPS2RECOMP_SOURCE=$upstream"
cmake --build $build --config Release --parallel 2
ctest --test-dir $build -C Release --output-on-failure
& "$build/Release/gs_frame_smoke.exe" "$build/frame.ppm"
& "$build/Release/gs_frame_smoke.exe" --window-smoke
& "$build/Release/gs_frame_smoke.exe" --window
```

The executable reports the first mismatching pixel and returns a failing exit code if rendering diverges. Keep generated captures and build output outside the repo.

The desktop is required for the two window modes. `--window-smoke` checks the first paint and closes. `--window` stays open until closed.
