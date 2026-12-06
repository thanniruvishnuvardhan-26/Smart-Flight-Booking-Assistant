"""
Database Management Module for Smart Flight Booking Assistant
Uses MySQL (pymysql) directly with automatic database creation,
foreign keys, CHECK constraints, and full CRUD operations.
Never requires user authentication or logins.
"""

import os
from pathlib import Path
from decimal import Decimal
from datetime import datetime, date
from typing import Optional, List, Dict, Any

from dotenv import load_dotenv
import pymysql
import pymysql.cursors

# Load .env from project root before reading MYSQL_* variables
ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(dotenv_path=ENV_PATH)

DB_HOST = os.getenv("MYSQL_HOST", "localhost")
DB_PORT = int(os.getenv("MYSQL_PORT", 3306))
DB_USER = os.getenv("MYSQL_USER", "root")
DB_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
DB_NAME = os.getenv("MYSQL_DATABASE", "flight_booking_assistant")


def _serialize_row(row: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Convert MySQL Decimal and datetime/date types to JSON-safe float/str."""
    if row is None:
        return None
    out: Dict[str, Any] = {}
    for k, v in dict(row).items():
        if isinstance(v, Decimal):
            out[k] = float(v)
        elif isinstance(v, (datetime, date)):
            out[k] = str(v)
        else:
            out[k] = v
    return out


class DatabaseManager:
    def __init__(self):
        self.use_mysql = True
        self.tables_ready = False
        self.last_error: Optional[str] = None
        try:
            self.ensure_database()
            self.ensure_tables()
            self.tables_ready = True
            print(f"[*] Successfully connected to MySQL database: {DB_NAME} on {DB_HOST}:{DB_PORT}")
        except Exception as e:
            self.last_error = (
                f"MySQL connection failed for {DB_USER}@{DB_HOST}:{DB_PORT}/{DB_NAME}: {e}. "
                "Ensure MySQL Server is running and .env credentials (MYSQL_PASSWORD) are set."
            )
            print(f"[ERROR] {self.last_error}")

    def ensure_database(self):
        """Connect to MySQL server and create database if it does not exist."""
        conn = pymysql.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=True,
            connect_timeout=3,
        )
        cursor = conn.cursor()
        cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
        )
        cursor.close()
        conn.close()

    def get_connection(self):
        """Retrieve active MySQL database connection (auto-initializing DB/tables if needed)."""
        try:
            if not self.tables_ready:
                self.ensure_database()
                self.ensure_tables()
                self.tables_ready = True
            return pymysql.connect(
                host=DB_HOST,
                port=DB_PORT,
                user=DB_USER,
                password=DB_PASSWORD,
                database=DB_NAME,
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=True,
                connect_timeout=3,
            )
        except Exception as e:
            raise RuntimeError(
                f"MySQL connection error ({DB_USER}@{DB_HOST}:{DB_PORT}/{DB_NAME}): {e}. "
                "Please start MySQL Server and verify your .env credentials."
            ) from e

    def ensure_tables(self):
        """Create normalized MySQL database tables if they do not exist."""
        conn = pymysql.connect(
            host=DB_HOST,
            port=DB_PORT,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=True,
            connect_timeout=3,
        )
        cursor = conn.cursor()

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS search_activity (
            search_id INT AUTO_INCREMENT PRIMARY KEY,
            source_city VARCHAR(50) NOT NULL,
            destination_city VARCHAR(50) NOT NULL,
            days_left INT NOT NULL,
            search_mode VARCHAR(20) NOT NULL,
            combinations_found INT DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_route (source_city, destination_city),
            INDEX idx_created (created_at)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """)

        cursor.execute("""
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
            INDEX idx_pred_route (source_city, destination_city),
            INDEX idx_pred_airline (airline),
            INDEX idx_pred_created (created_at),
            CONSTRAINT fk_pred_search FOREIGN KEY (search_id)
                REFERENCES search_activity(search_id) ON DELETE SET NULL
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_feedback (
            feedback_id INT AUTO_INCREMENT PRIMARY KEY,
            prediction_id INT NULL,
            feedback_rating VARCHAR(20) NOT NULL,
            feedback_comments TEXT NULL,
            admin_status VARCHAR(20) NOT NULL DEFAULT 'PENDING',
            admin_note TEXT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_fb_rating (feedback_rating),
            CONSTRAINT fk_fb_pred FOREIGN KEY (prediction_id)
                REFERENCES prediction_history(prediction_id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """)

        cursor.execute("""
        CREATE TABLE IF NOT EXISTS fare_watchlists (
            watchlist_id INT AUTO_INCREMENT PRIMARY KEY,
            traveler_name VARCHAR(80) NOT NULL DEFAULT 'Guest Traveler',
            role_type VARCHAR(20) NOT NULL DEFAULT 'Traveller' CHECK (role_type IN ('Traveller', 'Travel Agent')),
            source_city VARCHAR(50) NOT NULL,
            destination_city VARCHAR(50) NOT NULL,
            travel_date VARCHAR(20) NOT NULL,
            airline VARCHAR(50) NOT NULL,
            flight_class VARCHAR(20) NOT NULL,
            stops INT NOT NULL CHECK (stops IN (0, 1, 2)),
            departure_time VARCHAR(30) NOT NULL,
            initial_predicted_price DECIMAL(10,2) NOT NULL,
            target_price DECIMAL(10,2) NOT NULL,
            status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'TARGET_REACHED', 'ARCHIVED')),
            notes TEXT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            INDEX idx_wl_route (source_city, destination_city),
            INDEX idx_wl_status (status)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """)

        cursor.close()
        conn.close()

    # ------------------------------------------------------------------
    # SEARCH & PREDICTION LOGGING
    # ------------------------------------------------------------------
    def record_search(self, source_city: str, destination_city: str, days_left: int, search_mode: str, combinations_found: int = 0) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        sql = """
        INSERT INTO search_activity (source_city, destination_city, days_left, search_mode, combinations_found)
        VALUES (%s, %s, %s, %s, %s)
        """
        cursor.execute(sql, (source_city, destination_city, days_left, search_mode, combinations_found))
        search_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return search_id

    def record_prediction(self, data: Dict[str, Any]) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        params = (
            data.get("search_id"),
            data.get("source_city"),
            data.get("destination_city"),
            data.get("days_left"),
            data.get("airline"),
            data.get("flight_class"),
            data.get("stops"),
            data.get("departure_time"),
            data.get("duration"),
            data.get("arrival_time"),
            data.get("predicted_price"),
            data.get("lower_price"),
            data.get("upper_price"),
            data.get("prediction_mode", "Advanced"),
            data.get("selected_option"),
        )
        sql = """
        INSERT INTO prediction_history (
            search_id, source_city, destination_city, days_left, airline,
            flight_class, stops, departure_time, duration, arrival_time,
            predicted_price, lower_price, upper_price, prediction_mode, selected_option
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        cursor.execute(sql, params)
        pred_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return pred_id

    # ------------------------------------------------------------------
    # USER FEEDBACK CRUD (CREATE, READ, UPDATE, DELETE)
    # ------------------------------------------------------------------
    def record_feedback(self, rating: str, comments: Optional[str] = None, prediction_id: Optional[int] = None) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        sql = "INSERT INTO user_feedback (prediction_id, feedback_rating, feedback_comments) VALUES (%s, %s, %s)"
        cursor.execute(sql, (prediction_id, rating, comments))
        fb_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return fb_id

    def update_feedback_admin(self, feedback_id: int, admin_status: str, admin_note: Optional[str] = None) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM user_feedback WHERE feedback_id = %s", (feedback_id,))
        existing = cursor.fetchone()
        if not existing:
            cursor.close()
            conn.close()
            return None

        cursor.execute(
            "UPDATE user_feedback SET admin_status = %s, admin_note = %s WHERE feedback_id = %s",
            (admin_status, admin_note, feedback_id),
        )
        cursor.execute("SELECT * FROM user_feedback WHERE feedback_id = %s", (feedback_id,))
        updated = _serialize_row(cursor.fetchone())
        cursor.close()
        conn.close()
        return updated

    def delete_feedback(self, feedback_id: int) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM user_feedback WHERE feedback_id = %s", (feedback_id,))
        deleted = cursor.rowcount > 0
        cursor.close()
        conn.close()
        return deleted

    # ------------------------------------------------------------------
    # FARE WATCHLIST FULL CRUD (CREATE, READ, UPDATE, DELETE)
    # ------------------------------------------------------------------
    def create_watchlist_item(self, data: Dict[str, Any]) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        params = (
            data.get("traveler_name") or "Guest Traveler",
            data.get("role_type") or "Traveller",
            data["source_city"],
            data["destination_city"],
            data["travel_date"],
            data["airline"],
            data["flight_class"],
            int(data["stops"]),
            data["departure_time"],
            float(data["initial_predicted_price"]),
            float(data["target_price"]),
            data.get("status", "ACTIVE"),
            data.get("notes"),
        )
        sql = """
        INSERT INTO fare_watchlists (
            traveler_name, role_type, source_city, destination_city, travel_date,
            airline, flight_class, stops, departure_time,
            initial_predicted_price, target_price, status, notes
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        cursor.execute(sql, params)
        wl_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return wl_id

    def get_watchlist_items(self, role_type: Optional[str] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        clauses = []
        params: List[Any] = []
        if role_type:
            clauses.append("role_type = %s")
            params.append(role_type)
        if status:
            clauses.append("status = %s")
            params.append(status)
        where_sql = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        cursor.execute(f"SELECT * FROM fare_watchlists{where_sql} ORDER BY watchlist_id DESC", tuple(params))
        rows = [_serialize_row(r) for r in cursor.fetchall()]
        cursor.close()
        conn.close()
        return rows

    def get_watchlist_item(self, watchlist_id: int) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM fare_watchlists WHERE watchlist_id = %s", (watchlist_id,))
        row = cursor.fetchone()
        cursor.close()
        conn.close()
        return _serialize_row(row)

    def update_watchlist_item(
        self,
        watchlist_id: int,
        target_price: Optional[float] = None,
        status: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM fare_watchlists WHERE watchlist_id = %s", (watchlist_id,))
        existing = cursor.fetchone()
        if not existing:
            cursor.close()
            conn.close()
            return None

        new_target = float(target_price) if target_price is not None else float(existing["target_price"])
        new_status = status if status is not None else existing["status"]
        new_notes = notes if notes is not None else existing.get("notes")

        cursor.execute(
            """
            UPDATE fare_watchlists
            SET target_price = %s, status = %s, notes = %s, updated_at = CURRENT_TIMESTAMP
            WHERE watchlist_id = %s
            """,
            (new_target, new_status, new_notes, watchlist_id),
        )
        cursor.execute("SELECT * FROM fare_watchlists WHERE watchlist_id = %s", (watchlist_id,))
        updated = _serialize_row(cursor.fetchone())
        cursor.close()
        conn.close()
        return updated

    def delete_watchlist_item(self, watchlist_id: int) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM fare_watchlists WHERE watchlist_id = %s", (watchlist_id,))
        deleted = cursor.rowcount > 0
        cursor.close()
        conn.close()
        return deleted

    # ------------------------------------------------------------------
    # ADMIN TELEMETRY METRICS
    # ------------------------------------------------------------------
    def get_admin_metrics(self) -> Dict[str, Any]:
        """Aggregate actual MySQL database records for administrator dashboard."""
        metrics: Dict[str, Any] = {
            "database_type": "MySQL",
            "total_searches": 0,
            "total_predictions": 0,
            "smart_searches": 0,
            "advanced_searches": 0,
            "total_watchlist_items": 0,
            "target_reached_count": 0,
            "top_sources": [],
            "top_destinations": [],
            "popular_routes": [],
            "popular_airlines": [],
            "stops_distribution": {"0": 0, "1": 0, "2": 0},
            "feedback_summary": {"helpful": 0, "unhelpful": 0, "total": 0},
            "recent_activity": [],
            "recent_feedback": [],
        }

        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) as count FROM search_activity")
        metrics["total_searches"] = int(cursor.fetchone()["count"])

        cursor.execute("SELECT search_mode, COUNT(*) as count FROM search_activity GROUP BY search_mode")
        for r in cursor.fetchall():
            if str(r["search_mode"]).lower() == "smart":
                metrics["smart_searches"] = int(r["count"])
            else:
                metrics["advanced_searches"] = int(r["count"])

        cursor.execute("SELECT COUNT(*) as count FROM prediction_history")
        metrics["total_predictions"] = int(cursor.fetchone()["count"])

        cursor.execute("SELECT COUNT(*) as count FROM fare_watchlists")
        metrics["total_watchlist_items"] = int(cursor.fetchone()["count"])

        cursor.execute("SELECT COUNT(*) as count FROM fare_watchlists WHERE status = 'TARGET_REACHED'")
        metrics["target_reached_count"] = int(cursor.fetchone()["count"])

        cursor.execute("SELECT source_city, COUNT(*) as count FROM search_activity GROUP BY source_city ORDER BY count DESC LIMIT 5")
        metrics["top_sources"] = [{"city": r["source_city"], "count": int(r["count"])} for r in cursor.fetchall()]

        cursor.execute("SELECT destination_city, COUNT(*) as count FROM search_activity GROUP BY destination_city ORDER BY count DESC LIMIT 5")
        metrics["top_destinations"] = [{"city": r["destination_city"], "count": int(r["count"])} for r in cursor.fetchall()]

        cursor.execute("SELECT source_city, destination_city, COUNT(*) as count FROM search_activity GROUP BY source_city, destination_city ORDER BY count DESC LIMIT 6")
        metrics["popular_routes"] = [
            {"route": f"{r['source_city']} → {r['destination_city']}", "count": int(r["count"])}
            for r in cursor.fetchall()
        ]

        cursor.execute("SELECT airline, COUNT(*) as count FROM prediction_history GROUP BY airline ORDER BY count DESC LIMIT 6")
        metrics["popular_airlines"] = [{"airline": r["airline"], "count": int(r["count"])} for r in cursor.fetchall()]

        cursor.execute("SELECT stops, COUNT(*) as count FROM prediction_history GROUP BY stops")
        for r in cursor.fetchall():
            st = str(r["stops"])
            if st in metrics["stops_distribution"]:
                metrics["stops_distribution"][st] = int(r["count"])

        cursor.execute("SELECT feedback_rating, COUNT(*) as count FROM user_feedback GROUP BY feedback_rating")
        fb_total = 0
        for r in cursor.fetchall():
            rating = str(r["feedback_rating"]).lower()
            cnt = int(r["count"])
            fb_total += cnt
            if rating in ("yes", "helpful", "good"):
                metrics["feedback_summary"]["helpful"] += cnt
            else:
                metrics["feedback_summary"]["unhelpful"] += cnt
        metrics["feedback_summary"]["total"] = fb_total

        cursor.execute("""
        SELECT p.created_at, p.source_city, p.destination_city, p.days_left, p.prediction_mode, p.airline, p.predicted_price
        FROM prediction_history p
        ORDER BY p.prediction_id DESC LIMIT 10
        """)
        for r in cursor.fetchall():
            metrics["recent_activity"].append({
                "timestamp": str(r["created_at"]),
                "source": r["source_city"],
                "destination": r["destination_city"],
                "days_left": int(r["days_left"]),
                "mode": r["prediction_mode"],
                "airline": r["airline"],
                "price": float(r["predicted_price"]),
            })

        cursor.execute("""
        SELECT feedback_id, prediction_id, feedback_rating, feedback_comments, admin_status, admin_note, created_at
        FROM user_feedback
        ORDER BY feedback_id DESC LIMIT 15
        """)
        for r in cursor.fetchall():
            metrics["recent_feedback"].append(_serialize_row(r))

        cursor.close()
        conn.close()
        return metrics


# Singleton database manager instance
db_manager = DatabaseManager()
