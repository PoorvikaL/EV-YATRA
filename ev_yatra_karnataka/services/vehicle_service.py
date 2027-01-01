from pathlib import Path
DATA = Path(__file__).resolve().parents[1] / "data" / "vehicle_specs.txt"

def find_vehicle(brand, model):
    target = (brand + " " + model).lower().strip()
    for line in DATA.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"): continue
        p = [x.strip() for x in line.split("|")]
        if len(p) >= 4 and (target == p[0].lower() or model.lower() in p[0].lower()):
            try: return {"name":p[0], "battery_kwh":float(p[1]), "range_km":float(p[2]), "notes":p[3]}
            except ValueError: return None
    return None
