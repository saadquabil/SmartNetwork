"""Contrat commun aux fichiers JSON, au frontend et aux futurs algorithmes."""
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator

SiteId = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,24}$")]
Name = Annotated[str, Field(min_length=1, max_length=64)]
PositiveAmount = Annotated[int, Field(gt=0, le=10**12)]
Budget = Annotated[int, Field(ge=0, le=10**12)]


class Model(BaseModel):
    model_config = ConfigDict(
        extra="forbid", strict=True, str_strip_whitespace=True, allow_inf_nan=False
    )


class Site(Model):
    id: SiteId
    name: Name
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)

    @model_validator(mode="after")
    def coordinates(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Renseigner ensemble la latitude et la longitude.")
        return self


class Pair(Model):
    source: SiteId
    target: SiteId

    @property
    def key(self) -> tuple[str, str]:
        # Même câble physique dans les deux sens, facturé une fois.
        return min(self.source, self.target), max(self.source, self.target)


class Link(Pair):
    cost_dh: PositiveAmount
    latency_ms: float = Field(gt=0, le=10**9)
    capacity_mbps: PositiveAmount


class Offer(Pair):
    price_dh: PositiveAmount
    extra_mbps: PositiveAmount


class Network(Model):
    name: Name
    sites: list[Site] = Field(min_length=2, max_length=100)
    links: list[Link] = Field(min_length=1, max_length=400)
    offers: list[Offer] = Field(default_factory=list, max_length=400)
    resilience_budget_dh: Budget = 0
    capacity_budget_dh: Budget = 0

    @model_validator(mode="after")
    def check_references(self):
        ids = {s.id for s in self.sites}
        if len(ids) != len(self.sites):
            raise ValueError("Chaque identifiant de site doit être unique.")
        cables: set[tuple[str, str]] = set()
        for link in self.links:
            a, b = link.key
            if a == b:
                raise ValueError(f"Le site {a} ne peut pas être relié à lui-même.")
            if a not in ids or b not in ids:
                raise ValueError(f"La liaison {a} – {b} désigne un site inconnu.")
            if link.key in cables:
                raise ValueError(f"La liaison {a} – {b} est en double.")
            cables.add(link.key)
        offered = set()
        for offer in self.offers:
            if offer.key not in cables:
                raise ValueError("Chaque offre doit correspondre à une liaison existante.")
            if offer.key in offered:
                raise ValueError("Une seule offre par liaison est acceptée.")
            offered.add(offer.key)
        return self
