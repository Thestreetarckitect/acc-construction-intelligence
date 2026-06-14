"""
APS Model Derivative — Element Property Extractor for 4D Linking
Fetches BIM element properties from a model translated via APS.
Looks for Activity ID / WBS Code parameters to link elements → P6 activities.

.env:
  ACC_MODEL_URN        = base64-encoded URN of the Revit/NWC model in ACC Docs
  ACC_PROJECT_ID       = b.xxxxx
  P6_ACTIVITY_PARAM    = ActivityId     (Revit shared param name, default "ActivityId")
  P6_WBS_PARAM         = WBSCode        (Revit shared param name, default "WBSCode")
"""

import os, sys, json, time
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

import requests
from auth.aps_auth import headers
from dotenv import load_dotenv
load_dotenv()

BASE          = "https://developer.api.autodesk.com"
MODEL_URN     = os.getenv("ACC_MODEL_URN", "")
ACTIVITY_PARAM = os.getenv("P6_ACTIVITY_PARAM", "ActivityId")
WBS_PARAM     = os.getenv("P6_WBS_PARAM", "WBSCode")

OUT_DIR = Path(__file__).parent.parent / "data" / "output"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def get_viewables(urn: str) -> list[dict]:
    """List all 3D viewables (GUIDs) in the translated model."""
    url = f"{BASE}/modelderivative/v2/designdata/{urn}/metadata"
    r = requests.get(url, headers=headers(), timeout=30)
    r.raise_for_status()
    data = r.json().get("data", {})
    return [v for v in data.get("metadata", []) if v.get("role") == "3d"]


def get_element_properties(urn: str, guid: str) -> list[dict]:
    """
    Fetch all element properties for a viewable.
    Large models: APS queues this as a job — poll until 200.
    """
    url = f"{BASE}/modelderivative/v2/designdata/{urn}/metadata/{guid}/properties"
    params = {"forceget": "true"}
    for attempt in range(12):
        r = requests.get(url, headers=headers(), params=params, timeout=60)
        if r.status_code == 200:
            return r.json().get("data", {}).get("collection", [])
        if r.status_code == 202:
            print(f"  Waiting for properties job... ({attempt+1}/12)")
            time.sleep(10)
            continue
        r.raise_for_status()
    raise TimeoutError("Model properties job did not complete in time")


def extract_link_params(element: dict, activity_param: str, wbs_param: str) -> dict | None:
    """
    Scan element properties for ActivityId or WBSCode.
    Returns {dbid, name, category, activity_id, wbs_code} or None if no link params found.
    """
    activity_id = None
    wbs_code    = None
    name        = element.get("name", "")
    category    = ""

    for prop_group in element.get("properties", []):
        group_name = prop_group.get("displayName", "")
        if group_name == "Category":
            category = prop_group.get("displayValue", "")
        for prop in prop_group.get("properties", {}).items() if isinstance(prop_group.get("properties"), dict) else []:
            pass

        # Properties can be a dict or list depending on API version
        props = prop_group.get("properties", {})
        if isinstance(props, dict):
            for k, v in props.items():
                if k.lower() == activity_param.lower() and v:
                    activity_id = str(v).strip()
                if k.lower() == wbs_param.lower() and v:
                    wbs_code = str(v).strip()
        elif isinstance(props, list):
            for p in props:
                if isinstance(p, dict):
                    k = p.get("displayName", p.get("name", ""))
                    v = p.get("displayValue", p.get("value", ""))
                    if k.lower() == activity_param.lower() and v:
                        activity_id = str(v).strip()
                    if k.lower() == wbs_param.lower() and v:
                        wbs_code = str(v).strip()

    if not activity_id and not wbs_code:
        return None

    return {
        "dbid":        element.get("objectid"),
        "name":        name,
        "category":    category,
        "activity_id": activity_id or "",
        "wbs_code":    wbs_code or "",
    }


def run(
    urn: str = MODEL_URN,
    activity_param: str = ACTIVITY_PARAM,
    wbs_param: str = WBS_PARAM,
) -> list[dict]:
    if not urn:
        raise EnvironmentError("ACC_MODEL_URN not set in .env")

    print(f"Model URN: {urn[:40]}...")
    viewables = get_viewables(urn)
    print(f"3D viewables: {len(viewables)}")
    if not viewables:
        raise ValueError("No 3D viewables found — model may not be translated yet")

    all_links = []
    for view in viewables:
        guid = view["guid"]
        view_name = view.get("name", guid)
        print(f"Fetching properties: {view_name}")
        elements = get_element_properties(urn, guid)
        print(f"  Elements: {len(elements)}")

        for el in elements:
            link = extract_link_params(el, activity_param, wbs_param)
            if link:
                link["viewable_guid"] = guid
                link["viewable_name"] = view_name
                all_links.append(link)

        # Only process first viewable for composite models (NWC aggregates)
        break

    print(f"Elements with P6 link params: {len(all_links)}")

    out_path = OUT_DIR / "model_links.json"
    out_path.write_text(json.dumps(all_links, indent=2))
    print(f"Wrote → {out_path}")
    return all_links


def build_activity_element_map(model_links: list[dict]) -> dict[str, list[int]]:
    """activity_id → [dbid, dbid, ...]  for 4D viewer coloring."""
    mapping: dict[str, list[int]] = {}
    for link in model_links:
        aid = link.get("activity_id", "")
        wbs = link.get("wbs_code", "")
        key = aid or wbs
        if key:
            mapping.setdefault(key, []).append(link["dbid"])
    return mapping


if __name__ == "__main__":
    links = run()
    mapping = build_activity_element_map(links)
    print(f"\nActivities with model elements: {len(mapping)}")
    for k, v in list(mapping.items())[:5]:
        print(f"  {k}: {len(v)} elements")
