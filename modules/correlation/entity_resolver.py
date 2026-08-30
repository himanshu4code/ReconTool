import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol

import rapidfuzz


class OSINTResultLike(Protocol):
    """Anything with source/target/data — an OSINTResult or an
    OSINTResultRecord DB row both satisfy this."""

    source: str
    target: str
    data: dict


@dataclass
class Entity:
    id: str
    canonical_name: str = ""
    aliases: list[str] = field(default_factory=list)
    emails: list[str] = field(default_factory=list)
    usernames: list[str] = field(default_factory=list)
    phone_numbers: list[str] = field(default_factory=list)
    platforms: dict[str, dict] = field(default_factory=dict)
    domains: list[str] = field(default_factory=list)
    locations: list[str] = field(default_factory=list)
    confidence: float = 0.0
    last_updated: datetime = field(default_factory=datetime.utcnow)


class EntityResolver:
    """Merges OSINT results into unified entity profiles.

    Two-pass approach: ingest each result against existing entities using
    fuzzy matching, then do a full pairwise pass to catch entities that
    should merge because of identifiers discovered later.
    """

    def __init__(self, name_threshold: float = 85.0, username_threshold: float = 90.0):
        self.name_threshold = name_threshold
        self.username_threshold = username_threshold
        self.entities: dict[str, Entity] = {}

    def ingest_osint_result(self, result: OSINTResultLike) -> None:
        target = result.target
        data = result.data

        matched_id = self._find_match(target)
        if matched_id:
            entity = self.entities[matched_id]
        else:
            entity = Entity(id=str(uuid.uuid4()))
            self.entities[entity.id] = entity

        self._merge_target(entity, target, data, result.source)

    def _find_match(self, target: str) -> str | None:
        target_lower = target.lower()
        for eid, entity in self.entities.items():
            if target_lower in {e.lower() for e in entity.emails}:
                return eid
            for uname in entity.usernames:
                if rapidfuzz.fuzz.ratio(target_lower, uname.lower()) >= self.username_threshold:
                    return eid
            for alias in entity.aliases:
                if rapidfuzz.fuzz.ratio(target_lower, alias.lower()) >= self.name_threshold:
                    return eid
        return None

    def _merge_target(self, entity: Entity, target: str, data: dict, source: str) -> None:
        if "@" in target:
            if target not in entity.emails:
                entity.emails.append(target)
        elif target not in entity.usernames:
            entity.usernames.append(target)
        entity.platforms[source] = data
        entity.last_updated = datetime.utcnow()

    def resolve_all(self) -> dict[str, Entity]:
        """Second pass: merge entities that turn out to share identifiers."""
        merged = True
        while merged:
            merged = False
            ids = list(self.entities.keys())
            for i, eid_a in enumerate(ids):
                if eid_a not in self.entities:
                    continue
                for eid_b in ids[i + 1 :]:
                    if eid_b not in self.entities:
                        continue
                    if self._should_merge(self.entities[eid_a], self.entities[eid_b]):
                        self._merge_entities(eid_a, eid_b)
                        merged = True
        return self.entities

    def _should_merge(self, a: Entity, b: Entity) -> bool:
        if set(a.emails) & set(b.emails):
            return True
        if set(a.usernames) & set(b.usernames):
            return True
        for ua in a.usernames:
            for ub in b.usernames:
                if rapidfuzz.fuzz.ratio(ua.lower(), ub.lower()) >= self.username_threshold:
                    return True
        return False

    def _merge_entities(self, keep_id: str, drop_id: str) -> None:
        keep = self.entities[keep_id]
        drop = self.entities.pop(drop_id)

        keep.aliases = list(set(keep.aliases) | set(drop.aliases))
        keep.emails = list(set(keep.emails) | set(drop.emails))
        keep.usernames = list(set(keep.usernames) | set(drop.usernames))
        keep.phone_numbers = list(set(keep.phone_numbers) | set(drop.phone_numbers))
        keep.domains = list(set(keep.domains) | set(drop.domains))
        keep.locations = list(set(keep.locations) | set(drop.locations))
        keep.platforms.update(drop.platforms)
        keep.last_updated = datetime.utcnow()
