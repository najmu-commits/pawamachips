import unittest
import json
import os
from app import create_app
from database import init_db
from seed_data import seed_database
from models.food import FoodModel
from models.order import OrderModel
from config import Config

class TestPawaMachipsSystem(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        """Configure test app with dedicated test database."""
        cls.test_db_path = os.path.join(os.path.abspath(os.path.dirname(__file__)), "instance", "test_database.db")
        if os.path.exists(cls.test_db_path):
            try:
                os.remove(cls.test_db_path)
            except Exception:
                pass

        class TestConfig(Config):
            TESTING = True
            DATABASE_PATH = cls.test_db_path
            SECRET_KEY = "test_secret_key"

        cls.app = create_app(TestConfig)
        cls.client = cls.app.test_client()

    @classmethod
    def tearDownClass(cls):
        """Clean up test database."""
        if os.path.exists(cls.test_db_path):
            try:
                os.remove(cls.test_db_path)
            except Exception:
                pass

    def test_01_database_and_seed_data(self):
        """Verify that database seeds successfully with foods and admin."""
        with self.app.app_context():
            foods = FoodModel.get_all()
            self.assertGreater(len(foods), 10, "Should have seeded at least 10 foods")
            categories = FoodModel.get_categories()
            self.assertIn("Chips", categories)
            self.assertIn("Chips Mayai", categories)
            self.assertIn("Chicken", categories)
            self.assertIn("Burgers", categories)
            print(f"PASS: Database seeded with {len(foods)} foods across {len(categories)} categories.")

    def test_02_public_pages(self):
        """Test public customer Jinja2 views."""
        # Home
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"PAWA MACHIPS", res.data)

        # Menu
        res = self.client.get("/menu")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"PAWA MACHIPS Menu", res.data)

        # Cart
        res = self.client.get("/cart")
        self.assertEqual(res.status_code, 200)

        # Checkout
        res = self.client.get("/checkout")
        self.assertEqual(res.status_code, 200)

        # Track
        res = self.client.get("/track")
        self.assertEqual(res.status_code, 200)
        print("PASS: Public HTML views rendered with 200 OK.")

    def test_03_food_details_page(self):
        """Test food details view for item #1."""
        res = self.client.get("/food/1")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Chips Kavu", res.data)

        # 404 on non-existent food
        res_404 = self.client.get("/food/99999")
        self.assertEqual(res_404.status_code, 404)
        print("PASS: Food details and 404 error handling verified.")

    def test_04_api_foods_listing(self):
        """Test GET /api/foods and filtering."""
        res = self.client.get("/api/foods")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data["success"])
        self.assertGreater(data["count"], 0)

        # Filter by category
        res_cat = self.client.get("/api/foods?category=Chips+Mayai")
        data_cat = res_cat.get_json()
        self.assertTrue(data_cat["success"])
        for item in data_cat["data"]:
            self.assertEqual(item["category"], "Chips Mayai")
        print("PASS: API /api/foods filtering verified.")

    def test_05_order_placement_and_server_price_validation(self):
        """Test placing an order with server-side price recalculation."""
        with self.app.app_context():
            food1 = FoodModel.get_by_id(1) # Chips Kavu: 3000
            food4 = FoodModel.get_by_id(4) # Chips Mayai: 4500
            expected_total = (food1["price"] * 2) + (food4["price"] * 1) # 6000 + 4500 = 10500

        order_payload = {
            "customer": {
                "name": "Juma Bakari",
                "phone": "0754123456",
                "address": "Sinza Mori, Block B, House 12",
                "email": "juma@gmail.com"
            },
            "notes": "Please add extra pili-pili sauce on the side.",
            "items": [
                {"food_id": 1, "quantity": 2, "price": 10}, # Client sends fake low price 10
                {"food_id": 4, "quantity": 1, "price": 20}  # Client sends fake low price 20
            ]
        }

        res = self.client.post(
            "/api/orders",
            data=json.dumps(order_payload),
            content_type="application/json"
        )
        self.assertEqual(res.status_code, 201)
        data = res.get_json()
        self.assertTrue(data["success"])
        order_info = data["order"]
        self.assertIn("PM-", order_info["order_number"])
        self.assertEqual(order_info["total_amount"], expected_total)
        self.assertEqual(order_info["status"], "Pending")

        # Save order number for subsequent tracking test
        TestPawaMachipsSystem.test_order_number = order_info["order_number"]
        TestPawaMachipsSystem.test_order_id = order_info["order_id"]
        print(f"PASS: Order {order_info['order_number']} created with server-verified total: TSh {order_info['total_amount']:,.0f}.")

    def test_06_customer_order_tracking(self):
        """Test GET /api/orders/<order_number> tracking."""
        order_num = TestPawaMachipsSystem.test_order_number
        res = self.client.get(f"/api/orders/{order_num}")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data["success"])
        self.assertEqual(data["data"]["status"], "Pending")
        self.assertEqual(len(data["data"]["items"]), 2)
        print("PASS: Customer order tracking retrieved matching order data.")

    def test_07_admin_auth_and_session_guard(self):
        """Test admin login and protection of private routes."""
        # Unauthenticated request should fail
        res_unauth = self.client.get("/api/admin/stats")
        self.assertEqual(res_unauth.status_code, 401)

        # Invalid password
        res_bad = self.client.post(
            "/api/admin/login",
            data=json.dumps({"username": "admin", "password": "wrongpassword"}),
            content_type="application/json"
        )
        self.assertEqual(res_bad.status_code, 401)

        # Valid login
        res_login = self.client.post(
            "/api/admin/login",
            data=json.dumps({"username": "admin", "password": "admin123"}),
            content_type="application/json"
        )
        self.assertEqual(res_login.status_code, 200)
        self.assertTrue(res_login.get_json()["success"])
        print("PASS: Admin authentication and route guarding verified.")

    def test_08_admin_dashboard_stats_and_order_progression(self):
        """Test admin stats and updating order status to Preparing -> Ready -> Completed."""
        order_id = TestPawaMachipsSystem.test_order_id

        # Check stats
        res_stats = self.client.get("/api/admin/stats")
        self.assertEqual(res_stats.status_code, 200)
        stats = res_stats.get_json()["data"]
        self.assertGreaterEqual(stats["todays_orders"], 1)

        # Update status to 'Preparing'
        res_status = self.client.put(
            f"/api/admin/orders/{order_id}/status",
            data=json.dumps({"status": "Preparing"}),
            content_type="application/json"
        )
        self.assertEqual(res_status.status_code, 200)

        # Verify customer tracking now shows 'Preparing'
        order_num = TestPawaMachipsSystem.test_order_number
        res_track = self.client.get(f"/api/orders/{order_num}")
        self.assertEqual(res_track.get_json()["data"]["status"], "Preparing")

        # Update status to 'Completed'
        self.client.put(
            f"/api/admin/orders/{order_id}/status",
            data=json.dumps({"status": "Completed"}),
            content_type="application/json"
        )
        res_track2 = self.client.get(f"/api/orders/{order_num}")
        self.assertEqual(res_track2.get_json()["data"]["status"], "Completed")
        print("PASS: Admin order progression to Preparing and Completed verified.")

    def test_09_food_management_crud(self):
        """Test Add Food, Toggle Availability, and Delete Food via Admin API."""
        # 1. Add Food
        new_food_payload = {
            "name": "Mishkaki ya Mbuzi Special",
            "category": "Beef",
            "price": 6000,
            "description": "Tender goat meat skewers spiced in ginger and garlic.",
            "image": "mishkaki.svg",
            "available": 1
        }
        res_add = self.client.post(
            "/api/admin/foods",
            data=json.dumps(new_food_payload),
            content_type="application/json"
        )
        self.assertEqual(res_add.status_code, 201)
        food_id = res_add.get_json()["food_id"]

        # 2. Toggle Availability (1 -> 0)
        res_toggle = self.client.patch(f"/api/admin/foods/{food_id}/toggle")
        self.assertEqual(res_toggle.status_code, 200)
        self.assertEqual(res_toggle.get_json()["available"], 0)

        # 3. Delete Food
        res_del = self.client.delete(f"/api/admin/foods/{food_id}")
        self.assertEqual(res_del.status_code, 200)

        # Verify deletion
        res_check = self.client.get(f"/api/foods/{food_id}")
        self.assertEqual(res_check.status_code, 404)
        print("PASS: Food creation, toggle availability, and deletion verified.")

    def test_10_online_transactions_and_sms_notifications(self):
        """Test online payments (M-Pesa/Card) and automated SMS dispatch logging."""
        # 1. Process M-Pesa payment
        pay_res = self.client.post(
            "/api/payments/process",
            data=json.dumps({
                "payment_method": "M-Pesa",
                "phone": "0754123456",
                "amount": 7500
            }),
            content_type="application/json"
        )
        self.assertEqual(pay_res.status_code, 200)
        pay_data = pay_res.get_json()
        self.assertTrue(pay_data["success"])
        self.assertIn("MP-", pay_data["transaction_id"])
        self.assertEqual(pay_data["payment_status"], "Paid")

        # 2. Place order with verified M-Pesa payment
        order_payload = {
            "customer": {
                "name": "Baraka Mwinyi",
                "phone": "0754123456",
                "address": "Mwenge, Dar es Salaam",
                "email": "baraka@example.com"
            },
            "notes": "Fast delivery please",
            "payment_method": "M-Pesa",
            "payment_status": "Paid",
            "transaction_id": pay_data["transaction_id"],
            "items": [{"food_id": 1, "quantity": 1}]
        }
        res_order = self.client.post(
            "/api/orders",
            data=json.dumps(order_payload),
            content_type="application/json"
        )
        self.assertEqual(res_order.status_code, 201)
        created_order = res_order.get_json()["order"]
        self.assertEqual(created_order["payment_method"], "M-Pesa")
        self.assertEqual(created_order["payment_status"], "Paid")
        self.assertEqual(created_order["transaction_id"], pay_data["transaction_id"])

        # 3. Check that SMS log was created for customer
        from services.sms_service import SMSService
        with self.app.app_context():
            logs = SMSService.get_logs(order_id=created_order["order_id"])
            self.assertGreaterEqual(len(logs), 1)
            self.assertIn("+255754123456", logs[0]["recipient_phone"])
            self.assertIn(created_order["order_number"], logs[0]["message"])
            print(f"PASS: Automated SMS dispatched to customer phone: {logs[0]['recipient_phone']}.")

        # 4. Advance status to 'Out for Delivery' and verify delivery update SMS
        with self.app.app_context():
            OrderModel.update_status(created_order["order_id"], "Out for Delivery")
            updated_logs = SMSService.get_logs(order_id=created_order["order_id"])
            self.assertGreaterEqual(len(updated_logs), 2)
            self.assertIn("Out for Delivery", updated_logs[0]["message"])
            print("PASS: Follow-up status SMS dispatched on order progression.")

        TestPawaMachipsSystem.online_order_number = created_order["order_number"]
        TestPawaMachipsSystem.online_order_id = created_order["order_id"]

    def test_11_order_views_no_crash(self):
        """Verify confirmation and admin order details render with 200 OK without Jinja crash."""
        order_num = TestPawaMachipsSystem.online_order_number
        order_id = TestPawaMachipsSystem.online_order_id

        # 1. Customer Confirmation view
        res_conf = self.client.get(f"/order-confirmation/{order_num}")
        self.assertEqual(res_conf.status_code, 200)
        self.assertIn(b"Thank you for ordering", res_conf.data)
        self.assertIn(b"M-Pesa", res_conf.data)
        self.assertIn(b"SMS Notification Dispatched", res_conf.data)

        # 2. Admin Order Detail view
        res_detail = self.client.get(f"/admin/orders/{order_id}")
        self.assertEqual(res_detail.status_code, 200)
        self.assertIn(b"Ordered Food Items", res_detail.data)
        self.assertIn(b"Payment Information", res_detail.data)
        self.assertIn(b"SMS Notifications Sent", res_detail.data)

        # 3. Admin SMS Logs view
        res_sms = self.client.get("/admin/sms-logs")
        self.assertEqual(res_sms.status_code, 200)
        self.assertIn(b"Automated SMS Dispatches", res_sms.data)
        print("PASS: Order confirmation, admin detail, and SMS log pages rendered with 200 OK without errors.")

if __name__ == "__main__":
    unittest.main(verbosity=2)
