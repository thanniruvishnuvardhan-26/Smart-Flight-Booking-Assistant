# KMIT SDC-I Final Project Review Submission Pack
**Project:** Smart Flight Booking Assistant (`AeroMetrics`) — Airfare Price Estimation & Fare Pattern Analysis  
**Tech Stack:** Python, FastAPI, Scikit-Learn (Random Forest V2), MySQL / SQLite, HTML5, CSS3, Vanilla JS, Chart.js  

---

## 1. Relational Database Schema DDL & ER Summary (Chapter 4 — System Design)

### Entity-Relationship Summary
- `search_activity` (1) ──< `prediction_history` (N) via `search_id` (`ON DELETE SET NULL`)
- `prediction_history` (1) ──< `user_feedback` (N) via `prediction_id` (`ON DELETE CASCADE`)
- `fare_watchlists`: Independent normalized table storing Traveller & Travel Agent target-fare alerts with `CHECK` constraints (`stops IN (0, 1, 2)`, `role_type IN ('Traveller', 'Travel Agent')`, `status IN ('ACTIVE', 'TARGET_REACHED', 'ARCHIVED')`).

### SQL DDL (MySQL / SQLite Dual-Compatible)
```sql
CREATE TABLE IF NOT EXISTS search_activity (
    search_id INT AUTO_INCREMENT PRIMARY KEY,
    source_city VARCHAR(50) NOT NULL,
    destination_city VARCHAR(50) NOT NULL,
    days_left INT NOT NULL,
    search_mode VARCHAR(20) NOT NULL,
    combinations_found INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS prediction_history (
    prediction_id INT AUTO_INCREMENT PRIMARY KEY,
    search_id INT NULL,
    source_city VARCHAR(50) NOT NULL,
    destination_city VARCHAR(50) NOT NULL,
    days_left INT NOT NULL,
    airline VARCHAR(50) NOT NULL,
    flight_class VARCHAR(20) NOT NULL,
    stops INT NOT NULL CHECK (stops IN (0, 1, 2)),
    departure_time VARCHAR(30) NOT NULL,
    duration DECIMAL(5,2) NOT NULL,
    arrival_time VARCHAR(30) NOT NULL,
    predicted_price DECIMAL(10,2) NOT NULL,
    lower_price DECIMAL(10,2) NOT NULL,
    upper_price DECIMAL(10,2) NOT NULL,
    prediction_mode VARCHAR(20) NOT NULL,
    selected_option VARCHAR(100) NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (search_id) REFERENCES search_activity(search_id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS user_feedback (
    feedback_id INT AUTO_INCREMENT PRIMARY KEY,
    prediction_id INT NULL,
    feedback_rating VARCHAR(20) NOT NULL,
    feedback_comments TEXT NULL,
    admin_status VARCHAR(20) NOT NULL DEFAULT 'PENDING',
    admin_note TEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (prediction_id) REFERENCES prediction_history(prediction_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS fare_watchlists (
    watchlist_id INT AUTO_INCREMENT PRIMARY KEY,
    traveler_name VARCHAR(80) NOT NULL DEFAULT 'Guest Traveler',
    role_type VARCHAR(20) NOT NULL DEFAULT 'Traveller',
    source_city VARCHAR(50) NOT NULL,
    destination_city VARCHAR(50) NOT NULL,
    travel_date VARCHAR(20) NOT NULL,
    airline VARCHAR(50) NOT NULL,
    flight_class VARCHAR(20) NOT NULL,
    stops INT NOT NULL CHECK (stops IN (0, 1, 2)),
    departure_time VARCHAR(30) NOT NULL,
    initial_predicted_price DECIMAL(10,2) NOT NULL,
    target_price DECIMAL(10,2) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE',
    notes TEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

## 2. Mermaid.js UML Diagrams (Ready to Render for DOC & PPT)

### 2.1 System Architecture Diagram
```mermaid
flowchart LR
    UI["Frontend SPA (HTML5 / JS / Chart.js)"] -->|REST JSON| API["FastAPI Backend (main.py)"]
    API --> ML["Random Forest V2 Pipeline (.pkl)"]
    API --> LOOKUP["Hierarchical Duration & Route Catalog (.json)"]
    API --> DB["DatabaseManager (db.py)"]
    DB -->|Primary| MYSQL[("MySQL Server")]
    DB -->|Fallback| SQLITE[("SQLite Local DB")]
