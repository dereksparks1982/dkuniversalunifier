//! Experimental offline removal for original Unifying receivers.
//! A strict shared node lock spans identity reads, removal and verification.
//! No GUI entry until hardware validation of the stored-record path.
use std::{collections::BTreeMap, sync::Arc, time::Duration};
use openlogi_hid::host_lock::{lock_within, node_lock_name};
use openlogi_hidpp::{channel::HidppChannel, receiver::unifying::Receiver};
use crate::receiver_status::{parse_slot, stored_serial};

type Slots = BTreeMap<u8,(u16,String)>;

fn target_matches(slots: &Slots, slot: u8, wpid: u16, serial: &str) -> bool {
    slots.get(&slot).is_some_and(|(id,s)| *id == wpid && s == serial)
}
fn verify_removed(before: &Slots, after: &Slots, slot: u8) -> bool {
    let mut expected = before.clone();
    expected.remove(&slot).is_some() && &expected == after
}
async fn snapshot(channel: &HidppChannel, receiver: &Receiver) -> Result<Slots,String> {
    let count = receiver.count_pairings().await.map_err(|_| "Pairing count unavailable")?;
    if count > 6 { return Err("Invalid pairing count".into()); }
    let mut slots = Slots::new();
    for slot in 1..=6u8 {
        let base = 0x20 + slot - 1;
        let Ok(raw) = channel.read_long_sub_register(0xff,0xb5,base,[0,0]).await else { continue; };
        let Some((wpid,_)) = parse_slot(&raw,base) else { continue; };
        let ext = 0x30 + slot - 1;
        let data = channel.read_long_sub_register(0xff,0xb5,ext,[0,0]).await
            .map_err(|_| "Extended slot identity unavailable")?;
        let serial = stored_serial(&data,ext).ok_or("Stored serial is invalid or unavailable")?;
        if slots.values().any(|(_,s)| s == &serial) {
            return Err("Duplicate stored serials".into());
        }
        slots.insert(slot,(wpid,serial));
    }
    let after = receiver.count_pairings().await.map_err(|_| "Pairing count unavailable")?;
    if count != after || slots.len() != usize::from(count) {
        return Err("Stored pairing inventory incomplete or changing".into());
    }
    Ok(slots)
}

pub async fn run(pid: u16, uid: &str, slot: u8, wpid: u16, serial: &str) -> Result<(),String> {
    if !matches!(pid,0xc52b|0xc532) || !(1..=6).contains(&slot)
        || wpid == 0 || wpid == 0xffff || uid.trim().is_empty()
        || serial.len()!=8 || !serial.bytes().all(|b| b.is_ascii_hexdigit())
        || serial == "00000000" || serial.eq_ignore_ascii_case("FFFFFFFF") {
        return Err("Invalid or unsupported receiver/device identity".into());
    }
    let serial = serial.to_ascii_uppercase();
    let backend = openlogi_hid::host::backend();
    let nodes = backend.enumerate_hidpp().await.map_err(|e| e.to_string())?;
    let mut target = None;
    for node in nodes.into_iter().filter(|n| n.vendor_id == 0x046d && n.product_id == pid) {
        let channel = match backend.open_hidpp(&node).await {
            Ok(Some(c)) => c,
            _ => return Err("Cannot identify every matching receiver interface; no removal requested".into()),
        };
        let lock = lock_within(&node_lock_name(&node.id),Duration::from_secs(2)).await
            .map_err(|_| "Receiver lock unavailable; no removal requested")?
            .ok_or("Receiver busy; no removal requested")?;
        let receiver = Receiver::new(Arc::clone(&channel)).map_err(|_| "Receiver unavailable")?;
        let info = receiver.get_receiver_info().await.map_err(|_| "Receiver identity unavailable")?;
        if !info.serial_number.eq_ignore_ascii_case(uid) { continue; }
        if target.is_some() || info.serial_number != uid || info.pairing_slots != 6 {
            return Err("Ambiguous receiver or unconfirmed capacity; no removal requested".into());
        }
        target = Some((channel,receiver,lock));
    }
    let (channel,receiver,_lock) = target.ok_or("Selected receiver not found")?;
    let before = snapshot(&channel,&receiver).await?;
    if !target_matches(&before,slot,wpid,&serial) {
        return Err("Stored device identity changed; no removal requested".into());
    }
    if snapshot(&channel,&receiver).await? != before {
        return Err("Stored inventory changed; no removal requested".into());
    }
    // One request only, with no automatic retry even if the response is lost.
    channel.write_register(0xff,0xb2,[0x03,slot,0]).await
        .map_err(|_| "Removal request outcome uncertain; refresh before any further operation")?;
    tokio::time::sleep(Duration::from_millis(500)).await;
    let after = snapshot(&channel,&receiver).await.map_err(|_| "Removal requested; postflight inventory unavailable. Refresh before retrying.")?;
    if !verify_removed(&before,&after,slot) {
        return Err("Removal requested; preserved device identities could not be verified. Refresh before retrying.".into());
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn sample()->Slots {
        BTreeMap::from([(1,(0x404d,"11223344".into())),(2,(0x404f,"55667788".into()))])
    }
    #[test] fn exact_identity_required() {
        let s=sample();
        assert!(target_matches(&s,1,0x404d,"11223344"));
        assert!(!target_matches(&s,1,0x404d,"55667788"));
        assert!(!target_matches(&s,1,0x404f,"11223344"));
    }
    #[test] fn only_selected_slot_may_disappear() {
        let s=sample();
        let mut after=s.clone();
        after.remove(&1);
        assert!(verify_removed(&s,&after,1));
        after.insert(2,(0x404f,"00000001".into()));
        assert!(!verify_removed(&s,&after,1));
        assert!(!verify_removed(&s,&Slots::new(),1));
    }
}
