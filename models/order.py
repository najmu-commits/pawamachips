from datetime import datetime, date
import sqlite3
from database import get_db
from models.food import FoodModel
from models.customer import CustomerModel

class OrderModel:
    @staticmethod
    def generate_order_number():
        """Generate a sequential unique order number formatted as PM-YYYYMMDD-XXX."""
        db = get_db()
        cursor = db.cursor()
        today_str = datetime.now().strftime("%Y%m%d")
        prefix = f"PM-{today_str}-"

        cursor.execute("""
            SELECT order_number FROM orders
            WHERE order_number LIKE ?
            ORDER BY id DESC LIMIT 1
        """, (f"{prefix}%",))
        row = cursor.fetchone()

        if row:
            last_number = row["order_number"]
            try:
                seq = int(last_number.split("-")[-1]) + 1
            except (ValueError, IndexError):
                seq = 1
        else:
            seq = 1

        return f"{prefix}{seq:03d}"

    @staticmethod
    def create_order(customer_data, cart_items, notes="", payment_method="Cash", payment_status="Pending", transaction_id=None):
        """
        Creates a new order with server-side price validation, payment tracking, and automated SMS.
        """
        from services.sms_service import SMSService

        if not cart_items:
            raise ValueError("Your cart is empty. Please add items before checking out.")

        db = get_db()
        cursor = db.cursor()

        # 1. Create or retrieve customer
        customer_id = CustomerModel.create_or_update(
            name=customer_data["name"],
            phone=customer_data["phone"],
            address=customer_data["address"],
            email=customer_data.get("email")
        )

        # 2. Server-side validation of foods and price calculation
        validated_items = []
        total_amount = 0.0

        for item in cart_items:
            food_id = item.get("food_id") or item.get("id")
            try:
                quantity = int(item.get("quantity", 1))
            except (ValueError, TypeError):
                quantity = 1

            if quantity <= 0:
                continue

            food = FoodModel.get_by_id(food_id)
            if not food:
                raise ValueError(f"Food item with ID #{food_id} does not exist.")
            if not food["available"]:
                raise ValueError(f"'{food['name']}' is currently out of stock or unavailable.")

            unit_price = float(food["price"])
            subtotal = unit_price * quantity
            total_amount += subtotal

            validated_items.append({
                "food_id": food["id"],
                "food_name": food["name"],
                "price": unit_price,
                "quantity": quantity,
                "subtotal": subtotal
            })

        if not validated_items:
            raise ValueError("No valid food items found in cart.")

        # 3. Create Order Record
        order_number = OrderModel.generate_order_number()
        cursor.execute("""
            INSERT INTO orders (order_number, customer_id, total_amount, status, payment_method, payment_status, transaction_id, notes)
            VALUES (?, ?, ?, 'Pending', ?, ?, ?, ?)
        """, (order_number, customer_id, total_amount, payment_method, payment_status, transaction_id, notes.strip() if notes else ""))
        order_id = cursor.lastrowid

        # 4. Insert Order Items
        for item in validated_items:
            cursor.execute("""
                INSERT INTO order_items (order_id, food_id, quantity, price, subtotal)
                VALUES (?, ?, ?, ?, ?)
            """, (order_id, item["food_id"], item["quantity"], item["price"], item["subtotal"]))

        db.commit()

        # 5. Automated SMS Notification to Customer
        try:
            SMSService.send_order_placed_sms({
                "id": order_id,
                "order_number": order_number,
                "customer_name": customer_data["name"],
                "customer_phone": customer_data["phone"],
                "total_amount": total_amount,
                "payment_method": payment_method,
                "payment_status": payment_status
            })
        except Exception as sms_err:
            print(f"[SMS Warning] Could not dispatch SMS: {sms_err}")

        return {
            "order_id": order_id,
            "order_number": order_number,
            "total_amount": total_amount,
            "status": "Pending",
            "payment_method": payment_method,
            "payment_status": payment_status,
            "transaction_id": transaction_id,
            "items_count": len(validated_items)
        }

    @staticmethod
    def get_by_number(order_number):
        """Retrieve order details by order number."""
        db = get_db()
        cursor = db.cursor()
        cursor.execute("""
            SELECT o.*, c.name as customer_name, c.phone as customer_phone,
                   c.email as customer_email, c.address as customer_address
            FROM orders o
            JOIN customers c ON o.customer_id = c.id
            WHERE o.order_number = ?
        """, (order_number.strip().upper(),))
        order_row = cursor.fetchone()
        if not order_row:
            return None

        order = dict(order_row)
        items = OrderModel.get_items_by_order_id(order["id"])
        order["items"] = items
        order["order_items"] = items
        return order

    @staticmethod
    def get_by_id(order_id):
        """Retrieve order details by database ID."""
        db = get_db()
        cursor = db.cursor()
        cursor.execute("""
            SELECT o.*, c.name as customer_name, c.phone as customer_phone,
                   c.email as customer_email, c.address as customer_address
            FROM orders o
            JOIN customers c ON o.customer_id = c.id
            WHERE o.id = ?
        """, (order_id,))
        order_row = cursor.fetchone()
        if not order_row:
            return None

        order = dict(order_row)
        items = OrderModel.get_items_by_order_id(order["id"])
        order["items"] = items
        order["order_items"] = items
        return order

    @staticmethod
    def get_items_by_order_id(order_id):
        """Get all items for an order."""
        db = get_db()
        cursor = db.cursor()
        cursor.execute("""
            SELECT oi.*, f.name as food_name, f.image as food_image, f.category as food_category
            FROM order_items oi
            JOIN foods f ON oi.food_id = f.id
            WHERE oi.order_id = ?
            ORDER BY oi.id ASC
        """, (order_id,))
        rows = cursor.fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def track_order(order_number, phone=None):
        """Customer order tracking lookup."""
        db = get_db()
        cursor = db.cursor()
        query = """
            SELECT o.*, c.name as customer_name, c.phone as customer_phone,
                   c.address as customer_address
            FROM orders o
            JOIN customers c ON o.customer_id = c.id
            WHERE UPPER(o.order_number) = ?
        """
        params = [order_number.strip().upper()]

        if phone:
            # Flexible matching for Tanzanian phone numbers (matches last 9 digits)
            clean_phone = "".join(filter(str.isdigit, phone))
            if len(clean_phone) >= 9:
                match_digits = clean_phone[-9:]
                query += " AND c.phone LIKE ?"
                params.append(f"%{match_digits}")

        cursor.execute(query, params)
        row = cursor.fetchone()
        if not row:
            return None

        order = dict(row)
        items = OrderModel.get_items_by_order_id(order["id"])
        order["items"] = items
        order["order_items"] = items
        return order

    @staticmethod
    def get_all(status=None, search=None, limit=50, offset=0):
        """Admin list orders with optional status filter and search."""
        db = get_db()
        cursor = db.cursor()
        query = """
            SELECT o.*, c.name as customer_name, c.phone as customer_phone,
                   c.address as customer_address,
                   (SELECT COUNT(*) FROM order_items WHERE order_id = o.id) as item_count
            FROM orders o
            JOIN customers c ON o.customer_id = c.id
            WHERE 1=1
        """
        params = []

        if status and status.lower() != "all":
            query += " AND o.status = ?"
            params.append(status)

        if search:
            query += " AND (o.order_number LIKE ? OR c.name LIKE ? OR c.phone LIKE ?)"
            term = f"%{search.strip()}%"
            params.extend([term, term, term])

        query += " ORDER BY o.id DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        cursor.execute(query, params)
        rows = cursor.fetchall()
        return [dict(row) for row in rows]

    @staticmethod
    def update_status(order_id, new_status):
        """Update order status and dispatch automated customer SMS."""
        from services.sms_service import SMSService

        valid_statuses = [
            "Pending", "Confirmed", "Preparing", "Ready", "Out for Delivery", "Completed", "Cancelled"
        ]
        if new_status not in valid_statuses:
            raise ValueError(f"Invalid status '{new_status}'. Allowed: {', '.join(valid_statuses)}")

        db = get_db()
        cursor = db.cursor()
        cursor.execute("UPDATE orders SET status = ? WHERE id = ?", (new_status, order_id))
        db.commit()

        # Send customer SMS notification
        try:
            order = OrderModel.get_by_id(order_id)
            if order and order.get("customer_phone"):
                SMSService.send_status_update_sms(order, new_status)
        except Exception as err:
            print(f"[SMS Status Error] {err}")

        return cursor.rowcount > 0

    @staticmethod
    def update_payment_status(order_id, payment_status, transaction_id=None):
        """Update payment status and transaction ID."""
        valid_payments = ["Pending", "Paid", "Failed", "Refunded"]
        if payment_status not in valid_payments:
            raise ValueError(f"Invalid payment status. Allowed: {', '.join(valid_payments)}")

        db = get_db()
        cursor = db.cursor()
        if transaction_id:
            cursor.execute(
                "UPDATE orders SET payment_status = ?, transaction_id = ? WHERE id = ?",
                (payment_status, transaction_id, order_id)
            )
        else:
            cursor.execute(
                "UPDATE orders SET payment_status = ? WHERE id = ?",
                (payment_status, order_id)
            )
        db.commit()
        return cursor.rowcount > 0

    @staticmethod
    def get_dashboard_stats():
        """Retrieve real-time metrics for the admin dashboard."""
        db = get_db()
        cursor = db.cursor()
        today = date.today().isoformat()

        # Today's Orders
        cursor.execute("SELECT COUNT(*) as count FROM orders WHERE date(created_at) = ?", (today,))
        todays_orders = cursor.fetchone()["count"]

        # Pending Orders
        cursor.execute("SELECT COUNT(*) as count FROM orders WHERE status = 'Pending'")
        pending_orders = cursor.fetchone()["count"]

        # Completed Orders
        cursor.execute("SELECT COUNT(*) as count FROM orders WHERE status = 'Completed'")
        completed_orders = cursor.fetchone()["count"]

        # Today's Sales (Completed or in-progress orders, excluding Cancelled)
        cursor.execute("""
            SELECT COALESCE(SUM(total_amount), 0) as sales
            FROM orders
            WHERE date(created_at) = ? AND status != 'Cancelled'
        """, (today,))
        todays_sales = cursor.fetchone()["sales"]

        # Total Revenue (all non-cancelled orders)
        cursor.execute("SELECT COALESCE(SUM(total_amount), 0) as revenue FROM orders WHERE status != 'Cancelled'")
        total_revenue = cursor.fetchone()["revenue"]

        # Total Orders Ever
        cursor.execute("SELECT COUNT(*) as count FROM orders")
        total_orders = cursor.fetchone()["count"]

        # Order status breakdown
        cursor.execute("SELECT status, COUNT(*) as count FROM orders GROUP BY status")
        status_breakdown = {row["status"]: row["count"] for row in cursor.fetchall()}

        return {
            "todays_orders": todays_orders,
            "pending_orders": pending_orders,
            "completed_orders": completed_orders,
            "todays_sales": todays_sales,
            "total_revenue": total_revenue,
            "total_orders": total_orders,
            "status_breakdown": status_breakdown
        }
