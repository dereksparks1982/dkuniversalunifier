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
    #[test] fn model_roundtrip() {
        let r = receiver();
        assert_eq!(r, serde_json::from_str::<Receiver>(&serde_json::to_string(&r).unwrap()).unwrap());
    }
}
