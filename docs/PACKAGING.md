# Native portable builds (v0.2.3)

Build from the DK repository on the intended host OS with Rust 1.99+ and Python supported by PyInstaller (with Tk). Linux build prerequisites include C compiler, pkg-config and libudev development headers. Windows needs the MSVC Rust toolchain and its C/C++ build prerequisites. The builder does not install these itself.

Create a build-only Python virtual environment, install packaging/requirements-build.txt, then run python packaging/build_portable.py using that environment. No GitHub Actions are required. It compiles the engine, runs core tests and presentation tests, freezes the classic GUI, copies the native engine alongside it, includes upstream notices and a test guide, and runs a no-hardware smoke check. It writes a ZIP on Windows or tar.gz on Linux plus SHA-256 in dist/. Build on Windows to produce Windows binaries; a Linux build is not a Windows build.

Windows tester receives the entire extracted folder, not a bare EXE. Python and Rust are build tools only. No installer or account required for ordinary pairing. Linux permission setup is explicit and only the helper's limited commands use sudo. The program uses no administrator rights for everyday pairing.

Public release gates: clean host build, resolved dependency/license inventory (including Python, Tcl/Tk, PyInstaller and Rust dependencies), reproducibility/locked build dependencies, OS-specific native library audit, fresh-machine no-network runtime test, antivirus/code signing review, and hardware acceptance. Current scripts are an experimental test-packaging path; no archive has been produced by this commit. macOS packaging remains pending. Never advertise all platforms as verified.
