SYNAPSE HYDRO - DAP + LED FINAL VERSION

Open this folder directly in VS Code.

Main changes:
- Growth Stage removed completely from recommendation logic.
- DAP is calculated automatically from PLANTING_DATE.
- Fuzzy Logic uses pH, TDS, inside climate, water temperature, water level and DAP.
- Isolation Forest is preserved as anomaly detector with the same trained feature contract.
- Pumps stay ON 24h.
- Fans stay ON 24h.
- LED is the only controllable actuator:
  AUTO: ON 06:00, OFF 22:00
  Manual: ON / OFF from dashboard
- Dashboard shows current date/time, planting date, DAP, all sensors, IF status, fuzzy recommendation, LED status/mode.

Before running locally:
1. Set planting date in hydromon/config.py:
   PLANTING_DATE = "YYYY-MM-DD"

2. Install dependencies:
   python -m pip install -r requirements.txt

3. Apply database migration:
   python -m flask --app app.py db upgrade

4. Run Flask:
   python -m flask --app app.py run

Render:
- Build command:
  pip install -r requirements.txt

- Start command:
  gunicorn wsgi:app

- Environment variables:
  PLANTING_DATE=YYYY-MM-DD
  SECRET_KEY=your_secret

ESP32:
- Final firmware:
  arduino/testweeb2_DAP_LED_FINAL.ino

- Update WiFi and Flask URL before upload:
  ssid
  password
  flaskServerUrl

Important:
- Do not add the new sensors directly to the Isolation Forest unless the model is retrained.
- The new sensors are used by fuzzy logic, safety rules, dashboard and storage.
