"""Campus plan: loads the building list and drawing data from a JSON file.

The bundled file is ``app/static/campus/campus.json`` (a simplified sample plan). The
optional ``CAMPUS_CONFIG`` setting points to another file with the same keys. The file is
read once per process and cached, so it is part of the release and never local state.
"""

import json
from pathlib import Path

from flask import current_app

BUNDLED_FILE = Path(__file__).parent / "static" / "campus" / "campus.json"

_cache: dict[str, dict] = {}


def _path() -> Path:
    configured = current_app.config.get("CAMPUS_CONFIG") or ""
    return Path(configured) if configured else BUNDLED_FILE


def _points(value, what):
    if not isinstance(value, list) or not all(
        isinstance(p, list) and len(p) == 2 and all(isinstance(n, (int, float)) for n in p)
        for p in value
    ):
        raise ValueError(f"campus plan: {what} must be a list of [x, y] points")
    return [(float(x), float(y)) for x, y in value]


def _svg_points(points):
    return " ".join(f"{x:g},{y:g}" for x, y in points)


def load_campus(path: Path) -> dict:
    """Read and check one campus file; return a dict ready for the templates."""
    with open(path, encoding="utf-8") as handle:
        raw = json.load(handle)

    buildings = []
    seen = set()
    for item in raw.get("buildings", []):
        building_id = str(item["id"]).strip()
        if not building_id or len(building_id) > 20 or building_id in seen:
            raise ValueError(f"campus plan: building id {building_id!r} is empty, too long or repeated")
        seen.add(building_id)
        shape = _points(item["shape"], f"building {building_id} shape")
        label_x, label_y = _points([item["label_at"]], f"building {building_id} label_at")[0]
        buildings.append(
            {
                "id": building_id,
                "name": str(item["name"]),
                "points": _svg_points(shape),
                "label_x": label_x,
                "label_y": label_y,
            }
        )

    return {
        "name": raw.get("name", "Campus"),
        # Short label for the home page ("<short_name> · what's on"); defaults to the name.
        "short_name": raw.get("short_name") or raw.get("name", "Campus"),
        "note": raw.get("note", ""),
        "view_box": raw.get("viewBox", "0 0 1000 700"),
        "buildings": buildings,
        "by_id": {b["id"]: b for b in buildings},
        "areas": [
            {
                "kind": a.get("kind", "green"),
                "name": a.get("name", ""),
                "points": _svg_points(_points(a["shape"], "area shape")),
            }
            for a in raw.get("areas", [])
        ],
        "paths": [_svg_points(_points(p, "path")) for p in raw.get("paths", [])],
        "landmarks": [
            {"name": str(m["name"]), "x": float(m["at"][0]), "y": float(m["at"][1])}
            for m in raw.get("landmarks", [])
        ],
    }


def get_campus() -> dict:
    path = _path()
    key = str(path.resolve())
    if key not in _cache:
        _cache[key] = load_campus(path)
    return _cache[key]


def get_building(building_id):
    """The building with this id, or None (also for an empty id)."""
    if not building_id:
        return None
    return get_campus()["by_id"].get(building_id)


def building_choices():
    """(value, label) pairs for the admin form; the first one means 'no building'."""
    return [("", "Not on the map")] + [
        (b["id"], f"{b['id']} – {b['name']}") for b in get_campus()["buildings"]
    ]
