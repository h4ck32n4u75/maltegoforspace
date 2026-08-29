"""Look up upcoming radio passes for a satellite via the n2yo.com REST API.

Input entity: meteorstorm.Satellite (carries NORAD ID + observer position).
Output: one phantom meteorstorm.SatellitePasses entity summarizing pass count
+ per-pass azimuth notes.

The API key is read primarily from the Satellite entity's `api_key` property.
If that field is blank, the transform falls back to the N2YO_API_KEY
environment variable so existing env-var setups keep working. Get a free key
at https://www.n2yo.com/api/.
"""
import os

import requests
from maltego_trx.maltego import MaltegoMsg, MaltegoTransform
from maltego_trx.transform import DiscoverableTransform

N2YO_BASE = "https://api.n2yo.com/rest/v1/satellite/radiopasses"


class LookupSatellitePasses(DiscoverableTransform):
    @classmethod
    def create_entities(cls, request: MaltegoMsg, response: MaltegoTransform):
        api_key = (
            (request.getProperty("api_key") or "").strip()
            or os.environ.get("N2YO_API_KEY", "").strip()
        )
        if not api_key:
            response.addUIMessage(
                "API key required. Paste your n2yo.com API key into the "
                "'n2yo.com API Key' field on this Satellite entity (preferred), "
                "or export N2YO_API_KEY=<key> in the shell that launched "
                "Maltego. Free key at https://www.n2yo.com/api/."
            )
            return

        norad_id = request.getProperty("id")
        observer_lat = request.getProperty("observer_lat")
        observer_lng = request.getProperty("observer_lng")
        observer_alt = request.getProperty("observer_alt")
        days = request.getProperty("days") or "2"
        min_elevation = request.getProperty("min_elevation") or "40"

        url = (
            f"{N2YO_BASE}/{norad_id}/{observer_lat}/{observer_lng}/"
            f"{observer_alt}/{days}/{min_elevation}?apiKey={api_key}"
        )
        api_res = requests.get(url, timeout=15)
        api_res.raise_for_status()
        payload = api_res.json()

        info = payload.get("info", {})
        satname = info.get("satname", "")
        passescount = info.get("passescount", 0)

        ent = response.addEntity(
            "meteorstorm.SatellitePasses",
            f"{satname} ({passescount} passes)",
        )

        # Stash each pass as both a property (full record) and a display line
        # for the per-entity property panel; azimuth fields also get pulled out
        # into the entity Note so they're visible without expanding properties.
        note_lines: list[str] = []
        for i, item in enumerate(payload.get("passes", [])):
            for key, value in item.items():
                ent.addProperty(f"pass_{i}_{key}", value=str(value))
                ent.addDisplayInformation(str(value), f"pass_{i}_{key}")
                if key in {"startAzCompass", "endAzCompass", "startAz", "endAz"}:
                    note_lines.append(f"pass {i} {key}: {value}")
        ent.setNote("\n".join(note_lines))
