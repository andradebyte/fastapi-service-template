def clean_text(value):
    """Tira os espaços das pontas; None vira texto vazio."""
    return (value or "").strip()


def normalize_email(value):
    """E-mail sem espaços e em minúsculas, para comparar e gravar sempre do mesmo jeito."""
    return clean_text(value).lower()


def looks_like_email(value):
    """Checagem simples (tem um @ com algo dos dois lados); a confirmação de verdade é enviar um e-mail."""
    local, _, domain = value.partition("@")
    return bool(local) and bool(domain) and "@" not in domain