```

### 2.2 Use Case Diagram
```mermaid
flowchart LR
    T["Traveller"] --> UC1["Smart & Advanced Prediction"]
    T --> UC2["Flexible +/-2d Date Matrix & Explainability"]
    T --> UC3["Save & Track Fare Watchlist"]
    TA["Travel Agent"] --> UC1
    TA --> UC3
    TA --> UC4["Copy Client Fare Summary"]
    AA["Airline Analyst"] --> UC5["Fare Insights & 50-Day Trends"]
    AD["Project Admin"] --> UC6["Admin Telemetry & Feedback Moderation"]
```

### 2.3 Sequence Diagram (Smart Prediction + Watchlist)
```mermaid
sequenceDiagram
    participant U as User (Browser)
    participant F as Frontend (script.js)
    participant B as FastAPI (main.py)
    participant M as RF Model V2
    participant D as Database (db.py)
    U->>F: Select Origin, Dest, Travel Date
    F->>B: POST /smart-prediction
    B->>B: Compute days_left & validate (1-50d)
    B->>D: record_search()
    B->>M: model.predict(batch_df)
    M-->>B: Predicted Fares
    B-->>F: Sorted Options (8-item progressive UI)
    U->>F: Click "Save to Fare Watchlist"
    F->>B: POST /watchlist
    B->>D: create_watchlist_item()
    D-->>B: watchlist_id
    B-->>F: 200 OK (Saved)
```

### 2.4 State Chart Diagram (Watchlist Alert Lifecycle)
```mermaid
stateDiagram-v2
    [*] --> ACTIVE : POST /watchlist (initial > target)
    [*] --> TARGET_REACHED : POST /watchlist (initial <= target)
    ACTIVE --> TARGET_REACHED : GET /watchlist (live_fare <= target_price)
    ACTIVE --> ARCHIVED : PUT /watchlist/{id}
    TARGET_REACHED --> ARCHIVED : PUT /watchlist/{id}
    ACTIVE --> [*] : DELETE /watchlist/{id}
    TARGET_REACHED --> [*] : DELETE /watchlist/{id}
```

### 2.5 Deployment Diagram
```mermaid
flowchart TD
    Client["User Browser"] -->|HTTPS| Render["Render Cloud (uvicorn backend.main:app)"]
    Client -->|Local HTTP :5500| LocalFE["serve.py (Port 5500)"]
    LocalFE -->|REST :8000| LocalBE["Uvicorn FastAPI (Port 8000)"]
    LocalBE --> DB[("MySQL / SQLite")]
    Render --> DB
