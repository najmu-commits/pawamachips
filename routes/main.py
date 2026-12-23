from flask import Blueprint, render_template, request, abort, current_app
from models.food import FoodModel
from models.order import OrderModel
from config import Config

main_bp = Blueprint("main", __name__)

@main_bp.route("/")
def index():
    """Home page with hero, popular foods, about, and contact."""
    popular_foods = FoodModel.get_popular(limit=6)
    categories = FoodModel.get_categories()
    return render_template(
        "index.html",
        popular_foods=popular_foods,
        categories=categories,
        config=Config
    )

@main_bp.route("/menu")
def menu():
    """Menu page with category filtering and search."""
    selected_category = request.args.get("category", "All")
    search_query = request.args.get("search", "").strip()

    categories = FoodModel.get_categories()
    foods = FoodModel.get_all(
        category=selected_category,
        available_only=False, # Show unavailable with badge
        search=search_query
    )

    return render_template(
        "menu.html",
        foods=foods,
        categories=categories,
        selected_category=selected_category,
        search_query=search_query,
        config=Config
    )

@main_bp.route("/food/<int:food_id>")
def food_details(food_id):
    """Food details page."""
    food = FoodModel.get_by_id(food_id)
    if not food:
        abort(404)

    # Get related foods from the same category
    related_foods = [f for f in FoodModel.get_all(category=food["category"]) if f["id"] != food_id][:3]

    return render_template(
        "food_details.html",
        food=food,
        related_foods=related_foods,
        config=Config
    )

@main_bp.route("/cart")
def cart():
    """Full shopping cart page."""
    return render_template("cart.html", config=Config)

@main_bp.route("/checkout")
def checkout():
    """Checkout page with customer info form."""
    return render_template("checkout.html", config=Config)

@main_bp.route("/order-confirmation/<order_number>")
def order_confirmation(order_number):
    """Order confirmation receipt page."""
    order = OrderModel.get_by_number(order_number)
    if not order:
        abort(404)

    return render_template(
        "confirmation.html",
        order=order,
        config=Config
    )

@main_bp.route("/track")
@main_bp.route("/track/<order_number>")
def track(order_number=None):
    """Customer order tracking page."""
    order = None
    not_found = False

    if order_number:
        order = OrderModel.get_by_number(order_number)
        if not order:
            not_found = True

    return render_template(
        "track.html",
        order=order,
        order_number=order_number,
        not_found=not_found,
        config=Config
    )
