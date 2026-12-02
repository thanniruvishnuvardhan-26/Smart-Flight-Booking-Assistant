# PROJECT CHANGELOG — SMART FLIGHT BOOKING ASSISTANT

## Version 2.3.0 — December 2, 2026
**Major Milestone: Stakeholders Representation, Date-Based Smart Prediction, Time Slot Icons & Airline Aircraft Photos**

### 1. Travel Agents & Airline Industry / Airline Analysts Stakeholders
- Added a dedicated **Project Stakeholders & Role Mapping** section inside `frontend/index.html` (`#page-about`, **About & Methodology**), clearly separating **Application Users** from **Academic & Development Stakeholders** with zero login/authentication.
- **Travel Agents Card:** Highlights itinerary comparison, cheaper alternative discovery, and includes a one-click **"📋 Copy Fare Summary (Travel Agents)"** action in Smart Prediction (`copyFareComparisonSummary()`) that formats actual top prediction results for customers.
- **Airline Industry / Airline Analysts Card:** Links directly to **Fare Insights** (`#insights`) and **Booking Trends** (`#trends`) for analyzing Economy vs. Business spreads, route pricing, and stop penalties.

### 2. Travel Date Picker for Smart Prediction
- Replaced manual `Days Left` input in Smart Prediction (`#smart_travel_date`) with a native calendar date picker.
- Added shared local-date calculation (`calculateDaysLeftFromDate()`) in `frontend/script.js` reused across both Smart and Advanced Prediction.
- Updated `SmartSearchRequest` and `/smart-prediction` in `backend/main.py` to authoritatively compute `days_left = (travel_date - today).days`, validating past dates (`HTTP 400`), dates beyond 50 days (`HTTP 400`), and mapping same-day departures (`0` days) to the minimum 1-day model window.

### 3. Departure & Arrival Slot Visual Icons
- Applied consistent visual symbols across Advanced Prediction dropdowns, Smart Prediction result cards, and Flight Inspection details:
  - `🌅 Early Morning (04:00–08:00)`
  - `☀️ Morning (08:00–12:00)`
  - `🌤️ Afternoon (12:00–16:00)`
  - `🌇 Evening (16:00–20:00)`
  - `🌙 Night (20:00–00:00)`
  - `🌃 Late Night (00:00–04:00)`

### 4. Airline-Specific Aircraft Photos
- Generated and stored local aircraft assets in `frontend/assets/airlines/`:
  - `air_india.jpg`, `indigo.jpg`, `spicejet.jpg`, `airasia.jpg`, `go_first.jpg`, `vistara.jpg`, and `generic_aircraft.jpg` fallback.
- Mapped each supported airline to its corresponding aircraft photograph in Smart Prediction result cards (`AIRLINE_IMAGES` + `onerror` fallback).

### 5. `run.bat` Preservation
- Verified `run.bat` remains **100% untouched**.

---

## Version 2.2.0 — November 27, 2026
**Major Milestone: Smart Prediction, Advanced Mode, Duration Hierarchy, MySQL Integration & Administrator Dashboard**

### 1. Dual Prediction Modes
- **Mode 1: Smart Prediction (Default):**
  - Requires only 3 inputs: Source City, Destination City, and Days Left.
  - Generates price predictions across all authentic operating flight combinations from `route_combinations.json` using high-performance batch vectorization.
  - Implements interactive client-side sorting (Lowest Price, Highest Price, Shortest Duration, Airline) and filtering (Airline, Cabin Class, Stops).
  - Enforces strict stops restriction: **0 stops (Non-stop), 1 stop, and 2 stops only**.
- **Mode 2: Advanced Prediction (Preserved):**
  - Preserved the manual form for users who wish to customize Carrier, Departure Slot, Stops, and Cabin Class.
  - Uses the same Random Forest model (`flight_price_rf_pipeline_v2.pkl`) and confidence range calculations.

### 2. Duration & Arrival Calculation Resolution
- Diagnosed that connecting 1-stop flights in the dataset include total elapsed travel time with layovers (hence 11–15 hours for certain routes).
- Implemented a 4-level hierarchical duration lookup in `duration_lookup.json` (`route_stops_airline` -> `route_stops` -> `route_pair` -> `overall_median`).
- Implemented arrival slot calculation with midnight crossing indicator (`crosses_midnight`).

### 3. MySQL Database Integration
- Implemented `backend/db.py` supporting MySQL (`pymysql`) with automatic SQLite fallback (`local_flight_assistant.db`).
- Created tables: `search_activity`, `prediction_history`, and `user_feedback`.
- Created `.env.example` template for credentials.
- Strictly enforced **zero login / registration** per academic project requirements.

### 4. Administrator Analytics Dashboard
- Created `#page-admin` in `index.html` with real-time KPI metrics, popular routes bar chart, airline selection distribution, stops breakdown, and feedback ratings.
- Added recent activity log table displaying the last 10 queries from the database.

### 5. `run.bat` Preservation
- **Strictly preserved `run.bat` without modifying a single line of code.**

---

## Version 2.1.0 — November 27, 2026
- Fixed unescaped parentheses in batch script syntax.
- Added startup logging to `logs/startup.log`.
- Added dual-runtime portability checks.
