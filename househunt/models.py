from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class RawPost:
    """What a source scraped, before any interpretation."""

    source: str  # nobroker | facebook | x | reddit
    url: str
    text: str
    author: str = ""
    posted_at: str = ""  # ISO 8601 if known, else the raw string the site showed
    where: str = ""  # group / subreddit / search query it came from
    # Structured fields, when the source provides them (NoBroker does).
    structured: dict = field(default_factory=dict)
    # Posted by a channel operator relaying someone else's listing: owner claims are second-hand.
    relay: bool = False


@dataclass
class Lead:
    source: str
    url: str
    text: str
    author: str
    posted_at: str
    where: str
    bhk: int | None = None
    deal: str = "rent"  # rent | lease (one lump sum, no monthly rent)
    rent: int | None = None
    deposit: str = ""  # amount or "N months", as stated
    furnishing: str = ""
    available_from: str = ""
    phones: list[str] = field(default_factory=list)
    emails: list[str] = field(default_factory=list)
    locality: str = ""
    address: str = ""  # street / building / landmark, when the source gives it
    lat: float | None = None
    lon: float | None = None
    distance_km: float | None = None
    distance_basis: str = "unknown"  # exact | locality | unknown
    poster_type: str = "unclear"  # owner | outgoing_tenant | broker | unclear
    kind: str = "listing"  # listing | seeker | room | other
    flags: list[str] = field(default_factory=list)
    also_seen_at: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)
