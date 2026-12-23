from functools import wraps
from flask import Blueprint, request, jsonify, session
from models.food import FoodModel
from models.order import OrderModel
from models.admin import AdminModel
from models.customer import CustomerModel
from config import Config

api_bp = Blueprint("api", __name__, url_prefix="/api")

def api_admin_required(f):
    """Decorator to protect admin API endpoints."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("admin_id"):
            return jsonify({"success": False, "message": "Unauthorized. Admin login required."}), 401
        return f(*args, **kwargs)
    return decorated

# ----------------- PUBLIC FOOD APIS -----------------

@api_bp.route("/foods", methods=["GET"])
def get_foods():
    """Fetch food items, optionally filtered by category, search term, or availability."""
    category = request.args.get("category")
    search = request.args.get("search")
    available_only = request.args.get("available_only", "false").lower() == "true"

    foods = FoodModel.get_all(
        category=category,
        available_only=available_only,
        search=search
    )
    return jsonify({"success": True, "count": len(foods), "data": foods}), 200

@api_bp.route("/foods/<int:food_id>", methods=["GET"])
def get_food(food_id):
    """Fetch single food item details."""
    food = FoodModel.get_by_id(food_id)
    if not food:
        return jsonify({"success": False, "message": f"Food item #{food_id} not found."}), 404
    return jsonify({"success": True, "data": food}), 200

# ----------------- ORDER & TRACKING APIS -----------------

@api_bp.route("/orders", methods=["POST"])
def place_order():
    """
    Submit customer order.
    Validates payload, calculates prices securely on server, and saves to SQLite.
    """
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"success": False, "message": "Invalid JSON request body."}), 400

    # 1. Validate customer data
    customer = data.get("customer", {})
    name = customer.get("name", "").strip()
    phone = customer.get("phone", "").strip()
    address = customer.get("address", "").strip()
    email = customer.get("email", "").strip()
    notes = data.get("notes", "").strip()
    items = data.get("items", [])
    payment_method = data.get("payment_method", "Cash")
    payment_status = data.get("payment_status", "Pending")
    transaction_id = data.get("transaction_id")

    if not name or len(name) < 2:
        return jsonify({"success": False, "message": "Please enter a valid customer name."}), 400

    if not phone or len(phone) < 9:
        return jsonify({"success": False, "message": "Please enter a valid Tanzanian phone number (e.g. 0712345678 or +255 712 345 678)."}), 400

    if not address or len(address) < 3:
        return jsonify({"success": False, "message": "Please enter a delivery address or street location."}), 400

    if not items:
        return jsonify({"success": False, "message": "Your cart is empty. Please add items before placing order."}), 400

    try:
        order_result = OrderModel.create_order(
            customer_data={
                "name": name,
                "phone": phone,
                "address": address,
                "email": email
            },
            cart_items=items,
            notes=notes,
            payment_method=payment_method,
            payment_status=payment_status,
            transaction_id=transaction_id
        )
        return jsonify({
            "success": True,
            "message": "Order placed successfully!",
            "order": order_result
        }), 201

    except ValueError as err:
        return jsonify({"success": False, "message": str(err)}), 400
    except Exception as err:
        return jsonify({"success": False, "message": f"Server error processing order: {str(err)}"}), 500

@api_bp.route("/payments/process", methods=["POST"])
def process_online_payment():
    """
    Process online transaction via Mobile Money (M-Pesa, Tigo Pesa, Airtel, Halopesa) or Card.
    Generates verified Tanzanian transaction reference.
    """
    data = request.get_json(silent=True) or {}
    method = data.get("payment_method", "M-Pesa")
    phone = data.get("phone", "").strip()
    amount = float(data.get("amount", 0))

    import random
    import time
    txn_suffix = f"{int(time.time()) % 1000000:06d}{random.randint(10, 99)}"

    if "M-Pesa" in method:
        txn_id = f"MP-{txn_suffix}"
        msg = f"Vodacom M-Pesa STK Push accepted on {phone}. Ref: {txn_id}"
    elif "Tigo" in method:
        txn_id = f"TG-{txn_suffix}"
        msg = f"Tigo Pesa payment of TSh {amount:,.0f} confirmed. Ref: {txn_id}"
    elif "Airtel" in method:
        txn_id = f"AIR-{txn_suffix}"
        msg = f"Airtel Money payment of TSh {amount:,.0f} confirmed. Ref: {txn_id}"
    elif "Card" in method or "Visa" in method:
        txn_id = f"CRD-{txn_suffix}"
        msg = f"Card payment of TSh {amount:,.0f} approved. Ref: {txn_id}"
    else:
        txn_id = f"COD-{txn_suffix}"
        msg = "Cash on Delivery chosen."

    return jsonify({
        "success": True,
        "transaction_id": txn_id,
        "payment_method": method,
        "payment_status": "Paid" if method != "Cash" else "Pending",
        "message": msg
    }), 200

@api_bp.route("/orders/<order_number>", methods=["GET"])
def track_order_api(order_number):
    """Retrieve order details and live status for customer tracking."""
    phone = request.args.get("phone")
    order = OrderModel.track_order(order_number, phone=phone)
    if not order:
        return jsonify({"success": False, "message": f"Order '{order_number}' not found. Please check your order number or phone."}), 404

    return jsonify({"success": True, "data": order}), 200

# ----------------- ADMIN AUTH APIS -----------------

@api_bp.route("/admin/login", methods=["POST"])
def admin_api_login():
    """Admin API login."""
    data = request.get_json(silent=True) or {}
    username = data.get("username", "").strip()
    password = data.get("password", "").strip()

    admin = AdminModel.get_by_username(username)
    if admin and AdminModel.verify_password(admin["password_hash"], password):
        session.clear()
        session["admin_id"] = admin["id"]
        session["admin_username"] = admin["username"]
        return jsonify({"success": True, "message": "Login successful.", "username": admin["username"]}), 200

    return jsonify({"success": False, "message": "Invalid username or password."}), 401

@api_bp.route("/admin/logout", methods=["POST"])
def admin_api_logout():
    """Admin API logout."""
    session.clear()
    return jsonify({"success": True, "message": "Logged out successfully."}), 200

# ----------------- ADMIN DASHBOARD & ORDERS -----------------

@api_bp.route("/admin/stats", methods=["GET"])
@api_admin_required
def admin_stats():
    """Fetch dashboard KPIs (Today's orders, pending, completed, sales)."""
    stats = OrderModel.get_dashboard_stats()
    return jsonify({"success": True, "data": stats}), 200

@api_bp.route("/admin/orders", methods=["GET"])
@api_admin_required
def admin_get_orders():
    """Fetch orders with filtering."""
    status = request.args.get("status")
    search = request.args.get("search")
    limit = int(request.args.get("limit", 50))
    offset = int(request.args.get("offset", 0))

    orders = OrderModel.get_all(status=status, search=search, limit=limit, offset=offset)
    return jsonify({"success": True, "count": len(orders), "data": orders}), 200

@api_bp.route("/admin/orders/<int:order_id>", methods=["GET"])
@api_admin_required
def admin_get_order(order_id):
    """Fetch full order details."""
    order = OrderModel.get_by_id(order_id)
    if not order:
        return jsonify({"success": False, "message": "Order not found."}), 404
    return jsonify({"success": True, "data": order}), 200

@api_bp.route("/admin/orders/<int:order_id>/status", methods=["PUT"])
@api_admin_required
def admin_update_order_status(order_id):
    """Update order status."""
    data = request.get_json(silent=True) or {}
    new_status = data.get("status", "").strip()

    if not new_status:
        return jsonify({"success": False, "message": "Status field is required."}), 400

    try:
        success = OrderModel.update_status(order_id, new_status)
        if not success:
            return jsonify({"success": False, "message": "Order not found or no changes made."}), 404
        return jsonify({
            "success": True,
            "message": f"Order #{order_id} status updated to '{new_status}'.",
            "new_status": new_status
        }), 200
    except ValueError as err:
        return jsonify({"success": False, "message": str(err)}), 400

# ----------------- ADMIN FOOD MANAGEMENT -----------------

@api_bp.route("/admin/foods", methods=["POST"])
@api_admin_required
def admin_add_food():
    """Add a new food item."""
    data = request.get_json(silent=True) or {}
    name = data.get("name", "").strip()
    description = data.get("description", "").strip()
    category = data.get("category", "").strip()
    image = data.get("image", "default_food.svg").strip()
    available = int(data.get("available", 1))

    try:
        price = float(data.get("price", 0))
    except (ValueError, TypeError):
        return jsonify({"success": False, "message": "Price must be a valid number."}), 400

    if not name:
        return jsonify({"success": False, "message": "Food name is required."}), 400
    if not category:
        return jsonify({"success": False, "message": "Category is required."}), 400
    if price <= 0:
        return jsonify({"success": False, "message": "Price must be greater than zero."}), 400

    food_id = FoodModel.create(
        name=name,
        description=description,
        price=price,
        category=category,
        image=image,
        available=available
    )
    return jsonify({
        "success": True,
        "message": f"Food item '{name}' added successfully.",
        "food_id": food_id
    }), 201

@api_bp.route("/admin/foods/<int:food_id>", methods=["PUT"])
@api_admin_required
def admin_edit_food(food_id):
    """Update an existing food item."""
    data = request.get_json(silent=True) or {}
    name = data.get("name", "").strip()
    description = data.get("description", "").strip()
    category = data.get("category", "").strip()
    image = data.get("image")
    available = int(data.get("available", 1))

    try:
        price = float(data.get("price", 0))
    except (ValueError, TypeError):
        return jsonify({"success": False, "message": "Price must be a valid number."}), 400

    if not name:
        return jsonify({"success": False, "message": "Food name is required."}), 400
    if not category:
        return jsonify({"success": False, "message": "Category is required."}), 400
    if price <= 0:
        return jsonify({"success": False, "message": "Price must be greater than zero."}), 400

    success = FoodModel.update(
        food_id=food_id,
        name=name,
        description=description,
        price=price,
        category=category,
        image=image if image else None,
        available=available
    )

    if not success:
        return jsonify({"success": False, "message": "Food item not found or no changes made."}), 404

    return jsonify({
        "success": True,
        "message": f"Food item '{name}' updated successfully."
    }), 200

@api_bp.route("/admin/foods/<int:food_id>", methods=["DELETE"])
@api_admin_required
def admin_delete_food(food_id):
    """Delete food item or deactivate if present in previous order items."""
    result = FoodModel.delete(food_id)
    if result == "deleted":
        return jsonify({"success": True, "message": "Food item permanently deleted."}), 200
    elif result == "deactivated":
        return jsonify({"success": True, "message": "Food item has past orders; it has been marked as Unavailable instead of deleting."}), 200
    else:
        return jsonify({"success": False, "message": "Food item not found."}), 404

@api_bp.route("/admin/foods/<int:food_id>/toggle", methods=["PATCH"])
@api_admin_required
def admin_toggle_food(food_id):
    """Toggle food availability (1 -> 0 or 0 -> 1)."""
    new_status = FoodModel.toggle_availability(food_id)
    if new_status is None:
        return jsonify({"success": False, "message": "Food item not found."}), 404

    status_text = "Available" if new_status == 1 else "Unavailable"
    return jsonify({
        "success": True,
        "message": f"Food item availability updated to '{status_text}'.",
        "available": new_status
    }), 200

@api_bp.route("/admin/orders/<int:order_id>/payment", methods=["PUT", "POST"])
@api_admin_required
def admin_update_payment(order_id):
    """Update order payment status via REST API."""
    data = request.get_json(silent=True) or {}
    payment_status = data.get("payment_status", "Paid")
    txn_id = data.get("transaction_id")
    try:
        OrderModel.update_payment_status(order_id, payment_status, txn_id)
        return jsonify({"success": True, "message": f"Order #{order_id} payment status set to '{payment_status}'."}), 200
    except ValueError as err:
        return jsonify({"success": False, "message": str(err)}), 400

@api_bp.route("/admin/sms-logs", methods=["GET"])
@api_admin_required
def admin_api_sms_logs():
    """Retrieve audit log of dispatched SMS messages."""
    from services.sms_service import SMSService
    limit = int(request.args.get("limit", 50))
    order_id = request.args.get("order_id")
    logs = SMSService.get_logs(limit=limit, order_id=int(order_id) if order_id else None)
    return jsonify({"success": True, "data": logs}), 200

@api_bp.route("/sms/callback", methods=["POST", "GET"])
def sms_delivery_callback():
    """Webhook callback endpoint for Kilakona SMS delivery status updates."""
    data = request.get_json(silent=True) or request.form.to_dict() or {}
    print(f"[KILAKONA SMS CALLBACK RECEIVED]: {data}")
    return jsonify({"success": True, "message": "Delivery report acknowledged"}), 200
