//! Read-only persistent Bolt inventory using the pinned upstream API.
//! No discovery, notification configuration, pairing or firmware writes.
use std::{sync::Arc,time::Duration};
use hidpp::receiver::bolt::Receiver;
use openlogi_hid::host_lock::lock_receiver_registers;
use serde_json::{json,Value};
const CAPACITY:u8=6;

fn valid_unit(id:[u8;4])->bool { id != [0;4] && id != [255;4] }
fn valid_count(c:u8)->Option<u8> { (c<=CAPACITY).then_some(c) }
fn complete(before:Option<u8>,after:Option<u8>,slots:usize)->bool {
    before.is_some() && before==after && after.map(usize::from)==Some(slots)
}
pub async fn selected_count(uid:&str)->Option<u8> {
    if uid.trim().is_empty(){return None;}
    tokio::time::timeout(Duration::from_secs(12),async {
        let backend=openlogi_hid::host::backend();
        let nodes=backend.enumerate_hidpp().await.ok()?;
        let mut matches=0;
        let mut count=None;
        for node in nodes.into_iter().filter(|n| n.vendor_id==0x046d && n.product_id==0xc548) {
            let channel=match backend.open_hidpp(&node).await.ok()? {Some(c)=>c,None=>continue};
            let _lock=lock_receiver_registers(&node.id,Duration::from_secs(2)).await?;
            let receiver=Receiver::new(channel).ok()?;
            let actual=receiver.get_unique_id().await.ok()?;
            if !actual.eq_ignore_ascii_case(uid){continue;}
            matches+=1;
            if actual==uid { count=receiver.count_pairings().await.ok().and_then(valid_count); }
        }
        if matches==1 {count} else {None}
    }).await.ok().flatten()
}
pub async fn read_all()->Result<Vec<Value>,String> {
    let backend=openlogi_hid::host::backend();
    let nodes=backend.enumerate_hidpp().await.map_err(|e|e.to_string())?;
    let mut rows=Vec::new();
    for node in nodes.into_iter().filter(|n| n.vendor_id==0x046d && n.product_id==0xc548) {
        let Ok(Some(channel))=backend.open_hidpp(&node).await else {continue;};
        let Some(_lock)=lock_receiver_registers(&node.id,Duration::from_secs(2)).await else {continue;};
        let Ok(receiver)=Receiver::new(Arc::clone(&channel)) else {continue;};
        let Ok(uid)=receiver.get_unique_id().await else {continue;};
        if uid.trim().is_empty(){continue;}
        let before=receiver.count_pairings().await.ok().and_then(valid_count);
        let mut slots=Vec::new();
        let mut identities=std::collections::BTreeSet::new();
        let mut unique=true;
        for slot in 1..=CAPACITY {
            let Ok(info)=receiver.get_device_pairing_information(slot).await else {continue;};
            if !valid_unit(info.unit_id) || !identities.insert(info.unit_id) {unique=false;}
            let codename=receiver.get_device_codename(slot).await.ok()
                .filter(|s|!s.trim().is_empty()&&!s.chars().any(char::is_control));
            slots.push(json!({"slot":slot,"wpid":if info.wpid==0||info.wpid==0xffff{None}else{Some(info.wpid)},
                "kind":format!("{:?}",info.kind).to_lowercase(),"codename":codename,
                "encrypted":info.encrypted,"stored_only":true,"online":false}));
        }
        let after=receiver.count_pairings().await.ok().and_then(valid_count);
        let count=if before.is_some()&&before==after {after}else{None};
        rows.push(json!({"uid":uid,"product_id":0xc548,"capacity":CAPACITY,
            "paired_count":count,"free_slots":count.map(|c|CAPACITY-c),
            "stored_slots":slots,"stored_slots_complete":unique&&complete(before,after,slots.len()),
            "firmware":null}));
    }
    Ok(rows)
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test] fn counts_are_bounded(){assert_eq!(valid_count(6),Some(6));assert_eq!(valid_count(7),None);}
    #[test] fn complete_requires_stable_count(){assert!(complete(Some(2),Some(2),2));assert!(!complete(None,None,0));assert!(!complete(Some(2),Some(3),3));assert!(!complete(Some(2),Some(2),1));}
    #[test] fn identity_is_not_blank(){assert!(!valid_unit([0;4]));assert!(!valid_unit([255;4]));assert!(valid_unit([1,2,3,4]));}
}
