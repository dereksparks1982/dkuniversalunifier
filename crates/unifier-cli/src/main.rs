#![forbid(unsafe_code)]
use std::process::ExitCode;

fn main() -> ExitCode {
    match std::env::args().nth(1).as_deref() {
        Some("--version" | "-V") => { println!("DK Universal Unifier {}", dk_unifier_core::VERSION); ExitCode::SUCCESS }
        Some("list") => list(),
        Some("inventory") => inventory(),
        Some("pair") => pair(),
        None | Some("--help" | "-h") => {
            println!("DK Universal Unifier\n  list       List detected pairing-capable receivers as JSON\n  --version  Show version\n  inventory  Read device inventory\n  pair <decimal-pid> <uid> --confirm  Pair a Unifying device; stdin EOF cancels.");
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

#[cfg(any(target_os = "linux", target_os = "windows", target_os = "macos"))]
fn inventory() -> ExitCode {
    let rt = match tokio::runtime::Builder::new_current_thread().enable_all().build() {
        Ok(rt) => rt, Err(e) => { eprintln!("{e}"); return ExitCode::FAILURE; }
    };
    match rt.block_on(async { tokio::time::timeout(std::time::Duration::from_secs(45), openlogi_hid::enumerate()).await }) {
        Ok(Ok(items)) => match serde_json::to_string(&items) {
            Ok(json) => { println!("{json}"); ExitCode::SUCCESS }
            Err(e) => { eprintln!("{e}"); ExitCode::FAILURE }
        },
        Ok(Err(e)) => { eprintln!("Inventory failed: {e:?}"); ExitCode::FAILURE }
        Err(_) => { eprintln!("Inventory timed out"); ExitCode::FAILURE }
    }
}

#[cfg(any(target_os = "linux", target_os = "windows", target_os = "macos"))]
fn pair() -> ExitCode {
    use dk_unifier_core::{Operation, Protocol, Receiver, validate_operation};
    use openlogi_hid::{PairingCommand, PairingEvent, ReceiverFamily, ReceiverSelector};
    use std::io::{BufRead, Write};
    let args: Vec<_> = std::env::args().skip(2).collect();
    if args.len() != 3 || args[2] != "--confirm" {
        eprintln!("Pairing requires product ID, receiver UID and --confirm"); return ExitCode::FAILURE;
    }
    let Ok(pid) = args[0].parse::<u16>() else { eprintln!("Invalid product ID"); return ExitCode::FAILURE; };
    let uid = args[1].clone();
    if uid.trim().is_empty() { eprintln!("Missing receiver UID"); return ExitCode::FAILURE; }
    let rt = match tokio::runtime::Builder::new_current_thread().enable_all().build() {
        Ok(rt) => rt, Err(e) => { eprintln!("{e}"); return ExitCode::FAILURE; }
    };
    fn emit(value: serde_json::Value) {
        let mut out = std::io::stdout().lock();
        let _ = writeln!(out, "{value}");
        let _ = out.flush();
    }
    rt.block_on(async {
        let found = match tokio::time::timeout(std::time::Duration::from_secs(20), openlogi_hid::list_pairing_receivers()).await {
            Ok(Ok(r)) => r,
            _ => { eprintln!("Cannot verify selected receiver"); return ExitCode::FAILURE; }
        };
        let matches: Vec<_> = found.iter().filter(|r| r.product_id == pid && r.uid.as_deref() == Some(uid.as_str()) && r.family == ReceiverFamily::Unifying).collect();
        if matches.len() != 1 { eprintln!("Selected Unifying receiver missing or ambiguous"); return ExitCode::FAILURE; }
        let receiver = Receiver { vendor_id: 0x046d, product_id: pid, uid: Some(uid.clone()), protocol: Protocol::LogitechUnifying, capacity: None };
        if let Err(e) = validate_operation(&receiver, &Operation::Pair, true) { eprintln!("{e}"); return ExitCode::FAILURE; }
        let (cmd_tx, cmd_rx) = tokio::sync::mpsc::unbounded_channel();
        let (evt_tx, mut evt_rx) = tokio::sync::mpsc::unbounded_channel();
        std::thread::spawn(move || {
            // A line or EOF requests cooperative cancellation, including GUI exit.
            let mut line = String::new();
            let _ = std::io::stdin().lock().read_line(&mut line);
            let _ = cmd_tx.send(PairingCommand::Cancel);
        });
        let backend = openlogi_hid::host::backend();
        let target = ReceiverSelector::ReceiverUid { product_id: pid, uid };
        let session = openlogi_hid::pairing::run_pairing(&*backend, target, cmd_rx, evt_tx);
        tokio::pin!(session);
        let mut slot = None;
        let mut result;
        loop {
            tokio::select! {
                r = &mut session => { result = r; break; }
                event = evt_rx.recv() => match event {
                    Some(PairingEvent::Searching) => emit(serde_json::json!({"event":"searching"})),
                    Some(PairingEvent::Paired { slot: s }) => slot = Some(s),
                    Some(PairingEvent::Failed(e)) => emit(serde_json::json!({"event":"error","message":e.to_string()})),
                    Some(_) => {},
                    None => { result = session.await; break; }
                }
            }
        }
        while let Ok(event) = evt_rx.try_recv() {
            if let PairingEvent::Paired { slot: s } = event { slot = Some(s); }
        }
        match (result, slot) {
            (Ok(()), Some(s)) => { emit(serde_json::json!({"event":"paired","slot":s})); ExitCode::SUCCESS }
            (Err(e), _) => { emit(serde_json::json!({"event":"error","message":e.to_string()})); ExitCode::FAILURE }
            _ => { eprintln!("Pairing ended without a confirmed slot"); ExitCode::FAILURE }
        }
    })
}

#[cfg(not(any(target_os = "linux", target_os = "windows", target_os = "macos")))]
fn inventory() -> ExitCode { eprintln!("Inventory not supported on this platform yet"); ExitCode::FAILURE }
#[cfg(not(any(target_os = "linux", target_os = "windows", target_os = "macos")))]
fn pair() -> ExitCode { eprintln!("Pairing not supported on this platform yet"); ExitCode::FAILURE }
