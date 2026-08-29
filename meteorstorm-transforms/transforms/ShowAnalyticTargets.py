from maltego_trx.maltego import MaltegoMsg, MaltegoTransform
from maltego_trx.transform import DiscoverableTransform

from transforms._refs import add_ref_entity, parse_refs


class ShowAnalyticTargets(DiscoverableTransform):
    """[Analytic] Show Targets: materialize every structural entity
    referenced in `target_refs` (TOE / TDM / TRE per `target_type`)."""

    @classmethod
    def create_entities(cls, request: MaltegoMsg, response: MaltegoTransform):
        raw = request.getProperty("target_refs") or ""
        for ref in parse_refs(raw):
            add_ref_entity(response, ref)
