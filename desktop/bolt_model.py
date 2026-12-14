"""Pure Bolt pairing presentation helpers; no hardware access."""
def passkey_instructions(event):
    if event.get("method")=="keyboard":
        digits=event.get("digits")
        if isinstance(digits,str) and len(digits)==6 and digits.isascii() and digits.isdigit():
            return "Type " + digits + " on the NEW keyboard, then press Enter."
    if event.get("method")=="pointer":
        clicks=event.get("clicks")
        if isinstance(clicks,list) and len(clicks)==10 and all(c in ("Left","Right") for c in clicks):
            return "On the NEW mouse, click in this order:\n" + " · ".join(clicks) + "\nThen press both buttons together."
    raise ValueError("Invalid Bolt authentication instruction")

def selection_command(ids,index):
    if type(index) is not int or not 0<=index<len(ids):
        raise ValueError("Select a discovered device first")
    ident=ids[index]
    if type(ident) is not int or not 1<=ident<=64:
        raise ValueError("Invalid session device identifier")
    return "select %d\n" % ident
