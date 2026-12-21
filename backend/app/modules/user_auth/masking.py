def mask(value: str) -> str:
    if "@" in value:
        local, domain = value.rsplit("@", 1)
        return (local[:1] if len(local) > 1 else "") + "***@" + domain
    return value[:3] + "****" + value[-4:] if len(value) >= 10 else "***"
