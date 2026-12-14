"""Foreground-only receiver presence comparison; no hardware operations."""
def presence_signature(rows):
    if not isinstance(rows,list):
        raise ValueError("Invalid receiver presence response")
    keys = set()
    for row in rows:
        if not isinstance(row,dict):
            raise ValueError("Invalid receiver presence row")
        vendor,pid,node = row.get("vendor_id"),row.get("product_id"),row.get("node")
        if type(vendor) is not int or type(pid) is not int or not isinstance(node,str) or not node:
            raise ValueError("Invalid receiver node identity")
        keys.add((vendor,pid,node))
    return frozenset(keys)

class PresenceState:
    def __init__(self, baseline=None):
        self.baseline = baseline
        self.stale = baseline is None

    def update(self, current):
        # Once stale, a snapshot cannot become fresh just by reconnecting.
        # An explicit successful full inventory refresh is required.
        if self.baseline is None or current != self.baseline:
            self.stale = True
        return self.stale

    def failed(self):
        self.stale = True
