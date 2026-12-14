# DK Universal Unifier
By DK Softworks. A universal, cross-platform wireless receiver manager for pairing, unpairing and configuring mice, keyboards and other wireless peripherals across multiple manufacturers and operating systems.

Version **0.1.0** — development scaffold, not a hardware-validated release.

Standalone first; DK Media Window Toolbox will consume the same engine. No vendor application, account, telemetry, forced update or mandatory background service.

## Developer entry points
- `cargo test --workspace` — core model tests.
- `cargo run -p dk-unifier-cli -- list` — native receiver discovery (requires Rust 1.99 and native platform build prerequisites; not hardware-tested yet).
- `cargo run -p dk-unifier-cli -- --version` — version.
- `git submodule update --init vendor/openlogi` — optional upstream reference checkout if available; the build uses a pinned Cargo dependency instead.

See [roadmap](docs/ROADMAP.md), [architecture](docs/ARCHITECTURE.md), [hardware acceptance](docs/HARDWARE-TESTS.md) and [third-party notices](third_party/README.md).
