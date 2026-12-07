"""Search facets from available source fields, never invented geography."""
def location_choices(row):
    out=set()
    def add(kind,value):
        if isinstance(value,str) and value.strip() and len(value.strip())<=180:
            out.add(kind+"|"+value.strip())
    addresses=row.get("addresses")
    for addr in [row.get("address"),*(addresses if isinstance(addresses,list) else [])]:
        if not isinstance(addr,dict):continue
        add("Country",addr.get("addressCountry"))
        add("State / region",addr.get("addressRegion"))
        add("City",addr.get("addressLocality"))
    for k,label in (("country","Country"),("city","City")):add(label,row.get(k))
    raw=row.get("location") or ""
    if isinstance(raw,str):
        add("Location",raw)
        for value in raw.split(","):add("Place",value)
    return sorted(out)
