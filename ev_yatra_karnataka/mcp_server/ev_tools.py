from pathlib import Path
from mcp.server.fastmcp import FastMCP
mcp = FastMCP("ev-yatra")
DATA = Path(__file__).resolve().parents[1] / "data" / "vehicle_specs.txt"

@mcp.tool()
def estimate_remaining_range(full_charge_range_km: float, battery_percent: float) -> float:
    """Simple linear estimate of remaining driving range."""
    return max(0.0, full_charge_range_km * battery_percent / 100.0)

@mcp.tool()
def lookup_vehicle(brand_model: str) -> dict:
    """Look up vehicle specifications in the local TXT file."""
    for line in DATA.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.lstrip().startswith("#"):
            p=[x.strip() for x in line.split("|")]
            if len(p)>=4 and brand_model.lower() in p[0].lower():
                return {"name":p[0],"battery_kwh":p[1],"range_km":p[2],"notes":p[3]}
    return {"found":False,"message":"Vehicle not in starter dataset"}
if __name__ == "__main__":
    mcp.run()
