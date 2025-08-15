from flask import Flask, render_template, request
import requests
from datetime import datetime

app = Flask(__name__)

API_KEY = "1f73abe1c0704ba7f3c758e1802c90ab"

def format_time(ts, tz_off):
    return datetime.utcfromtimestamp(ts + tz_off).strftime("%I:%M %p")

def parse_latlon(text: str):
    try:
        lat_str, lon_str = [p.strip() for p in text.split(",")]
        return float(lat_str), float(lon_str)
    except Exception:
        return None

def geocode(place: str):
    """Try lat,lon text first; else OWM direct geocoding."""
    latlon = parse_latlon(place) if "," in place else None
    if latlon:
        return latlon[0], latlon[1], f"{latlon[0]},{latlon[1]}", ""

    url = f"http://api.openweathermap.org/geo/1.0/direct?q={place}&limit=1&appid={API_KEY}"
    r = requests.get(url, timeout=10).json()
    if r:
        item = r[0]
        name = ", ".join([x for x in [item.get("name"), item.get("state"), item.get("country")] if x])
        return item["lat"], item["lon"], name, item.get("country", "")
    return None, None, None, None

@app.route("/", methods=["GET", "POST"])
def weather():
    weather_data, forecast_data, aqi_data = None, None, None
    error = None
    bg_image = "default.png"  # <-- ALWAYS use default background

    if request.method == "POST":
        lat = request.form.get("lat")
        lon = request.form.get("lon")
        place = request.form.get("city", "").strip()

        if lat and lon:
            try:
                lat, lon = float(lat), float(lon)
                display_name = "Your Location"
            except ValueError:
                lat = lon = None
        if not (lat and lon):
            lat, lon, display_name, _ = geocode(place)

        if not (lat and lon):
            error = "Location not found. Tip: paste coordinates like '16.6152,80.8393'."
            return render_template("weather.html", weather=None, forecast=None, aqi=None, error=error, bg_image=bg_image)

        # Current weather
        wurl = f"http://api.openweathermap.org/data/2.5/weather?lat={lat}&lon={lon}&appid={API_KEY}&units=metric"
        wres = requests.get(wurl, timeout=10).json()

        if wres.get("cod") != 200:
            error = wres.get("message", "Error fetching data.")
        else:
            tz = wres["timezone"]
            weather_data = {
                "city": display_name or f"{wres['name']}, {wres['sys'].get('country','')}",
                "temp": wres["main"]["temp"],
                "feels_like": wres["main"]["feels_like"],
                "humidity": wres["main"]["humidity"],
                "pressure": wres["main"]["pressure"],
                "clouds": wres["clouds"]["all"],
                "wind_speed": wres["wind"]["speed"],
                "wind_deg": wres["wind"]["deg"],
                "description": wres["weather"][0]["description"].title(),
                "icon": wres["weather"][0]["icon"],
                "sunrise": format_time(wres["sys"]["sunrise"], tz),
                "sunset": format_time(wres["sys"]["sunset"], tz),
            }

            # Forecast next 24h (3h steps)
            furl = f"http://api.openweathermap.org/data/2.5/forecast?lat={lat}&lon={lon}&appid={API_KEY}&units=metric"
            fres = requests.get(furl, timeout=10).json()
            forecast_data = [
                {
                    "time": format_time(f["dt"], tz),
                    "temp": f["main"]["temp"],
                    "icon": f["weather"][0]["icon"],
                    "desc": f["weather"][0]["description"].title()
                }
                for f in fres.get("list", [])[:8]
            ]

            # Air quality
            aurl = f"http://api.openweathermap.org/data/2.5/air_pollution?lat={lat}&lon={lon}&appid={API_KEY}"
            ares = requests.get(aurl, timeout=10).json()
            if "list" in ares:
                aqi_value = ares["list"][0]["main"]["aqi"]
                aqi_text = {1: "Good", 2: "Fair", 3: "Moderate", 4: "Poor", 5: "Very Poor"}
                aqi_data = {
                    "value": aqi_value,
                    "desc": aqi_text.get(aqi_value, "Unknown"),
                    "pm2_5": ares["list"][0]["components"]["pm2_5"],
                    "pm10": ares["list"][0]["components"]["pm10"]
                }

    return render_template(
        "weather.html",
        weather=weather_data, forecast=forecast_data, aqi=aqi_data,
        error=error, bg_image=bg_image
    )

if __name__ == "__main__":
    app.run(debug=True)
