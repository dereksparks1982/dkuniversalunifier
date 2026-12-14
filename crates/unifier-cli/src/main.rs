#![forbid(unsafe_code)]
use std::process::ExitCode;
mod arsenal_descriptor;
#[cfg(any(target_os = "linux", target_os = "windows", target_os = "macos"))]
mod receiver_status;
#[cfg(any(target_os = "linux", target_os = "windows", target_os = "macos"))]
mod stored_removal;
#[cfg(any(target_os = "linux", target_os = "windows", target_os = "macos"))]
mod bolt_session;
#[cfg(any(target_os = "linux", target_os = "windows", target_os = "macos"))]
mod bolt_status;

fn main() -> ExitCode {
    match std::env::args().nth(1).as_deref() {
        Some("--version" | "-V") => { println!("DK Universal Unifier {}", dk_unifier_core::VERSION); ExitCode::SUCCESS }
        Some("capabilities") => { println!("{}", arsenal_descriptor::descriptor()); ExitCode::SUCCESS }
        Some("list") => list(),
        Some("inventory") => inventory(),
        Some("usb-presence") => usb_presence(),
        Some("receiver-status") => receiver_status_command(),
        Some("pair") => pair(),
        Some("pair-bolt") => pair_bolt(),
        Some("unpair") => unpair(),
        Some("unpair-stored") => unpair_stored(),
        None | Some("--help" | "-h") => {
            println!("DK Universal Unifier\n  list       List detected pairing-capable receivers as JSON\n  --version  Show version\n  capabilities  DK Arsenal discovery JSON (no hardware access)\n  inventory  Read device inventory\n  usb-presence  List Logitech receiver USB nodes without opening them\n  receiver-status  Read original Unifying receiver registers as JSON\n  pair <decimal-pid> <uid> --confirm  Pair a Unifying device; stdin EOF cancels.\n  pair-bolt <decimal-pid> <uid> --experimental --confirm  Experimental Bolt pairing.\n  unpair <decimal-pid> <uid> <slot> <decimal-wpid> <name> --confirm  Remove a verified Unifying slot.");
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
        capacity: dk_unifier_core::known_capacity(0x046d, r.product_id),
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
        let matches: Vec<_> = found.iter().filter(|r| r.uid.as_deref().is_some_and(|s| s.eq_ignore_ascii_case(&uid))).collect();
        if matches.len() != 1 || matches[0].product_id != pid || matches[0].family != ReceiverFamily::Unifying || matches[0].uid.as_deref() != Some(uid.as_str()) { eprintln!("Selected Unifying receiver missing or ambiguous"); return ExitCode::FAILURE; }
        let receiver = Receiver { vendor_id: 0x046d, product_id: pid, uid: Some(uid.clone()), protocol: Protocol::LogitechUnifying, capacity: dk_unifier_core::known_capacity(0x046d, pid) };
        if let Err(e) = validate_operation(&receiver, &Operation::Pair, true) { eprintln!("{e}"); return ExitCode::FAILURE; }
        let before_count = receiver_status::selected_count(pid, &uid).await;
        if before_count == Some(6) {
            emit(serde_json::json!({"event":"error","message":"No free pairing slot: receiver reports six persistent pairings."}));
            return ExitCode::FAILURE;
        }
        // A positive full-slot observation prevents an unnecessary pairing session.
        // Missing inventory does not prove capacity; the receiver remains authoritative.
        if receiver.capacity.is_some() && before_count.is_none() {
            if let Ok(Ok(groups)) = tokio::time::timeout(std::time::Duration::from_secs(45), openlogi_hid::enumerate()).await {
                let same: Vec<_> = groups.iter().filter(|g| g.receiver.vendor_id == 0x046d && g.receiver.product_id == pid && g.receiver.unique_id.as_deref() == Some(uid.as_str())).collect();
                if same.len() == 1 && dk_unifier_core::observed_full(receiver.capacity, same[0].paired.iter().map(|d| d.slot)) {
                    emit(serde_json::json!({"event":"error","message":"No free pairing slot: all six slots are reported occupied."}));
                    return ExitCode::FAILURE;
                }
            }
        }
        let (cmd_tx, cmd_rx) = tokio::sync::mpsc::unbounded_channel();
        let (evt_tx, mut evt_rx) = tokio::sync::mpsc::unbounded_channel();
        std::thread::spawn(move || {
            // A line or EOF requests cooperative cancellation, including GUI exit.
            let mut line = String::new();
            let _ = std::io::stdin().lock().read_line(&mut line);
            let _ = cmd_tx.send(PairingCommand::Cancel);
        });
        let backend = openlogi_hid::host::backend();
        let target = ReceiverSelector::ReceiverUid { product_id: pid, uid: uid.clone() };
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
            (Ok(()), Some(s)) => {
                emit(serde_json::json!({"event":"verifying","slot":s}));
                let after_count = receiver_status::selected_count(pid, &uid).await;
                let verification = match dk_unifier_core::verify_count_change(before_count, after_count, 1, 6) {
                    dk_unifier_core::CountVerification::Verified => "count_verified",
                    dk_unifier_core::CountVerification::Unavailable => "count_unavailable",
                    dk_unifier_core::CountVerification::Unexpected => "count_unexpected",
                };
                // The pairing event remains real even if the follow-up read
                // fails. Never suggest a blind retry that could add another device.
                emit(serde_json::json!({"event":"paired","slot":s,"verification":verification,
                    "before_count":before_count,"after_count":after_count}));
                ExitCode::SUCCESS
            }
            (Err(e), _) => { emit(serde_json::json!({"event":"error","message":e.to_string()})); ExitCode::FAILURE }
            _ => { eprintln!("Pairing ended without a confirmed slot"); ExitCode::FAILURE }
        }
    })
}