```

---

## 3. Software Testing Table (Chapter 6 — 15/15 Passed)

| Test Case ID | Module | Input | Expected Output | Actual Output | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **TC-01** | Health & Model | `GET /health` | `200 OK`, `model_loaded: true`, `v2` | `200 OK`, `model_loaded: true`, `v2` | **PASS** |
| **TC-02** | Smart Prediction | `DEL -> BOM`, `+15 days` | `200 OK`, valid options, stops in `{0,1,2}` | `200 OK`, 187 options, stops in `{0,1,2}` | **PASS** |
| **TC-03** | Date Validation | `DEL -> BOM`, `-2 days` (past) | `400 Bad Request` | `400 Bad Request` | **PASS** |
| **TC-04** | Window Validation | `DEL -> BOM`, `+55 days` (>50d) | `400 Bad Request` | `400 Bad Request` | **PASS** |
| **TC-05** | Route Validation | `DEL -> DEL` (same city) | `400 Bad Request` | `400 Bad Request` | **PASS** |
| **TC-06** | Predict & Explain | `Vistara, DEL->BOM, Economy, 15d` | `200 OK` + 4 feature drivers | `200 OK` + 4 feature drivers | **PASS** |
| **TC-07** | Booking Advisor | `POST /book-now-or-wait` | `200 OK` with `action` | `200 OK` with `action` | **PASS** |
| **TC-08** | 50-Day Trend | `POST /booking-trend` | `200 OK`, 50-point curve + `cheapest_days_left` | `200 OK`, 50 points + `cheapest_days_left` | **PASS** |
| **TC-09** | Alternatives | `POST /cheaper-alternatives` | `200 OK` with `original_price` | `200 OK` with `original_price` | **PASS** |
| **TC-10** | Flexible Dates | `POST /flexible-dates` (`+/-2d`) | `200 OK`, 5-day fare matrix | `200 OK`, 5-day fare matrix | **PASS** |
| **TC-11** | Watchlist CREATE | `POST /watchlist` | `200 OK`, `watchlist_id` returned | `200 OK`, `watchlist_id` returned | **PASS** |
| **TC-12** | Watchlist READ | `GET /watchlist?role_type=Travel Agent` | `200 OK`, live fare re-evaluated | `200 OK`, live fare re-evaluated | **PASS** |
| **TC-13** | Watchlist UPDATE | `PUT /watchlist/{id}` | `200 OK`, updated `target_price` & `status` | `200 OK`, updated `status=ARCHIVED` | **PASS** |
| **TC-14** | Watchlist DELETE | `DELETE /watchlist/{id}` + repeat | `200 OK`, then `404 Not Found` | `200 OK`, then `404 Not Found` | **PASS** |
| **TC-15** | Admin & Feedback | `POST /feedback`, `PATCH`, `DELETE`, `GET /admin/metrics` | `200 OK` across all 4 calls | `200 OK` across all 4 calls | **PASS** |

---

## 4. KMIT SDC-I 9-Slide PPT Content & 3-Minute Live Demo Script

### Slide-by-Slide Content
1. **Title:** AeroMetrics — Smart Flight Booking Assistant (Airfare Price Estimation & Fare Pattern Analysis).
2. **Contents:** Introduction, Requirements, System Design, Development & ML Pipeline, Project Outcome, Conclusion.
3. **Introduction:** Solves domestic airfare volatility using 300,153 historical flight records and a Random Forest V2 pipeline (`R² = 98.43%`, `MAE = ₹1,293.06`).
4. **Requirement:** 4 Stakeholder roles (Traveller, Travel Agent, Airline Analyst, Project Admin), Smart 3-input search, Advanced mode, Full CRUD Watchlist, Admin Telemetry, Zero-Login academic access.
5. **Design:** 3-tier architecture (SPA Frontend → FastAPI → RF V2 + MySQL/SQLite), 4 normalized tables with Foreign Keys & CHECK constraints.
6. **Development:** Vectorized batch prediction, 4-level hierarchical duration lookup, Explainable AI fare drivers (`/explain-fare`), Flexible ±2d date matrix (`/flexible-dates`), 8-item progressive pagination.
7. **Project Outcome:** 15/15 automated tests passing, live Render & local deployment, interactive Chart.js analytics, full CRUD Watchlist & Feedback moderation.
8. **Conclusion:** Successfully transforms raw ML predictions into an end-to-end decision-support platform for multiple aviation stakeholders.
9. **Thank You:** Q&A + Live Demo.

### 3-Minute Live Demo Script
1. **0:00–0:45 (Smart Prediction + Innovation):** Open `Price Predictor`, pick `Delhi -> Mumbai` and a `Travel Date`, click `Find Available Flight Options`. Point out the **Flexible ±2 Days Fare Matrix**, **8-item progressive loading**, **Departure Time filter**, and **downloaded airline logos**.
2. **0:45–1:30 (Explainability + Stakeholder Workflow):** Click any flight card to show **"Why This Price?"** feature drivers, **Book-Now-or-Wait** advice, and click **"📋 Copy Fare Summary (Travel Agents)"**. Switch the topbar **Active Role** pill.
3. **1:30–2:30 (Full CRUD Watchlist):** Click **"🔔 Save to Fare Watchlist"**, save a target alert (`POST`), open **Fare Watchlist** (`GET` with live model re-evaluation), click **Edit** (`PUT`), and **Delete** (`DELETE`).
4. **2:30–3:00 (Admin Dashboard & Testing):** Open **Admin Dashboard** (`#admin`) to show live MySQL/SQLite KPIs, Chart.js graphs, and **Feedback Moderation** (`PATCH` Resolve / `DELETE`). Mention `12/12` automated tests (`TC-01..TC-15`) passing.
