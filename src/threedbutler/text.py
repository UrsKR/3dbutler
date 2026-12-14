"""Texts shown to the user (NFR-11)."""


def plural(count: int, singular: str, plural_form: str | None = None) -> str:
    """"1 model", "0 models", "2 models"; irregular plurals are given explicitly."""
    word = singular if count == 1 else (plural_form or singular + "s")
    return f"{count} {word}"
