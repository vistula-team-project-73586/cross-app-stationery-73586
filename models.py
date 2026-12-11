"""Database model for OUR OWN products (stored only in our own database)."""

from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Product(db.Model):
    __tablename__ = "product"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.String(500), default="")
    price = db.Column(db.Numeric(10, 2), nullable=False)
    stock = db.Column(db.Integer, nullable=False, default=0)
    category = db.Column(db.String(60), default="Stationery")

    def to_json(self, supplier_name):
        """Turn one product into the shared JSON format (see docs/API-CONTRACT.md)."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description or "",
            "price": round(float(self.price), 2),
            "currency": "PLN",
            "stock": self.stock,
            "category": self.category or "",
            "supplier": supplier_name,
        }


# A few demo products, added only when the table is empty (first start).
DEMO_PRODUCTS = [
    {"name": "A5 Dotted Notebook", "description": "120 pages, 100 g/m² paper, hard cover.",
     "price": 24.99, "stock": 15, "category": "Notebooks"},
    {"name": "Gel Pen Set (10 colours)", "description": "0.5 mm gel pens in 10 colours.",
     "price": 18.50, "stock": 30, "category": "Pens"},
    {"name": "Fountain Pen", "description": "Steel nib, comes with 5 blue ink cartridges.",
     "price": 59.00, "stock": 6, "category": "Pens"},
    {"name": "Highlighter Pack", "description": "4 pastel highlighters with chisel tip.",
     "price": 12.99, "stock": 25, "category": "Markers"},
    {"name": "Bookmark Set", "description": "6 magnetic bookmarks – a perfect gift for book lovers.",
     "price": 9.99, "stock": 0, "category": "Accessories"},
]


def add_demo_products():
    if Product.query.count() == 0:
        for item in DEMO_PRODUCTS:
            db.session.add(Product(**item))
        db.session.commit()
