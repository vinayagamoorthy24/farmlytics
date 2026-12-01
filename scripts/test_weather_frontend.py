import json
import httpx

with open('frontend/components/weather_view.js', 'r', encoding='utf-8') as f:
    js_content = f.read()

test_9 = ['Ariyalur', 'Chengalpattu', 'Chennai', 'Kallakurichi', 'Kanyakumari', 'Mayiladuthurai', 'Tenkasi', 'Tiruppur', 'Virudhunagar']
for d in test_9:
    pattern = f"name: '{d}'"
    assert pattern in js_content, f"Missing {d} in frontend TAMIL_NADU_38_DISTRICTS"

print("All 9 required districts present in frontend dropdown list: PASS")

# Now verify Thanjavur (IMD) vs Ariyalur (NASA POWER) response properties
with httpx.Client(base_url="http://127.0.0.1:8000") as client:
    r_thanjavur = client.get("/api/weather/current?district=Thanjavur").json()
    r_ariyalur = client.get("/api/weather/current?district=Ariyalur").json()

print("\n--- THANJAVUR (IMD) ---")
print(f"Source: {r_thanjavur.get('source')}")
print(f"Data type: {r_thanjavur.get('data_type')}")
print(f"Station: {r_thanjavur.get('station')}")
print(f"Forecast available: {r_thanjavur.get('forecast_available')}")
print(f"Forecast: {r_thanjavur.get('forecast')}")

assert r_thanjavur.get("source") == "IMD"
assert "Thanjavur" in (r_thanjavur.get("station") or "")
assert r_thanjavur.get("forecast_available") is True
assert r_thanjavur.get("forecast") is not None

print("\n--- ARIYALUR (NASA POWER) ---")
print(f"Source: {r_ariyalur.get('source')}")
print(f"Data type: {r_ariyalur.get('data_type')}")
print(f"Station: {r_ariyalur.get('station')}")
print(f"Location: {r_ariyalur.get('location')}")
print(f"Forecast available: {r_ariyalur.get('forecast_available')}")
print(f"Forecast: {r_ariyalur.get('forecast')}")
print(f"Historical available: {r_ariyalur.get('historical_available')}")
print(f"Historical records count: {len(r_ariyalur.get('recent_climate_history', []))}")

assert r_ariyalur.get("source") == "NASA_POWER"
assert r_ariyalur.get("station") is None
assert r_ariyalur.get("forecast_available") is False
assert r_ariyalur.get("forecast") is None
assert r_ariyalur.get("historical_available") is True
assert len(r_ariyalur.get("recent_climate_history", [])) > 0

print("\nThanjavur & Ariyalur validation: PASS")
