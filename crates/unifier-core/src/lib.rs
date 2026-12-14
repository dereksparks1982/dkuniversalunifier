#![forbid(unsafe_code)]
use serde::{Deserialize, Serialize};

pub const VERSION: &str = env!("CARGO_PKG_VERSION");

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Protocol { LogitechUnifying, LogitechBolt, DellUniversal, Bluetooth, Unknown }

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct Receiver {
    pub vendor_id: u16,
    pub product_id: u16,
    pub uid: Option<String>,
    pub protocol: Protocol,
    pub capacity: Option<u8>,
}

/// Known physical capacity for original Unifying and Bolt receiver PIDs.
/// Do not infer the same capacity for every HID++ 1.0 receiver.
pub fn known_capacity(vendor: u16, product: u16) -> Option<u8> {
    if vendor == 0x046d && matches!(product, 0xc52b | 0xc532 | 0xc548) { Some(6) } else { None }
}

/// Check a snapshot without guessing whether absent slots are empty.
pub fn observed_full(capacity: Option<u8>, slots: impl IntoIterator<Item = u8>) -> bool {
    let Some(max) = capacity else { return false; };
    let slots: std::collections::BTreeSet<_> = slots.into_iter().collect();
    max > 0 && (1..=max).all(|slot| slots.contains(&slot))
}

/// Receiver-side count corroboration, independent of the pairing notification.
/// A missing count must never be interpreted as zero.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum CountVerification { Verified, Unavailable, Unexpected }
pub fn verify_count_change(before: Option<u8>, after: Option<u8>, delta: i8, capacity: u8) -> CountVerification {
    match (before, after) {
        (Some(b), Some(a)) if b <= capacity && a <= capacity => {
            if i16::from(a) - i16::from(b) == i16::from(delta) { CountVerification::Verified }
            else { CountVerification::Unexpected }
        }
        (Some(b), _) if b > capacity => CountVerification::Unexpected,
        (_, Some(a)) if a > capacity => CountVerification::Unexpected,
        _ => CountVerification::Unavailable,
    }
}

impl Receiver {
    pub fn has_stable_identity(&self) -> bool {
        self.uid.as_ref().is_some_and(|uid| !uid.trim().is_empty())
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Operation { Inspect, Pair, Unpair { slot: u8 } }

/// Reject destructive operations without a stable receiver identity and explicit consent.
/// Pairing is enabled only for explicitly selected, supported receivers.
pub fn validate_operation(receiver: &Receiver, op: &Operation, confirmed: bool) -> Result<(), &'static str> {
    if matches!(op, Operation::Inspect) { return Ok(()); }
    if !receiver.has_stable_identity() { return Err("Receiver identity unavailable"); }
    if !confirmed { return Err("Explicit confirmation required"); }
    if !matches!(receiver.protocol, Protocol::LogitechUnifying | Protocol::LogitechBolt) {
        return Err("Unsupported receiver protocol");
    }
    if let Operation::Unpair { slot } = op {
        if *slot == 0 || receiver.capacity.is_some_and(|max| *slot > max) {
            return Err("Invalid pairing slot");
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    fn receiver() -> Receiver {
        Receiver { vendor_id: 0x046d, product_id: 0xc52b, uid: Some("test".into()),
            protocol: Protocol::LogitechUnifying, capacity: Some(6) }
    }
    #[test] fn consent_required() {
        assert!(validate_operation(&receiver(), &Operation::Pair, false).is_err());
    }
    #[test] fn invalid_slot_rejected() {
        assert!(validate_operation(&receiver(), &Operation::Unpair { slot: 7 }, true).is_err());
    }
    #[test] fn unknown_identity_rejected() {
        let mut r = receiver(); r.uid = None;
        assert!(validate_operation(&r, &Operation::Pair, true).is_err());
    }
    #[test] fn inspection_allowed() {
        assert!(validate_operation(&receiver(), &Operation::Inspect, false).is_ok());
    }
    #[test] fn known_capacity_is_model_specific() {
        assert_eq!(known_capacity(0x046d, 0xc52b), Some(6));
        assert_eq!(known_capacity(0x046d, 0xc532), Some(6));
        assert_eq!(known_capacity(0x046d, 0xc548), Some(6));
        assert_eq!(known_capacity(0x1234, 0xc52b), None);
    }
    #[test] fn full_requires_all_slots() {
        assert!(observed_full(Some(6), 1..=6));
        assert!(!observed_full(Some(6), [1, 1, 2, 3, 4, 5]));
        assert!(!observed_full(None, 1..=6));
        assert!(!observed_full(Some(6), [0, 1, 2, 3, 4, 5, 7]));
    }
    #[test] fn count_verification_is_conservative() {
        use CountVerification::*;
        assert_eq!(verify_count_change(Some(1), Some(2), 1, 6), Verified);
        assert_eq!(verify_count_change(Some(2), Some(1), -1, 6), Verified);
        assert_eq!(verify_count_change(Some(2), Some(2), 1, 6), Unexpected);
        assert_eq!(verify_count_change(Some(2), Some(0), -1, 6), Unexpected);
        assert_eq!(verify_count_change(None, Some(1), 1, 6), Unavailable);
        assert_eq!(verify_count_change(Some(6), Some(7), 1, 6), Unexpected);
    }
    #[test] fn model_roundtrip() {
        let r = receiver();
        assert_eq!(r, serde_json::from_str::<Receiver>(&serde_json::to_string(&r).unwrap()).unwrap());
    }
}
