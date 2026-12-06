import sys
import unittest
from pathlib import Path
from datetime import date, timedelta
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "backend"))

import main  # noqa: E402

client = TestClient(main.app)


class TestAeroMetricsEndToEnd(unittest.TestCase):
    def test_tc01_health_check(self):
        res = client.get("/health")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "healthy")
        self.assertTrue(data["model_loaded"])
        self.assertEqual(data["model_version"], "v2")

    def test_tc02_smart_prediction_valid_route_and_date(self):
        travel_dt = (date.today() + timedelta(days=15)).isoformat()
        res = client.post("/smart-prediction", json={
            "source_city": "Delhi",
            "destination_city": "Mumbai",
            "travel_date": travel_dt,
        })
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["days_left"], 15)
        self.assertGreater(data["total_combinations"], 0)
        for opt in data["options"]:
            self.assertIn(opt["stops"], (0, 1, 2))

    def test_tc03_smart_prediction_past_date_rejected(self):
        past_dt = (date.today() - timedelta(days=2)).isoformat()
        res = client.post("/smart-prediction", json={
            "source_city": "Delhi",
            "destination_city": "Mumbai",
            "travel_date": past_dt,
        })
        self.assertEqual(res.status_code, 400)

    def test_tc04_smart_prediction_beyond_50_days_rejected(self):
        far_dt = (date.today() + timedelta(days=55)).isoformat()
        res = client.post("/smart-prediction", json={
            "source_city": "Delhi",
            "destination_city": "Mumbai",
            "travel_date": far_dt,
        })
        self.assertEqual(res.status_code, 400)

    def test_tc05_smart_prediction_identical_cities_rejected(self):
        travel_dt = (date.today() + timedelta(days=10)).isoformat()
        res = client.post("/smart-prediction", json={
            "source_city": "Delhi",
            "destination_city": "Delhi",
            "travel_date": travel_dt,
        })
        self.assertEqual(res.status_code, 400)

    def test_tc06_advanced_prediction_and_explainability(self):
        payload = {
            "airline": "Vistara",
            "source_city": "Delhi",
            "departure_time": "Morning",
            "stops": "zero",
            "destination_city": "Mumbai",
            "flight_class": "Economy",
            "days_left": 15,
        }
        res = client.post("/predict", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertGreater(data["predicted_price"], 0)
        self.assertEqual(data["mae_used"], 1174.27)
        self.assertAlmostEqual(data["upper_price"] - data["predicted_price"], 1174.27, places=2)
        self.assertIn("tree_uncertainty", data)

        # Verify Business class uses BUSINESS_MAE (6164.16)
        biz_payload = dict(payload, flight_class="Business")
        biz_res = client.post("/predict", json=biz_payload)
        self.assertEqual(biz_res.status_code, 200)
        biz_data = biz_res.json()
        self.assertEqual(biz_data["mae_used"], 6164.16)
        self.assertAlmostEqual(biz_data["upper_price"] - biz_data["predicted_price"], 6164.16, places=2)

        exp = client.post("/explain-fare", json=payload)
        self.assertEqual(exp.status_code, 200)
        self.assertEqual(len(exp.json()["drivers"]), 4)

    def test_tc07_book_now_or_wait(self):
        res = client.post("/book-now-or-wait", json={
            "airline": "Indigo",
            "source_city": "Delhi",
            "departure_time": "Morning",
            "stops": "zero",
            "destination_city": "Mumbai",
            "flight_class": "Economy",
            "days_left": 15,
        })
        self.assertEqual(res.status_code, 200)
        self.assertIn("action", res.json())

    def test_tc08_booking_trend_50_days(self):
        res = client.post("/booking-trend", json={
            "airline": "Indigo",
            "source_city": "Delhi",
            "departure_time": "Morning",
            "stops": "zero",
            "destination_city": "Mumbai",
            "flight_class": "Economy",
            "days_left": 15,
        })
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("cheapest_days_left", data)
        self.assertEqual(len(data["booking_trend"]), 50)

    def test_tc09_cheaper_alternatives(self):
        res = client.post("/cheaper-alternatives", json={
            "airline": "Vistara",
            "source_city": "Delhi",
            "departure_time": "Morning",
            "stops": "one",
            "destination_city": "Mumbai",
            "flight_class": "Business",
            "days_left": 15,
        })
        self.assertEqual(res.status_code, 200)
        self.assertIn("original_price", res.json())

    def test_tc10_flexible_dates_matrix(self):
        travel_dt = (date.today() + timedelta(days=15)).isoformat()
        res = client.post("/flexible-dates", json={
            "source_city": "Delhi",
            "destination_city": "Mumbai",
            "travel_date": travel_dt,
        })
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()["dates"]), 5)

    def test_tc11_to_tc14_watchlist_full_crud(self):
        travel_dt = (date.today() + timedelta(days=15)).isoformat()
        # TC-11: CREATE
        create_res = client.post("/watchlist", json={
            "traveler_name": "Test Client",
            "role_type": "Travel Agent",
            "source_city": "Delhi",
            "destination_city": "Mumbai",
            "travel_date": travel_dt,
            "airline": "Indigo",
            "flight_class": "Economy",
            "stops": 0,
            "departure_time": "Morning",
            "initial_predicted_price": 4500.0,
            "target_price": 4000.0,
            "notes": "Automated test watch",
        })
        self.assertEqual(create_res.status_code, 200)
        wl_id = create_res.json()["watchlist_id"]

        # TC-12: READ + Live Re-evaluation
        list_res = client.get("/watchlist?role_type=Travel%20Agent")
        self.assertEqual(list_res.status_code, 200)
        ids = [i["watchlist_id"] for i in list_res.json()["items"]]
        self.assertIn(wl_id, ids)

        # TC-13: UPDATE
        upd_res = client.put(f"/watchlist/{wl_id}", json={
            "target_price": 3800.0,
            "status": "ARCHIVED",
            "notes": "Updated note",
        })
        self.assertEqual(upd_res.status_code, 200)
        self.assertEqual(upd_res.json()["item"]["status"], "ARCHIVED")

        # TC-14: DELETE + 404 Verification
        del_res = client.delete(f"/watchlist/{wl_id}")
        self.assertEqual(del_res.status_code, 200)
        del_again = client.delete(f"/watchlist/{wl_id}")
        self.assertEqual(del_again.status_code, 404)

    def test_tc15_feedback_crud_and_admin_metrics(self):
        fb_res = client.post("/feedback", json={
            "rating": "Yes",
            "comments": "E2E test feedback",
        })
        self.assertEqual(fb_res.status_code, 200)
        fb_id = fb_res.json()["feedback_id"]

        patch_res = client.patch(f"/admin/feedback/{fb_id}", json={
            "admin_status": "RESOLVED",
            "admin_note": "Verified in test",
        })
        self.assertEqual(patch_res.status_code, 200)
        self.assertEqual(patch_res.json()["feedback"]["admin_status"], "RESOLVED")

        metrics_res = client.get("/admin/metrics")
        self.assertEqual(metrics_res.status_code, 200)
        self.assertIn("total_searches", metrics_res.json())

        del_res = client.delete(f"/admin/feedback/{fb_id}")
        self.assertEqual(del_res.status_code, 200)


if __name__ == "__main__":
    unittest.main(verbosity=2)
