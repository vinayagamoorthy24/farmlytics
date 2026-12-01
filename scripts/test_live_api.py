import urllib.request
import json

def test_api():
    url = "http://127.0.0.1:8000/api/analyze"
    payload = {
        "district": "coimbatore",
        "season": "kharif",
        "irrigation": "borewell",
        "previous_crop": "maize",
        "has_residue": True,
        "has_fertilizer": True
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as resp:
        res = json.loads(resp.read().decode("utf-8"))
    
    print(f"Status Code: 200 OK")
    print(f"Season: {res.get('season')}")
    print(f"Irrigation: {res.get('irrigation')}")
    print(f"Total Crops Evaluated: {res.get('total_crops_evaluated')}")
    print(f"\nTop 3 Crop Recommendations:")
    for c in res.get("results", [])[:3]:
        print(f"\n-> {c['crop_name']} ({c['crop_id']}):")
        print(f"  Suitability: {c.get('suitability')}% | Risk Level: {c['risk_level']} | Risk Score: {c['risk_score']}")
        if c.get("explanation"):
            exp = c["explanation"]
            for sec_key in ["overallRecommendation", "farmerSummary"]:
                sec = exp.get(sec_key, {})
                print(f"  [{sec.get('title', sec_key)}]: {sec.get('text')}")

if __name__ == "__main__":
    test_api()
