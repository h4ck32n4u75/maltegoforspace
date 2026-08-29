from maltego_trx.maltego import MaltegoMsg, MaltegoTransform
from maltego_trx.transform import DiscoverableTransform

from transforms._refs import add_ref_entity, parse_refs


class ShowParentSegments(DiscoverableTransform):
    """[Service] Show Parent Segment(s): materialize each Segment referenced
    in the service's `parent` field."""

    @classmethod
    def create_entities(cls, request: MaltegoMsg, response: MaltegoTransform):
        raw = request.getProperty("parent") or ""
        for ref in parse_refs(raw):
            add_ref_entity(response, ref, only_layer="SEG")
