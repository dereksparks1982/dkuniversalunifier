#![forbid(unsafe_code)]
use std::process::ExitCode;

fn main() -> ExitCode {
    match std::env::args().nth(1).as_deref() {
        Some("--version" | "-V") => { println!("DK Universal Unifier {}", dk_unifier_core::VERSION); ExitCode::SUCCESS }
        Some("list") => list(),
        None | Some("--help" | "-h") => {
            println!("DK Universal Unifier\n  list       List detected pairing-capable receivers as JSON\n  --version  Show version\nPairing writes are not enabled in this scaffold.");
            ExitCode::SUCCESS
        }
        Some(other) => { eprintln!("Unknown command: {other}"); ExitCode::FAILURE }
    }
}

#[cfg(any(target_os = "linux", target_os = "windows", target_os = "macos"))]
fn list() -> ExitCode {
    use dk_unifier_core::{Protocol, Receiver};
    use openlogi_hid::ReceiverFamily;
    let runtime = match tokio::runtime::Builder::new_current_thread().enable_all().build() {
        Ok(rt) => rt, Err(e) => { eprintln!("Runtime: {e}"); return ExitCode::FAILURE; }
    };
    let result = runtime.block_on(async {
        tokio::time::timeout(std::time::Duration::from_secs(20), openlogi_hid::list_pairing_receivers()).await
    });
    let upstream = match result {
        Ok(Ok(r)) => r,
        Ok(Err(e)) => { eprintln!("Receiver discovery failed: {e:?}"); return ExitCode::FAILURE; }
        Err(_) => { eprintln!("Receiver discovery timed out"); return ExitCode::FAILURE; }
    };
    let receivers: Vec<Receiver> = upstream.into_iter().map(|r| Receiver {
        vendor_id: 0x046d, product_id: r.product_id, uid: r.uid,
        protocol: match r.family { ReceiverFamily::Unifying => Protocol::LogitechUnifying, ReceiverFamily::Bolt => Protocol::LogitechBolt },
        capacity: None,
    }).collect();
    match serde_json::to_string_pretty(&receivers) {
        Ok(json) => { println!("{json}"); ExitCode::SUCCESS }
        Err(e) => { eprintln!("{e}"); ExitCode::FAILURE }
    }
}

#[cfg(not(any(target_os = "linux", target_os = "windows", target_os = "macos")))]
fn list() -> ExitCode {
    eprintln!("Native receiver discovery is not implemented on this operating system yet.");
    ExitCode::FAILURE
}
