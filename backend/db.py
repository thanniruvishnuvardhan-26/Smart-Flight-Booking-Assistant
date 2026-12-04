"""
Database Management Module for Smart Flight Booking Assistant
Supports MySQL relational persistence with automatic local SQLite fallback for resilient execution.
Enforces foreign keys, CHECK constraints, and full CRUD operations.
Never requires user authentication or logins.
"""

import os
import sqlite3
from pathlib import Path
from typing import Optional, List, Dict, Any

try:
    import pymysql
    import pymysql.cursors
    HAS_PYMYSQL = True
except ImportError:
    HAS_PYMYSQL = False

# Environment configuration
DB_HOST = os.getenv("MYSQL_HOST", "localhost")
DB_PORT = int(os.getenv("MYSQL_PORT", 3306))
DB_USER = os.getenv("MYSQL_USER", "root")
DB_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
DB_NAME = os.getenv("MYSQL_DATABASE", "flight_booking_assistant")

LOCAL_SQLITE_PATH = Path(__file__).resolve().parent / "local_flight_assistant.db"


class DatabaseManager:
    def __init__(self):
        self.use_mysql = False
        self.mysql_tested = False
        self._init_connection()

    def _init_connection(self):
        """Test MySQL connection or fallback gracefully to SQLite without crashing."""
        if HAS_PYMYSQL and os.getenv("MYSQL_DATABASE"):
            try:
                conn = pymysql.connect(
                    host=DB_HOST,
                    port=DB_PORT,
                    user=DB_USER,
                    password=DB_PASSWORD,
                    database=DB_NAME,
                    cursorclass=pymysql.cursors.DictCursor,
                    connect_timeout=2,
                )
                conn.close()
                self.use_mysql = True
                print(f"[*] Successfully connected to MySQL database: {DB_NAME} on {DB_HOST}:{DB_PORT}")
            except Exception as e:
                self.use_mysql = False
                print(f"[!] MySQL connection not active ({e}). Using resilient local database storage.")
        else:
            self.use_mysql = False

        self.ensure_tables()

    def get_connection(self):
        """Retrieve active database connection with foreign keys enabled."""
        if self.use_mysql:
            try:
                return pymysql.connect(
                    host=DB_HOST,
                    port=DB_PORT,
                    user=DB_USER,
                    password=DB_PASSWORD,
                    database=DB_NAME,
                    cursorclass=pymysql.cursors.DictCursor,
                    autocommit=True,
                )
            except Exception:
                pass

        conn = sqlite3.connect(LOCAL_SQLITE_PATH)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _row_to_dict(self, row: Any) -> Dict[str, Any]:
        if row is None:
            return {}
        return dict(row) if not isinstance(row, dict) else row

    def ensure_tables(self):
        """Create normalized database tables and run safe schema migrations."""
        conn = self.get_connection()
        cursor = conn.cursor()

        if self.use_mysql:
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
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_wl_route (source_city, destination_city),
                INDEX idx_wl_status (status)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
            """)
        else:
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS search_activity (
                search_id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_city TEXT NOT NULL,
                destination_city TEXT NOT NULL,
                days_left INTEGER NOT NULL,
                search_mode TEXT NOT NULL,
                combinations_found INTEGER DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            """)

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS prediction_history (
                prediction_id INTEGER PRIMARY KEY AUTOINCREMENT,
                search_id INTEGER NULL,
                source_city TEXT NOT NULL,
                destination_city TEXT NOT NULL,
                days_left INTEGER NOT NULL,
                airline TEXT NOT NULL,
                flight_class TEXT NOT NULL,
                stops INTEGER NOT NULL CHECK (stops IN (0, 1, 2)),
                departure_time TEXT NOT NULL,
                duration REAL NOT NULL,
                arrival_time TEXT NOT NULL,
                predicted_price REAL NOT NULL,
                lower_price REAL NOT NULL,
                upper_price REAL NOT NULL,
                prediction_mode TEXT NOT NULL,
                selected_option TEXT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (search_id) REFERENCES search_activity(search_id) ON DELETE SET NULL
            );
            """)

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_feedback (
                feedback_id INTEGER PRIMARY KEY AUTOINCREMENT,
                prediction_id INTEGER NULL,
                feedback_rating TEXT NOT NULL,
                feedback_comments TEXT NULL,
                admin_status TEXT NOT NULL DEFAULT 'PENDING',
                admin_note TEXT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (prediction_id) REFERENCES prediction_history(prediction_id) ON DELETE CASCADE
            );
            """)

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS fare_watchlists (
                watchlist_id INTEGER PRIMARY KEY AUTOINCREMENT,
                traveler_name TEXT NOT NULL DEFAULT 'Guest Traveler',
                role_type TEXT NOT NULL DEFAULT 'Traveller' CHECK (role_type IN ('Traveller', 'Travel Agent')),
                source_city TEXT NOT NULL,
                destination_city TEXT NOT NULL,
                travel_date TEXT NOT NULL,
                airline TEXT NOT NULL,
                flight_class TEXT NOT NULL,
                stops INTEGER NOT NULL CHECK (stops IN (0, 1, 2)),
                departure_time TEXT NOT NULL,
                initial_predicted_price REAL NOT NULL,
                target_price REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'TARGET_REACHED', 'ARCHIVED')),
                notes TEXT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            );
            """)

            # Safe migration for existing SQLite user_feedback tables missing admin_status / admin_note
            cursor.execute("PRAGMA table_info(user_feedback)")
            existing_cols = {row[1] for row in cursor.fetchall()}
            if "admin_status" not in existing_cols:
                cursor.execute("ALTER TABLE user_feedback ADD COLUMN admin_status TEXT NOT NULL DEFAULT 'PENDING'")
            if "admin_note" not in existing_cols:
                cursor.execute("ALTER TABLE user_feedback ADD COLUMN admin_note TEXT NULL")

            conn.commit()

        cursor.close()
        conn.close()

    # ------------------------------------------------------------------
    # SEARCH & PREDICTION LOGGING
    # ------------------------------------------------------------------
    def record_search(self, source_city: str, destination_city: str, days_left: int, search_mode: str, combinations_found: int = 0) -> int:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            ph = "%s" if self.use_mysql else "?"
            sql = f"""
            INSERT INTO search_activity (source_city, destination_city, days_left, search_mode, combinations_found)
            VALUES ({ph}, {ph}, {ph}, {ph}, {ph})
            """
            cursor.execute(sql, (source_city, destination_city, days_left, search_mode, combinations_found))
            if not self.use_mysql:
                conn.commit()
            search_id = cursor.lastrowid
            cursor.close()
            conn.close()
            return search_id
        except Exception as e:
            print(f"[ERROR] Failed to record search: {e}")
            return 0

    def record_prediction(self, data: Dict[str, Any]) -> int:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            ph = "%s" if self.use_mysql else "?"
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
            sql = f"""
            INSERT INTO prediction_history (
                search_id, source_city, destination_city, days_left, airline,
                flight_class, stops, departure_time, duration, arrival_time,
                predicted_price, lower_price, upper_price, prediction_mode, selected_option
            ) VALUES ({', '.join([ph]*15)})
            """
            cursor.execute(sql, params)
            if not self.use_mysql:
                conn.commit()
            pred_id = cursor.lastrowid
            cursor.close()
            conn.close()
            return pred_id
        except Exception as e:
            print(f"[ERROR] Failed to record prediction: {e}")
            return 0

    # ------------------------------------------------------------------
    # USER FEEDBACK CRUD (CREATE, READ, UPDATE, DELETE)
    # ------------------------------------------------------------------
    def record_feedback(self, rating: str, comments: Optional[str] = None, prediction_id: Optional[int] = None) -> int:
        try:
            conn = self.get_connection()
            cursor = conn.cursor()
            ph = "%s" if self.use_mysql else "?"
            sql = f"INSERT INTO user_feedback (prediction_id, feedback_rating, feedback_comments) VALUES ({ph}, {ph}, {ph})"
            cursor.execute(sql, (prediction_id, rating, comments))
            if not self.use_mysql:
                conn.commit()
            fb_id = cursor.lastrowid
            cursor.close()
            conn.close()
            return fb_id
        except Exception as e:
            print(f"[ERROR] Failed to record feedback: {e}")
            return 0

    def update_feedback_admin(self, feedback_id: int, admin_status: str, admin_note: Optional[str] = None) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        ph = "%s" if self.use_mysql else "?"
        cursor.execute(f"SELECT * FROM user_feedback WHERE feedback_id = {ph}", (feedback_id,))
        existing = cursor.fetchone()
        if not existing:
            cursor.close()
            conn.close()
            return None

        cursor.execute(
            f"UPDATE user_feedback SET admin_status = {ph}, admin_note = {ph} WHERE feedback_id = {ph}",
            (admin_status, admin_note, feedback_id),
        )
        if not self.use_mysql:
            conn.commit()
        cursor.execute(f"SELECT * FROM user_feedback WHERE feedback_id = {ph}", (feedback_id,))
        updated = self._row_to_dict(cursor.fetchone())
        cursor.close()
        conn.close()
        return updated

    def delete_feedback(self, feedback_id: int) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        ph = "%s" if self.use_mysql else "?"
        cursor.execute(f"DELETE FROM user_feedback WHERE feedback_id = {ph}", (feedback_id,))
        deleted = cursor.rowcount > 0
        if not self.use_mysql:
            conn.commit()
        cursor.close()
        conn.close()
        return deleted

    # ------------------------------------------------------------------
    # FARE WATCHLIST FULL CRUD (CREATE, READ, UPDATE, DELETE)
    # ------------------------------------------------------------------
    def create_watchlist_item(self, data: Dict[str, Any]) -> int:
        conn = self.get_connection()
        cursor = conn.cursor()
        ph = "%s" if self.use_mysql else "?"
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
        sql = f"""
        INSERT INTO fare_watchlists (
            traveler_name, role_type, source_city, destination_city, travel_date,
            airline, flight_class, stops, departure_time,
            initial_predicted_price, target_price, status, notes
        ) VALUES ({', '.join([ph]*13)})
        """
        cursor.execute(sql, params)
        if not self.use_mysql:
            conn.commit()
        wl_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return wl_id

    def get_watchlist_items(self, role_type: Optional[str] = None, status: Optional[str] = None) -> List[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        ph = "%s" if self.use_mysql else "?"
        clauses = []
        params: List[Any] = []
        if role_type:
            clauses.append(f"role_type = {ph}")
            params.append(role_type)
        if status:
            clauses.append(f"status = {ph}")
            params.append(status)
        where_sql = (" WHERE " + " AND ".join(clauses)) if clauses else ""
        cursor.execute(f"SELECT * FROM fare_watchlists{where_sql} ORDER BY watchlist_id DESC", tuple(params))
        rows = [self._row_to_dict(r) for r in cursor.fetchall()]
        cursor.close()
        conn.close()
        return rows

    def get_watchlist_item(self, watchlist_id: int) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        ph = "%s" if self.use_mysql else "?"
        cursor.execute(f"SELECT * FROM fare_watchlists WHERE watchlist_id = {ph}", (watchlist_id,))
        row = cursor.fetchone()
        cursor.close()
        conn.close()
        return self._row_to_dict(row) if row else None

    def update_watchlist_item(
        self,
        watchlist_id: int,
        target_price: Optional[float] = None,
        status: Optional[str] = None,
        notes: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        conn = self.get_connection()
        cursor = conn.cursor()
        ph = "%s" if self.use_mysql else "?"
        cursor.execute(f"SELECT * FROM fare_watchlists WHERE watchlist_id = {ph}", (watchlist_id,))
        existing = cursor.fetchone()
        if not existing:
            cursor.close()
            conn.close()
            return None

        existing_dict = self._row_to_dict(existing)
        new_target = float(target_price) if target_price is not None else float(existing_dict["target_price"])
        new_status = status if status is not None else existing_dict["status"]
        new_notes = notes if notes is not None else existing_dict.get("notes")

        cursor.execute(
            f"""
            UPDATE fare_watchlists
            SET target_price = {ph}, status = {ph}, notes = {ph}, updated_at = CURRENT_TIMESTAMP
            WHERE watchlist_id = {ph}
            """,
            (new_target, new_status, new_notes, watchlist_id),
        )
        if not self.use_mysql:
            conn.commit()
        cursor.execute(f"SELECT * FROM fare_watchlists WHERE watchlist_id = {ph}", (watchlist_id,))
        updated = self._row_to_dict(cursor.fetchone())
        cursor.close()
        conn.close()
        return updated

    def delete_watchlist_item(self, watchlist_id: int) -> bool:
        conn = self.get_connection()
        cursor = conn.cursor()
        ph = "%s" if self.use_mysql else "?"
        cursor.execute(f"DELETE FROM fare_watchlists WHERE watchlist_id = {ph}", (watchlist_id,))
        deleted = cursor.rowcount > 0
        if not self.use_mysql:
            conn.commit()
        cursor.close()
        conn.close()
        return deleted

    # ------------------------------------------------------------------
    # ADMIN TELEMETRY METRICS
    # ------------------------------------------------------------------
    def get_admin_metrics(self) -> Dict[str, Any]:
        """Aggregate actual database records for administrator dashboard."""
        metrics: Dict[str, Any] = {
            "database_type": "MySQL" if self.use_mysql else "Local Resilient SQLite",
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

        try:
            conn = self.get_connection()
            cursor = conn.cursor()

            cursor.execute("SELECT COUNT(*) as count FROM search_activity")
            row = cursor.fetchone()
            metrics["total_searches"] = row["count"] if isinstance(row, dict) else row[0]

            cursor.execute("SELECT search_mode, COUNT(*) as count FROM search_activity GROUP BY search_mode")
            for r in cursor.fetchall():
                mode = r["search_mode"] if isinstance(r, dict) else r[0]
                cnt = r["count"] if isinstance(r, dict) else r[1]
                if str(mode).lower() == "smart":
                    metrics["smart_searches"] = cnt
                else:
                    metrics["advanced_searches"] = cnt

            cursor.execute("SELECT COUNT(*) as count FROM prediction_history")
            row = cursor.fetchone()
            metrics["total_predictions"] = row["count"] if isinstance(row, dict) else row[0]

            cursor.execute("SELECT COUNT(*) as count FROM fare_watchlists")
            row = cursor.fetchone()
            metrics["total_watchlist_items"] = row["count"] if isinstance(row, dict) else row[0]

            cursor.execute("SELECT COUNT(*) as count FROM fare_watchlists WHERE status = 'TARGET_REACHED'")
            row = cursor.fetchone()
            metrics["target_reached_count"] = row["count"] if isinstance(row, dict) else row[0]

            cursor.execute("SELECT source_city, COUNT(*) as count FROM search_activity GROUP BY source_city ORDER BY count DESC LIMIT 5")
            metrics["top_sources"] = [
                {"city": (r["source_city"] if isinstance(r, dict) else r[0]), "count": (r["count"] if isinstance(r, dict) else r[1])}
                for r in cursor.fetchall()
            ]

            cursor.execute("SELECT destination_city, COUNT(*) as count FROM search_activity GROUP BY destination_city ORDER BY count DESC LIMIT 5")
            metrics["top_destinations"] = [
                {"city": (r["destination_city"] if isinstance(r, dict) else r[0]), "count": (r["count"] if isinstance(r, dict) else r[1])}
                for r in cursor.fetchall()
            ]

            cursor.execute("SELECT source_city, destination_city, COUNT(*) as count FROM search_activity GROUP BY source_city, destination_city ORDER BY count DESC LIMIT 6")
            metrics["popular_routes"] = [
                {
                    "route": f"{(r['source_city'] if isinstance(r, dict) else r[0])} → {(r['destination_city'] if isinstance(r, dict) else r[1])}",
                    "count": (r["count"] if isinstance(r, dict) else r[2]),
                }
                for r in cursor.fetchall()
            ]

            cursor.execute("SELECT airline, COUNT(*) as count FROM prediction_history GROUP BY airline ORDER BY count DESC LIMIT 6")
            metrics["popular_airlines"] = [
                {"airline": (r["airline"] if isinstance(r, dict) else r[0]), "count": (r["count"] if isinstance(r, dict) else r[1])}
                for r in cursor.fetchall()
            ]

            cursor.execute("SELECT stops, COUNT(*) as count FROM prediction_history GROUP BY stops")
            for r in cursor.fetchall():
                st = str(r["stops"] if isinstance(r, dict) else r[0])
                cnt = r["count"] if isinstance(r, dict) else r[1]
                if st in metrics["stops_distribution"]:
                    metrics["stops_distribution"][st] = cnt

            cursor.execute("SELECT feedback_rating, COUNT(*) as count FROM user_feedback GROUP BY feedback_rating")
            fb_total = 0
            for r in cursor.fetchall():
                rating = str(r["feedback_rating"] if isinstance(r, dict) else r[0]).lower()
                cnt = r["count"] if isinstance(r, dict) else r[1]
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
                    "timestamp": str(r["created_at"] if isinstance(r, dict) else r[0]),
                    "source": r["source_city"] if isinstance(r, dict) else r[1],
                    "destination": r["destination_city"] if isinstance(r, dict) else r[2],
                    "days_left": r["days_left"] if isinstance(r, dict) else r[3],
                    "mode": r["prediction_mode"] if isinstance(r, dict) else r[4],
                    "airline": r["airline"] if isinstance(r, dict) else r[5],
                    "price": float(r["predicted_price"] if isinstance(r, dict) else r[6]),
                })

            cursor.execute("""
            SELECT feedback_id, prediction_id, feedback_rating, feedback_comments, admin_status, admin_note, created_at
            FROM user_feedback
            ORDER BY feedback_id DESC LIMIT 15
            """)
            for r in cursor.fetchall():
                d = self._row_to_dict(r)
                d["created_at"] = str(d.get("created_at", ""))
                metrics["recent_feedback"].append(d)

            cursor.close()
            conn.close()
        except Exception as e:
            print(f"[ERROR] Failed to fetch admin metrics: {e}")

        return metrics


# Singleton database manager instance
db_manager = DatabaseManager()
