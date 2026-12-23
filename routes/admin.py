from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, session, flash, abort
from models.admin import AdminModel
from models.food import FoodModel
from models.order import OrderModel
from models.customer import CustomerModel
from config import Config

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

def login_required(f):
    """Decorator to require admin authentication for protected routes."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("admin_id"):
            flash("Please log in to access the admin portal.", "warning")
            return redirect(url_for("admin.login", next=request.url))
        return f(*args, **kwargs)
    return decorated_function

@admin_bp.route("/")
@admin_bp.route("/dashboard")
@login_required
def dashboard():
    """Admin Dashboard with statistics and recent orders."""
    stats = OrderModel.get_dashboard_stats()
    recent_orders = OrderModel.get_all(limit=10)
    return render_template(
        "admin/dashboard.html",
        stats=stats,
        recent_orders=recent_orders,
        statuses=Config.ORDER_STATUSES,
        config=Config
    )

@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    """Admin login page with Flask session authentication."""
    if session.get("admin_id"):
        return redirect(url_for("admin.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        admin = AdminModel.get_by_username(username)
        if admin and AdminModel.verify_password(admin["password_hash"], password):
            session.clear()
            session["admin_id"] = admin["id"]
            session["admin_username"] = admin["username"]
            flash(f"Karibu, {admin['username']}! Login successful.", "success")
            next_url = request.args.get("next")
            return redirect(next_url or url_for("admin.dashboard"))
        else:
            flash("Invalid username or password. Please try again.", "danger")

    return render_template("admin/login.html", config=Config)

@admin_bp.route("/logout")
def logout():
    """Log out admin and clear session."""
    session.clear()
    flash("You have been securely logged out.", "info")
    return redirect(url_for("admin.login"))

@admin_bp.route("/orders")
@login_required
def orders():
    """Admin Order Management with status filtering and search."""
    status_filter = request.args.get("status", "All")
    search_query = request.args.get("search", "").strip()

    all_orders = OrderModel.get_all(
        status=status_filter if status_filter != "All" else None,
        search=search_query if search_query else None,
        limit=100
    )

    return render_template(
        "admin/orders.html",
        orders=all_orders,
        statuses=Config.ORDER_STATUSES,
        current_status=status_filter,
        search_query=search_query,
        config=Config
    )

@admin_bp.route("/orders/<int:order_id>")
@login_required
def order_detail(order_id):
    """View detailed customer and item breakdown for an order."""
    from services.sms_service import SMSService

    order = OrderModel.get_by_id(order_id)
    if not order:
        flash("Order not found.", "danger")
        return redirect(url_for("admin.orders"))

    sms_logs = SMSService.get_logs(order_id=order_id)

    return render_template(
        "admin/order_detail.html",
        order=order,
        sms_logs=sms_logs,
        statuses=Config.ORDER_STATUSES,
        config=Config
    )

@admin_bp.route("/orders/<int:order_id>/update-status", methods=["POST"])
@login_required
def update_order_status(order_id):
    """Update order status from standard form submit."""
    new_status = request.form.get("status")
    try:
        OrderModel.update_status(order_id, new_status)
        flash(f"Order #{order_id} status updated to '{new_status}'.", "success")
    except ValueError as e:
        flash(str(e), "danger")

    next_page = request.referrer or url_for("admin.orders")
    return redirect(next_page)

@admin_bp.route("/orders/<int:order_id>/update-payment", methods=["POST"])
@login_required
def update_payment(order_id):
    """Update order payment status."""
    new_status = request.form.get("payment_status", "Paid")
    try:
        OrderModel.update_payment_status(order_id, new_status)
        flash(f"Order #{order_id} payment status set to '{new_status}'.", "success")
    except ValueError as e:
        flash(str(e), "danger")

    return redirect(request.referrer or url_for("admin.order_detail", order_id=order_id))

@admin_bp.route("/sms-logs")
@login_required
def sms_logs():
    """View customer SMS notification dispatch logs."""
    from services.sms_service import SMSService
    logs = SMSService.get_logs(limit=100)
    return render_template(
        "admin/sms_logs.html",
        logs=logs,
        config=Config
    )

@admin_bp.route("/foods")
@login_required
def foods():
    """Food management page: Add, Edit, Delete, Toggle Availability."""
    category_filter = request.args.get("category", "All")
    search_query = request.args.get("search", "").strip()

    all_foods = FoodModel.get_all(
        category=category_filter,
        available_only=False,
        search=search_query
    )
    categories = FoodModel.get_categories()

    return render_template(
        "admin/foods.html",
        foods=all_foods,
        categories=categories,
        current_category=category_filter,
        search_query=search_query,
        config=Config
    )
