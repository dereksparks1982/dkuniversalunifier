//! Stable discovery envelope for DK Arsenal. No HID or system access.
use serde_json::{json,Value};
pub fn descriptor()->Value {
    let desktop=cfg!(any(target_os="linux",target_os="windows",target_os="macos"));
    json!({
        "schema":1,"tool_id":"org.dksoftworks.dkuniversalunifier",
        "name":"DK Universal Unifier","host_collection":"DK Arsenal",
        "version":dk_unifier_core::VERSION,
        "platform":{"os":std::env::consts::OS,"arch":std::env::consts::ARCH},
        "standalone":true,"hardware_access_compiled":desktop,
        "hardware_validated":false,
        "capabilities":{
            "receiver_list":{"command":"list","available":desktop,"changes_pairings":false},
            "inventory":{"command":"inventory","available":desktop,"changes_pairings":false},
            "receiver_status":{"command":"receiver-status","available":desktop,"changes_pairings":false},
            "unifying_pairing":{"available":desktop,"requires_confirmation":true},
            "bolt_pairing":{"available":desktop,"experimental":true,"requires_confirmation":true},
            "firmware_workbench":{"available":desktop,"image_editing":true,"simulated_programming":true,"hardware_writes":false},
            "firmware_dfu_readback":{"available":desktop,"external_tool_required":true,"experimental":true,"hardware_validated":false},
            "firmware_programming":{"available":false},
            "crosslink_conversion":{"available":false}
        }
    })
}
#[cfg(test)]
mod tests {
    #[test] fn no_write_capability_overstatement(){
        let v=super::descriptor();
        assert_eq!(v["schema"],1);
        assert_eq!(v["capabilities"]["firmware_programming"]["available"],false);
        assert_eq!(v["capabilities"]["crosslink_conversion"]["available"],false);
        assert_eq!(v["hardware_validated"],false);
    }
}
