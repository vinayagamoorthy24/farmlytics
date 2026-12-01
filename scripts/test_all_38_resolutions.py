import sys
sys.path.insert(0, '.')
from backend.identity import get_all_districts
from backend.engines.weather_engine import resolve_district_weather, IMD_AWS_STATIONS

all_districts = get_all_districts()
total = len(all_districts)
print(f"Total districts in registry: {total}")

imd_count = 0
nasa_count = 0
missing_count = 0
successful_resolutions = 0

for d in all_districts:
    name = d.canonical_name
    res = resolve_district_weather(name)
    status = res.get("status")
    source = res.get("source")
    coords = res.get("coordinates")
    station = res.get("station")
    curr = res.get("current_weather")
    forecast_avail = res.get("forecast_available")
    forecast = res.get("forecast")
    
    if status == "DATA_AVAILABLE" and curr is not None:
        successful_resolutions += 1
        if source == "IMD":
            imd_count += 1
            assert station is not None, f"{name}: IMD station is None"
            assert forecast_avail is True, f"{name}: forecast_avail is False"
            assert forecast is not None, f"{name}: forecast is None"
        elif source == "NASA_POWER":
            nasa_count += 1
            assert station is None, f"{name}: NASA station is not None ({station})"
            assert forecast_avail is False, f"{name}: NASA forecast_avail is True"
            assert forecast is None, f"{name}: NASA forecast is not None"
            assert coords is not None, f"{name}: coords is None"
    else:
        missing_count += 1

print(f"\n{successful_resolutions}/{total} district resolutions successful\n")
print(f"IMD:\n{imd_count}\n")
print(f"NASA POWER:\n{nasa_count}\n")
print(f"Missing:\n{missing_count}\n")

assert successful_resolutions == 38
assert imd_count == 11
assert nasa_count == 27
assert missing_count == 0
print("38/38 DISTRICT RESOLUTIONS STRICT VERIFICATION: PASS")
