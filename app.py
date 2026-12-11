"""Stationery Shop 73586 - cross-application REST API integration.

Our products   -> CRUD in our own database   (/api/products)
External products -> fetched from the partner's REST API by this backend (/api/external-products)
"""

import os

from flask import Flask, jsonify, render_template, request

from models import Product, add_demo_products, db
from partner_client import fetch_partner_products

# ---------- settings (can be changed with environment variables) ----------
SHOP_NAME = os.getenv("SHOP_NAME", "Stationery Shop 73586")
PARTNER_NAME = os.getenv("PARTNER_NAME", "Bookshop 72865")
PARTNER_API_URL = os.getenv("PARTNER_API_URL", "https://cross-app-bookshop-72865.onrender.com")
PARTNER_TIMEOUT = int(os.getenv("PARTNER_TIMEOUT", "15"))


def database_url():
    url = os.getenv("DATABASE_URL", "sqlite:///shop.db")  # local default: SQLite file
    # Some hosts give "postgres://", but SQLAlchemy needs "postgresql://"
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)
    return url


def validate(data):
    """Check the JSON sent by the form. Returns (clean_data, error_message)."""
    if not isinstance(data, dict):
        return None, "Send a JSON object."
    name = str(data.get("name") or "").strip()
    if not name:
        return None, "Name is required."
    try:
        price = round(float(data.get("price")), 2)
        stock = int(data.get("stock", 0))
    except (TypeError, ValueError):
        return None, "Price must be a number and stock a whole number."
    if price < 0 or stock < 0:
        return None, "Price and stock cannot be negative."
    return {
        "name": name[:120],
        "description": str(data.get("description") or "").strip()[:500],
        "price": price,
        "stock": stock,
        "category": str(data.get("category") or "Stationery").strip()[:60],
    }, None


def create_app(test_config=None):
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = database_url()
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True}
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    with app.app_context():
        try:
            db.create_all()       # creates the table if it does not exist yet
            add_demo_products()   # demo data on the very first start
        except Exception as error:  # e.g. another process created it at the same moment
            db.session.rollback()
            print("Database setup skipped:", error)

    # ------------------------------ web page ------------------------------
    @app.get("/")
    def index():
        return render_template("index.html", shop_name=SHOP_NAME, partner_name=PARTNER_NAME)

    # --------------- OUR products: public API + CRUD ----------------------
    @app.get("/api/products")
    def list_products():
        # Only OUR OWN products - never the partner's (otherwise the apps would loop).
        products = Product.query.order_by(Product.id).all()
        return jsonify([p.to_json(SHOP_NAME) for p in products])

    @app.get("/api/products/<int:product_id>")
    def get_product(product_id):
        product = db.session.get(Product, product_id)
        if product is None:
            return jsonify({"error": "Product not found"}), 404
        return jsonify(product.to_json(SHOP_NAME))

    @app.post("/api/products")
    def create_product():
        data, error = validate(request.get_json(silent=True))
        if error:
            return jsonify({"error": error}), 400
        product = Product(**data)
        db.session.add(product)
        db.session.commit()
        return jsonify(product.to_json(SHOP_NAME)), 201

    @app.put("/api/products/<int:product_id>")
    def update_product(product_id):
        product = db.session.get(Product, product_id)
        if product is None:
            return jsonify({"error": "Product not found"}), 404
        data, error = validate(request.get_json(silent=True))
        if error:
            return jsonify({"error": error}), 400
        for key, value in data.items():
            setattr(product, key, value)
        db.session.commit()
        return jsonify(product.to_json(SHOP_NAME))

    @app.delete("/api/products/<int:product_id>")
    def delete_product(product_id):
        product = db.session.get(Product, product_id)
        if product is None:
            return jsonify({"error": "Product not found"}), 404
        db.session.delete(product)
        db.session.commit()
        return "", 204

    # ------------- EXTERNAL products: from the partner's API -------------
    @app.get("/api/external-products")
    def external_products():
        return jsonify(fetch_partner_products(PARTNER_API_URL, PARTNER_NAME, PARTNER_TIMEOUT))

    # ------------------------------ extras --------------------------------
    @app.get("/api/info")
    def info():
        return jsonify({
            "app": SHOP_NAME,
            "studentId": "73586",
            "partnerStudentId": "72865",
            "partner": PARTNER_NAME,
            "partnerApiUrl": PARTNER_API_URL,
        })

    @app.get("/health")
    def health():
        return jsonify({"status": "UP"})

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=True)
