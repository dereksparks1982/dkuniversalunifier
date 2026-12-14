# Native build results

v0.3.2 Windows compilation failed on incorrect HID++ crate imports. v0.3.3 fixed those imports. GitHub Actions run 49341372850: Linux x86_64 completed successfully; Windows Rust compilation/tests advanced to packaging tests, where synthetic Linux/macOS stage fixtures failed due to unavailable POSIX executable permission bits on Windows. Windows ZIP publication was skipped. Mac builds were not yet confirmed when this document was written.

v0.3.4 introduced the Arsenal descriptor and offline fwupd JSON importer. v0.3.5 fixes the Windows fixture issue by running Unix-specific assembly tests on Unix hosts only (where the production assembler runs), and adds Windows-native archive and tamper tests on all hosts. Production executable-format, hash and Unix permission gates remain unchanged. No actual Windows package or universal release verified yet. No hardware test performed by Andy. The latest workflow must pass before tester publication.

Run 49344555438 for v0.3.9 completed all four native builds, Windows tester publication and universal assembly successfully. Published assets: https://github.com/dereksparks1982/dkuniversalunifier/releases/tag/v0.3.9-test-b0efb5e . No physical receiver acceptance inferred. The local v0.3.9 log supplied by the user reports 19 Rust, 11 packaging and 54 desktop tests passing, and successful standalone installation.
