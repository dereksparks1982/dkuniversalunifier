//! Original Unifying receiver register reads, independent of arrival notifications.
//! Sources: Logitech HID++ 1.0 public excerpt sections 4.2, 4.5;
//! pinned OpenLogi read-only receiver API. Firmware selectors cross-checked
//! against Solaar documentation/implementation; no Solaar code is linked.
use std::{sync::Arc, time::Duration};
use openlogi_hid::host_lock::lock_receiver_registers;
use hidpp::{channel::HidppChannel, receiver::unifying::Receiver};
use serde_json::{json, Value};

const INDEX: u8 = 0xff;
const INFO: u8 = 0xb5;

fn parse_name(data: &[u8], selector: u8) -> Option<String> {
    if data.first().copied()? != selector { return None; }
    let length = usize::from(*data.get(1)?);
    if length == 0 || length > 14 { return None; }
    let name = std::str::from_utf8(data.get(2..2 + length)?).ok()?.trim();
    if name.is_empty() || name.chars().any(char::is_control) { return None; }
    Some(name.to_owned())
}
pub(crate) fn parse_slot(data: &[u8], selector: u8) -> Option<(u16, &'static str)> {
    if data.first().copied()? != selector { return None; }
    let wpid = u16::from_be_bytes([*data.get(3)?, *data.get(4)?]);
    if wpid == 0 || wpid == 0xffff { return None; }
    let kind = match *data.get(7)? {
        1 => "keyboard", 2 => "mouse", 3 => "numpad", 4 => "presenter",
        8 => "trackball", 9 => "touchpad", _ => "unknown",
    };
    Some((wpid, kind))
}
/// Extended pairing information contains the persisted device serial,
/// independent of the device's current connection or battery status.
pub(crate) fn stored_serial(data: &[u8], selector: u8) -> Option<String> {
    if data.first().copied()? != selector { return None; }
    let bytes: [u8;4] = data.get(1..5)?.try_into().ok()?;
    if bytes == [0;4] || bytes == [255;4] { return None; }
    Some(bytes.iter().map(|b| format!("{b:02X}")).collect::<Vec<_>>().join(""))
}
fn version_bytes(data: &[u8], selector: u8) -> Option<[u8;2]> {
    if data.first().copied()? != selector { return None; }
    Some([*data.get(1)?, *data.get(2)?])
}
async fn firmware_part(channel: &HidppChannel, selector: u8) -> Option<[u8;2]> {
    let data = channel.read_register(INDEX, 0xf1, [selector,0,0]).await.ok()?;
    version_bytes(&data,selector)
}
async fn firmware(channel: &HidppChannel) -> Value {
    let Some([a,b]) = firmware_part(channel,1).await else { return Value::Null; };
    let build = firmware_part(channel,2).await.map(|[a,b]| format!("{a:02X}{b:02X}"));
    let boot = firmware_part(channel,4).await.map(|[a,b]| format!("{a:02X}.{b:02X}"));
    json!({"version":format!("{a:02X}.{b:02X}"),"build":build,"bootloader":boot})
}

/// Read the persistent count only on the selected original Unifying receiver.
/// No device-arrival trigger, notification edits or firmware reads are needed.
/// A timeout or ambiguous identity yields None, not an invented count.
pub async fn selected_count(pid: u16, uid: &str) -> Option<u8> {
    if !matches!(pid, 0xc52b | 0xc532) || uid.trim().is_empty() { return None; }
    tokio::time::timeout(Duration::from_secs(12), async {
        let backend = openlogi_hid::host::backend();
        let nodes = backend.enumerate_hidpp().await.ok()?;
        let mut found = None;
        let mut matching = 0usize;
        for node in nodes.into_iter().filter(|n| n.vendor_id == 0x046d && n.product_id == pid) {
            let Ok(Some(channel)) = backend.open_hidpp(&node).await else { continue; };
            let Some(_phase) = lock_receiver_registers(&node.id, Duration::from_secs(2)).await else { continue; };
            let Ok(receiver) = Receiver::new(channel) else { continue; };
            let Ok(info) = receiver.get_receiver_info().await else { continue; };
            if !info.serial_number.eq_ignore_ascii_case(uid) { continue; }
            matching += 1;
            if info.serial_number != uid || info.pairing_slots != 6 { continue; }
            found = receiver.count_pairings().await.ok().filter(|c| *c <= 6);
        }
        if matching == 1 { found } else { None }
    }).await.ok().flatten()
}

