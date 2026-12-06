"""AI Emergency Assistance & Resource Finder - Flask backend."""
import math
import os
import sqlite3
from datetime import datetime
from flask import Flask, Response, jsonify, render_template, request
import requests

import classifier

app = Flask(__name__)
DB = os.environ.get("DB_PATH", "emergency.db")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")
UA = {"User-Agent": "AI-Emergency-Finder/1.0 (college project)"}
OVERPASS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]

# category -> OpenStreetMap tag
TAGS = {
    "hospital": ("amenity", "hospital"),
    "police": ("amenity", "police"),
    "fire": ("amenity", "fire_station"),
    "pharmacy": ("amenity", "pharmacy"),
}


def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS logs(
            id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, text TEXT, category TEXT,
            severity TEXT, lat REAL, lon REAL, area TEXT)""")


def haversine(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/sw.js")
def sw():
    r = app.send_static_file("sw.js")
    r.headers["Service-Worker-Allowed"] = "/"
    return r


@app.post("/api/classify")
def api_classify():
    text = (request.get_json(silent=True) or {}).get("text", "")
    return jsonify(classifier.classify(text))


@app.get("/api/reverse")
def api_reverse():
    """Reverse geocoding using OpenStreetMap Nominatim."""
    lat, lon = request.args.get("lat"), request.args.get("lon")
    try:
        r = requests.get("https://nominatim.openstreetmap.org/reverse", headers=UA, timeout=10,
                         params={"lat": lat, "lon": lon, "format": "jsonv2", "zoom": 18})
        data = r.json()
        return jsonify({"address": data.get("display_name", "Address not found")})
    except Exception:
        return jsonify({"address": "Could not fetch address (check internet)"}), 502


@app.get("/api/nearby")
def api_nearby():
    """Real nearby services from OpenStreetMap (Overpass API), sorted by distance."""
    try:
        lat, lon = float(request.args["lat"]), float(request.args["lon"])
    except (KeyError, ValueError):
        return jsonify({"error": "lat and lon are required"}), 400
    category = request.args.get("category", "hospital")
    emergency_only = request.args.get("emergency") == "1"
    if category not in TAGS:
        return jsonify({"error": "unknown category"}), 400
    key, value = TAGS[category]
    extra = '["emergency"="yes"]' if (category == "hospital" and emergency_only) else ""

    for radius in (3000, 8000, 20000):  # widen the search if nothing is found
        q = f"""[out:json][timeout:25];
        (node["{key}"="{value}"]{extra}(around:{radius},{lat},{lon});
         way["{key}"="{value}"]{extra}(around:{radius},{lat},{lon}););
        out center 60;"""
        elements = None
        for url in OVERPASS:
            try:
                elements = requests.post(url, data={"data": q}, headers=UA, timeout=30).json().get("elements", [])
                break
            except Exception:
                continue
        if elements is None:
            return jsonify({"error": "Map service busy, try again"}), 502
        if elements:
            break

    results = []
    for e in elements:
        elat = e.get("lat") or (e.get("center") or {}).get("lat")
        elon = e.get("lon") or (e.get("center") or {}).get("lon")
        if elat is None:
            continue
        t = e.get("tags", {})
        results.append({
            "name": t.get("name") or t.get("name:en") or f"Unnamed {category}",
            "lat": elat, "lon": elon,
            "distance_km": round(haversine(lat, lon, elat, elon), 2),
            "phone": t.get("phone") or t.get("contact:phone") or "",
            "hours": t.get("opening_hours", ""),
            "emergency": t.get("emergency") == "yes",
        })
    results.sort(key=lambda x: x["distance_km"])
    return jsonify({"results": results[:15]})


@app.post("/api/log")
def api_log():
    d = request.get_json(silent=True) or {}
    with db() as con:
        con.execute("INSERT INTO logs(ts,text,category,severity,lat,lon,area) VALUES(?,?,?,?,?,?,?)",
                    (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), d.get("text", "")[:300], d.get("category"),
                     d.get("severity"), d.get("lat"), d.get("lon"), (d.get("area") or "")[:200]))
    return jsonify({"ok": True})


@app.route("/admin")
def admin():
    auth = request.authorization
    if not auth or auth.password != ADMIN_PASSWORD:
        return Response("Login required", 401, {"WWW-Authenticate": 'Basic realm="Admin"'})
    with db() as con:
        counts = con.execute("SELECT category, COUNT(*) c FROM logs GROUP BY category").fetchall()
        recent = con.execute("SELECT * FROM logs ORDER BY id DESC LIMIT 20").fetchall()
    return render_template("admin.html", counts=counts, recent=recent, model=classifier.evaluate())


init_db()  # runs under gunicorn as well

if __name__ == "__main__":
    app.run(debug=True)
