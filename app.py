
import os
from flask import Flask, render_template, jsonify
from config import Config
from database import close_db, init_db, get_direct_db_connection
from seed_data import seed_database
from routes import main_bp, admin_bp, api_bp


def create_app(config_class=Config):
    """Factory to create and configure the Flask application."""

    app = Flask(__name__)
    app.config.from_object(config_class)

    # Ensure required directories exist
    if os.environ.get("VERCEL"):
        BASE_DIR = "/tmp/pawamachips"
    else:
        BASE_DIR = app.root_path

    INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
    UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")

    os.makedirs(INSTANCE_DIR, exist_ok=True)
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    app.instance_path = INSTANCE_DIR
    app.config["UPLOAD_FOLDER"] = UPLOAD_DIR

    # Register database teardown
    app.teardown_appcontext(close_db)

    # Register custom Jinja template filters
    @app.template_filter("currency")
    def format_currency(value):
        """Format number as Tanzanian Shillings: TSh 15,000"""
        try:
            return f"TSh {float(value):,.0f}"
        except (ValueError, TypeError):
            return f"TSh {value}"

    @app.template_filter("status_badge_class")
    def status_badge_class(status):
        """Map order status to CSS badge classes."""
        status_map = {
            "Pending": "badge-pending",
            "Confirmed": "badge-confirmed",
            "Preparing": "badge-preparing",
            "Ready": "badge-ready",
            "Out for Delivery": "badge-delivery",
            "Completed": "badge-completed",
            "Cancelled": "badge-cancelled"
        }
        return status_map.get(status, "badge-default")

    # Register Blueprints
    app.register_blueprint(main_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)

    # Register Error Handlers
    @app.errorhandler(404)
    def not_found_error(error):
        return render_template("404.html", config=Config), 404

    @app.errorhandler(500)
    def internal_error(error):
        return render_template("500.html", config=Config), 500

    # Auto-initialize and seed DB if not initialized
    with app.app_context():
        try:
            seed_database(app.config["DATABASE_PATH"])
        except Exception as e:
            app.logger.warning(f"Database auto-seed check: {e}")

    return app


app = create_app()


if __name__ == "__main__":
    print("=" * 60)
    print("  PAWA MACHIPS - Food Ordering & Order Management System")
    print("  Running at: http://127.0.0.1:5000")
    print("  Admin Portal: http://127.0.0.1:5000/admin")
    print("  Default Admin Login: admin / admin123")
    print("=" * 60)

    app.run(host="0.0.0.0", port=5000, debug=True)
