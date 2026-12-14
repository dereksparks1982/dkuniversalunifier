# Native build results

v0.3.2 Windows compilation failed on incorrect HID++ crate imports. v0.3.3 fixed those imports. GitHub Actions run 49341372850: Linux x86_64 completed successfully; Windows Rust compilation/tests advanced to packaging tests, where synthetic Linux/macOS stage fixtures failed due to unavailable POSIX executable permission bits on Windows. Windows ZIP publication was skipped. Mac builds were not yet confirmed when this document was written.

v0.3.4 introduced the Arsenal descriptor and offline fwupd JSON importer. v0.3.5 fixes the Windows fixture issue by running Unix-specific assembly tests on Unix hosts only (where the production assembler runs), and adds Windows-native archive and tamper tests on all hosts. Production executable-format, hash and Unix permission gates remain unchanged. No actual Windows package or universal release verified yet. No hardware test performed by Andy. The latest workflow must pass before tester publication.