#[cfg(not(any(target_os = "linux", target_os = "windows", target_os = "macos")))]
fn inventory() -> ExitCode { eprintln!("Inventory not supported on this platform yet"); ExitCode::FAILURE }
#[cfg(not(any(target_os = "linux", target_os = "windows", target_os = "macos")))]
fn pair() -> ExitCode { eprintln!("Pairing not supported on this platform yet"); ExitCode::FAILURE }

#[cfg(any(target_os = "linux", target_os = "windows", target_os = "macos"))]
fn unpair() -> ExitCode {
    use dk_unifier_core::{Operation, Protocol, Receiver, validate_operation};
    use openlogi_hid::{DeviceRoute, ReceiverFamily};
    let args: Vec<_> = std::env::args().skip(2).collect();
    if args.len() != 6 || args[5] != "--confirm" {
        eprintln!("Unpairing requires receiver, slot, device identity and explicit confirmation.");
        return ExitCode::FAILURE;
    }
    let (Ok(pid), Ok(slot), Ok(wpid)) = (args[0].parse::<u16>(), args[2].parse::<u8>(), args[3].parse::<u16>()) else {
        eprintln!("Invalid receiver or device identifier"); return ExitCode::FAILURE;
    };
    let uid = args[1].clone();
    let name = args[4].clone();
    if !matches!(pid, 0xc52b | 0xc532) || name.trim().is_empty() { eprintln!("Unsupported receiver or missing device name"); return ExitCode::FAILURE; }
    let receiver = Receiver { vendor_id: 0x046d, product_id: pid, uid: Some(uid.clone()), protocol: Protocol::LogitechUnifying, capacity: Some(6) };
    if let Err(e) = validate_operation(&receiver, &Operation::Unpair { slot }, true) {
        eprintln!("{e}"); return ExitCode::FAILURE;
    }
    let rt = match tokio::runtime::Builder::new_current_thread().enable_all().build() {
        Ok(rt) => rt, Err(e) => { eprintln!("{e}"); return ExitCode::FAILURE; }
    };
    rt.block_on(async {
        let receivers = match tokio::time::timeout(std::time::Duration::from_secs(20), openlogi_hid::list_pairing_receivers()).await {
            Ok(Ok(r)) => r, _ => { eprintln!("Cannot verify receiver identity"); return ExitCode::FAILURE; }
        };
        let same: Vec<_> = receivers.iter().filter(|r| r.uid.as_deref().is_some_and(|s| s.eq_ignore_ascii_case(&uid))).collect();
        if same.len() != 1 || same[0].product_id != pid || same[0].family != ReceiverFamily::Unifying {
            eprintln!("Receiver missing or ambiguous"); return ExitCode::FAILURE;
        }
        let Some(before_count) = receiver_status::selected_count(pid, &uid).await else {
            eprintln!("Cannot verify receiver pairing count. No removal requested."); return ExitCode::FAILURE;
        };
        let before = match tokio::time::timeout(std::time::Duration::from_secs(45), openlogi_hid::enumerate()).await {
            Ok(Ok(r)) => r, _ => { eprintln!("Cannot verify current paired devices"); return ExitCode::FAILURE; }
        };
        let groups: Vec<_> = before.iter().filter(|r| r.receiver.vendor_id == 0x046d && r.receiver.product_id == pid && r.receiver.unique_id.as_deref() == Some(uid.as_str())).collect();
        if groups.len() != 1 || groups[0].paired.iter().filter(|d| d.slot == slot).count() != 1 ||
            !groups[0].paired.iter().any(|d| d.slot == slot && d.online && d.wpid == Some(wpid) && d.codename.as_deref() == Some(name.as_str())) {
            eprintln!("Selected device changed, is offline, or cannot be identified. Refresh and try again."); return ExitCode::FAILURE;
        }
        let unique_slots: std::collections::BTreeSet<_> = groups[0].paired.iter().map(|d| d.slot).collect();
        if unique_slots.len() != usize::from(before_count) || groups[0].paired.len() != unique_slots.len() || unique_slots.iter().any(|s| !(1..=6).contains(s)) {
            eprintln!("Incomplete or inconsistent device list. No removal requested; wake paired devices and refresh."); return ExitCode::FAILURE;
        }
        if receiver_status::selected_count(pid, &uid).await != Some(before_count) {
            eprintln!("Receiver count changed before removal. Refresh; no removal requested."); return ExitCode::FAILURE;
        }
        let other_slots: Vec<_> = groups[0].paired.iter().filter(|d| d.slot != slot).map(|d| (d.slot, d.wpid, d.codename.clone(), d.model_info.as_ref().map(|m| m.unit_id))).collect();
        let route = DeviceRoute::Unifying { receiver_uid: uid.clone(), slot };
        let backend = openlogi_hid::host::backend();
        if let Err(e) = openlogi_hid::pairing::unpair(&*backend, &route).await {
            eprintln!("Unpair request failed: {e}; refresh before retrying"); return ExitCode::FAILURE;
        }
        tokio::time::sleep(std::time::Duration::from_millis(500)).await;
        let after = match tokio::time::timeout(std::time::Duration::from_secs(45), openlogi_hid::enumerate()).await {
            Ok(Ok(r)) => r, _ => { eprintln!("Removal requested, but verification failed. Refresh before retrying."); return ExitCode::FAILURE; }
        };
        let groups: Vec<_> = after.iter().filter(|r| r.receiver.vendor_id == 0x046d && r.receiver.product_id == pid && r.receiver.unique_id.as_deref() == Some(uid.as_str())).collect();
        if groups.len() != 1 || groups[0].paired.iter().any(|d| d.slot == slot) ||
            !other_slots.iter().all(|(slot, wpid, name, unit)| groups[0].paired.iter().any(|d| d.slot == *slot &&
                (wpid.is_none() || d.wpid == *wpid) && (name.is_none() || &d.codename == name) &&
                (unit.is_none() || d.model_info.as_ref().map(|m| m.unit_id) == *unit))) {
            eprintln!("Removal requested, but slot state could not be verified. Refresh before retrying."); return ExitCode::FAILURE;
        }
        let after_count = receiver_status::selected_count(pid, &uid).await;
        if dk_unifier_core::verify_count_change(Some(before_count), after_count, -1, 6) != dk_unifier_core::CountVerification::Verified {
            eprintln!("Removal requested, but persistent pairing count could not be verified. Refresh Advanced; do not repeat blindly."); return ExitCode::FAILURE;
        }
        println!("{}", serde_json::json!({"event":"unpaired","slot":slot,"before_count":before_count,"after_count":after_count}));
        ExitCode::SUCCESS
    })
}

