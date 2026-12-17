"""Own creations: the reserved creator value (SPEC-031 OWN-01, Q-084)."""

from .text import loose_key

OWN_CREATION = "Own creation"  # shown and suggested in this spelling (OWN-02, OWN-03)
_OWN_KEY = loose_key(OWN_CREATION)


def is_own_creation(creator_name: str | None) -> bool:
    """True for the reserved value, ignoring case, spaces and hyphens (OWN-01)."""
    return bool(creator_name) and loose_key(creator_name) == _OWN_KEY
