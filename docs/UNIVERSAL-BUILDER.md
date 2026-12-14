# DK Universal Builder

Linux x86-64 first, Windows second, macOS third. Standalone, on-demand actual compilation, not an installer and not prebuilt-only extraction. The project remains independent of Media Window; the Builder architecture can be reused across DK Softworks products.

## End-user workflow (target, not a released package yet)
Extract the prepared Builder folder and double-click the native executable **Compile**. Select an output folder and press Compile in the graphical window. It builds and tests the native engine and GUI using the adjacent toolchain, then publishes only the portable native application folder. Double-click DKUniversalUnifier or use Open application. No sudo, registry, system menu installation, account, mandatory updater, or runtime download. The original Builder payload may be kept separately or deleted after a successful build.

## Producer workflow
Provide a relocatable Linux x86-64 toolchain prefix containing bin/python3 (with Tk and build-time PyInstaller/Pillow), cargo, rustc, cc, ar, their dependencies, linker/sysroot and upstream licenses/ directory. The prefix must work after relocation and cannot depend on host-installed build tools. The producer script exports a committed source tree, generates Cargo.lock, vendors all Cargo dependencies and builds the small native Compile launcher. It requires Git and a C compiler on the producer host only. It does not fetch a toolchain automatically.

`python3 packaging/prepare_linux_builder.py --toolchain /path/to/portable-toolchain --output /path/to/Builder --verify`

--verify actually compiles the relocated package once with isolated caches and offline Cargo resolution. It is not an OS-enforced network sandbox; run final acceptance on a disconnected clean machine without developer tools. Cargo dependencies are resolved and vendored at package preparation, not at end-user compile time. A future producer automation step will construct and validate the complete relocatable toolchain and record exact component hashes, licenses and versions. Do not label an incomplete toolchain package standalone.

Current output is a portable native executable plus its required runtime directory, not a single-file AppImage. AppImage production is a separate packaging step. Linux system kernel, desktop and compatible baseline libraries are still required. No Windows/macOS Builder code or toolchain yet. The existing v0.3.9 native prebuilt downloads remain available independently.

No physical receiver operation occurs during compilation. No system-wide changes are performed. The source-only v0.4.0 implementation does not constitute a tested, ready-to-download Builder distribution.