#[cfg(not(any(target_os = "linux", target_os = "windows", target_os = "macos")))]
fn unpair() -> ExitCode { eprintln!("Unpairing not supported on this platform yet"); ExitCode::FAILURE }

#[cfg(any(target_os = "linux", target_os = "windows", target_os = "macos"))]
fn receiver_status_command() -> ExitCode {
    let rt = match tokio::runtime::Builder::new_current_thread().enable_all().build() {
        Ok(rt) => rt, Err(e) => { eprintln!("{e}"); return ExitCode::FAILURE; }
    };
    match rt.block_on(async { tokio::time::timeout(std::time::Duration::from_secs(60), receiver_status::read_all()).await }) {
        Ok(Ok(rows)) => { println!("{}", serde_json::Value::Array(rows)); ExitCode::SUCCESS }
        Ok(Err(e)) => { eprintln!("Receiver status failed: {e}"); ExitCode::FAILURE }
        Err(_) => { eprintln!("Receiver status timed out"); ExitCode::FAILURE }
    }
}
#[cfg(not(any(target_os = "linux", target_os = "windows", target_os = "macos")))]
fn receiver_status_command() -> ExitCode { eprintln!("Receiver status unavailable on this platform"); ExitCode::FAILURE }

#[cfg(any(target_os = "linux", target_os = "windows", target_os = "macos"))]
fn usb_presence() -> ExitCode {
    let rt = match tokio::runtime::Builder::new_current_thread().enable_all().build() {
        Ok(rt) => rt, Err(e) => { eprintln!("{e}"); return ExitCode::FAILURE; }
    };
    let result = rt.block_on(async {
        let backend = openlogi_hid::host::backend();
        tokio::time::timeout(std::time::Duration::from_secs(8), backend.enumerate_hidpp()).await
    });
    match result {
        Ok(Ok(nodes)) => {
            let rows: Vec<_> = nodes.into_iter()
                .filter(|n| n.vendor_id == 0x046d && openlogi_hid::find_receiver(n.vendor_id,n.product_id).is_some())
                .map(|n| serde_json::json!({"vendor_id":n.vendor_id,"product_id":n.product_id,
                    "node":n.id.to_string()})).collect();
            println!("{}",serde_json::Value::Array(rows));
            ExitCode::SUCCESS
        }
        Ok(Err(e)) => { eprintln!("USB presence: {e}"); ExitCode::FAILURE }
        Err(_) => { eprintln!("USB presence timed out"); ExitCode::FAILURE }
    }
}
#[cfg(not(any(target_os = "linux", target_os = "windows", target_os = "macos")))]
fn usb_presence() -> ExitCode { eprintln!("USB presence unavailable on this platform"); ExitCode::FAILURE }

