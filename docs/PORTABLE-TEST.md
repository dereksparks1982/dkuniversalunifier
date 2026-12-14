# Universal test distribution

Extract the whole archive. Choose only the directory for your operating system and CPU architecture. Windows: DKUniversalUnifier.exe; macOS: DKUniversalUnifier.app; Linux: DKUniversalUnifier or Launch-DK-Unifier.sh. Do not move individual launchers away from their bundled runtime. On Unix use an extractor preserving permissions and symlinks. Do not bypass platform security checks. Development packages may require signing before use on another machine.

No Python, Rust, vendor software, accounts or online downloads should be required on supported systems. Linux access setup may require explicit administrator approval; never launch the GUI as root. Verify discovery and existing inventory first; pair a spare compatible device and keep backup input available before testing unpairing. Do not alter working pairings just to test.

Report OS, architecture, version, receiver model, operation and exact error. Native builds and offline clean-system acceptance are pending.

Verified earlier v0.3.3 native stages: Linux x86_64, macOS Intel and Apple Silicon built successfully. Windows Rust compiled but packaging tests failed. These are automated smoke tests, not physical acceptance. Keep old installations separate when evaluating new versions.