pub async fn read_all() -> Result<Vec<Value>, String> {
    let backend = openlogi_hid::host::backend();
    let nodes = backend.enumerate_hidpp().await.map_err(|e| e.to_string())?;
    let mut rows = Vec::new();
    // Filter before opening: never open unrelated mice, keyboards or HID nodes.
    for node in nodes.into_iter().filter(|n| n.vendor_id == 0x046d && matches!(n.product_id,0xc52b|0xc532)) {
        let pid = node.product_id;
        let channel = match backend.open_hidpp(&node).await {
            Ok(Some(c)) => c,
            Ok(None) => continue,
            Err(_) => { rows.push(json!({"product_id":pid,"error":"Receiver interface unavailable"})); continue; }
        };
        let Some(_phase) = lock_receiver_registers(&node.id, Duration::from_secs(2)).await else {
            rows.push(json!({"product_id":pid,"error":"Receiver busy"})); continue;
        };
        let receiver = match Receiver::new(Arc::clone(&channel)) {
            Ok(r) => r, Err(_) => continue,
        };
        let info = match receiver.get_receiver_info().await {
            Ok(i) => i,
            Err(_) => { rows.push(json!({"product_id":pid,"error":"Receiver identity unavailable"})); continue; }
        };
        // The upstream receiver-info field represents total slot capacity on
        // these PIDs. Accept six only; preserve the actual count separately.
        let capacity = (info.pairing_slots == 6).then_some(6u8);
        let count = receiver.count_pairings().await.ok().filter(|c| *c <= 6);
        let mut slots = Vec::new();
        // Query documented original-Unifying 0x20/0x30/0x40 ranges, NOT
        // the upstream Bolt-style 0x50 pairing-information helper.
        for slot in 1..=6u8 {
            let selector = 0x20 + slot - 1;
            let Ok(data) = channel.read_long_sub_register(INDEX,INFO,selector,[0,0]).await else { continue; };
            let Some((wpid,kind)) = parse_slot(&data,selector) else { continue; };
            let name_selector = 0x40 + slot - 1;
            let name = channel.read_long_sub_register(INDEX,INFO,name_selector,[0,0]).await.ok()
                .and_then(|d| parse_name(&d,name_selector));
            let extended = 0x30 + slot - 1;
            let serial = channel.read_long_sub_register(INDEX,INFO,extended,[0,0]).await.ok()
                .and_then(|d| stored_serial(&d,extended));
            slots.push(json!({"slot":slot,"wpid":wpid,"kind":kind,"codename":name,"stored_serial":serial}));
        }
        // A count change during the slot walk invalidates the snapshot.
        let final_count = receiver.count_pairings().await.ok().filter(|c| *c <= 6);
        let stable = count.is_some() && count == final_count;
        let complete = stable && count.map(usize::from) == Some(slots.len());
        let count = if stable { final_count } else { None };
        let free = capacity.zip(count).map(|(cap,used)| cap-used);
        rows.push(json!({"uid":info.serial_number,"product_id":pid,
            "capacity":capacity,"paired_count":count,"free_slots":free,
            "stored_slots":slots,"stored_slots_complete":complete,
            "firmware":firmware(&channel).await}));
    }
    // Bolt uses its own register layout. An unavailable Bolt scan must not
    // discard the already collected Unifying status.
    if let Ok(Ok(mut bolt)) = tokio::time::timeout(Duration::from_secs(15),crate::bolt_status::read_all()).await {
        rows.append(&mut bolt);
    }
    Ok(rows)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test] fn original_slot_layout_is_big_endian() {
        let mut data=[0u8;16]; data[0]=0x20; data[3]=0x40; data[4]=0x4d; data[7]=1;
        assert_eq!(parse_slot(&data,0x20),Some((0x404d,"keyboard")));
        assert_eq!(parse_slot(&data,0x21),None);
        assert_eq!(parse_slot(&[0x20,0],0x20),None);
    }
    #[test] fn names_are_bounded() {
        assert_eq!(parse_name(&[0x40,3,b'K',b'4',b'0'],0x40).as_deref(),Some("K40"));
        assert_eq!(parse_name(&[0x40,15,b'A'],0x40),None);
        assert_eq!(parse_name(&[0x41,1,b'A'],0x40),None);
    }
    #[test] fn stored_serial_checks_identity() {
        assert_eq!(stored_serial(&[0x30,0x12,0x34,0x56,0x78],0x30).as_deref(),Some("12345678"));
        assert_eq!(stored_serial(&[0x31,1,2,3,4],0x30),None);
        assert_eq!(stored_serial(&[0x30,0,0,0,0],0x30),None);
        assert_eq!(stored_serial(&[0x30,255,255,255,255],0x30),None);
        assert_eq!(stored_serial(&[0x30,1],0x30),None);
    }
    #[test] fn firmware_checks_selector() {
        assert_eq!(version_bytes(&[1,0x12,0x08],1),Some([0x12,0x08]));
        assert_eq!(version_bytes(&[2,0x12,0x08],1),None);
    }
}