#[cfg(any(target_os = "linux", target_os = "windows", target_os = "macos"))]
fn unpair_stored() -> ExitCode {
    let args: Vec<_> = std::env::args().skip(2).collect();
    if args.len() != 7 || args[5] != "--experimental" || args[6] != "--confirm" {
        eprintln!("Experimental hardware validation only: unpair-stored <decimal-pid> <uid> <slot> <decimal-wpid> <stored-serial> --experimental --confirm");
        return ExitCode::FAILURE;
    }
    let (Ok(pid),Ok(slot),Ok(wpid)) = (args[0].parse::<u16>(),args[2].parse::<u8>(),args[3].parse::<u16>()) else {
        eprintln!("Invalid device identifiers"); return ExitCode::FAILURE;
    };
    let rt = match tokio::runtime::Builder::new_current_thread().enable_all().build() {
        Ok(rt) => rt, Err(e) => { eprintln!("{e}"); return ExitCode::FAILURE; }
    };
    // A whole-operation timeout must report an uncertain outcome; a timeout
    // after the removal write cannot be described as a harmless failure.
    match rt.block_on(async { tokio::time::timeout(std::time::Duration::from_secs(150),
        stored_removal::run(pid,&args[1],slot,wpid,&args[4])).await }) {
        Ok(Ok(())) => { println!("{}",serde_json::json!({"event":"unpaired","slot":slot,"verification":"stored_identities_verified"})); ExitCode::SUCCESS }
        Ok(Err(e)) => { eprintln!("{e}"); ExitCode::FAILURE }
        Err(_) => { eprintln!("Stored removal timed out; outcome may be uncertain. Refresh before retrying."); ExitCode::FAILURE }
    }
}
#[cfg(not(any(target_os = "linux", target_os = "windows", target_os = "macos")))]
fn unpair_stored() -> ExitCode { eprintln!("Stored removal unavailable"); ExitCode::FAILURE }

#[cfg(any(target_os = "linux", target_os = "windows", target_os = "macos"))]
fn pair_bolt() -> ExitCode { bolt_session::command() }
#[cfg(not(any(target_os = "linux", target_os = "windows", target_os = "macos")))]
fn pair_bolt() -> ExitCode { eprintln!("Bolt pairing unavailable"); ExitCode::FAILURE }
