import os
import sqlite3
from pathlib import Path
from contextlib import contextmanager

from flask import Flask, abort, flash, redirect, render_template, request, url_for

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "inventory.db"

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "local-development-only")


# Connect to the SQLite database
def connect_db():
    conn = sqlite3.connect(
        DATABASE,
        timeout=5.0,
        isolation_level=None
    )

    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA read_uncommitted = OFF")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


# Explicit transaction management
@contextmanager
def transaction(write=False):
    conn = connect_db()

    try:
        if write:
            conn.execute("BEGIN IMMEDIATE")
        else:
            conn.execute("BEGIN")

        yield conn
        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


def init_db():
    conn = connect_db()

    try:
        conn.execute("PRAGMA journal_mode = WAL")

        conn.executescript(
            (BASE_DIR / "schema.sql").read_text(encoding="utf-8")
        )
    finally:
        conn.close()

    with transaction(write=True) as conn:
        if conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO categories (name) VALUES (?)",
                [
                    ("Electronics",),
                    ("Office Supplies",),
                    ("Furniture",),
                    ("Other",)
                ]
            )

        if conn.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 0:
            category_ids = {
                row["name"]: row["category_id"]
                for row in conn.execute("SELECT * FROM categories")
            }

            conn.executemany(
                """
                INSERT INTO products
                (name, category_id, price, quantity, description)
                VALUES (?, ?, ?, ?, ?)
                """,
                [
                    ("USB Keyboard", category_ids["Electronics"],
                     24.99, 18, "Wired keyboard"),
                    ("Monitor", category_ids["Electronics"],
                     179.99, 7, "24-inch monitor"),
                    ("Notebook", category_ids["Office Supplies"],
                     3.49, 120, "College ruled"),
                    ("Desk Chair", category_ids["Furniture"],
                     89.00, 5, "Adjustable chair")
                ]
            )


# Categories are retrieved dynamically from the database
def get_categories(conn):
    return conn.execute(
        "SELECT category_id, name FROM categories ORDER BY name"
    ).fetchall()


# Validate product form input
def parse_product(form):
    name = form.get("name", "").strip()
    description = form.get("description", "").strip()

    if not name:
        raise ValueError("Product name is required.")

    if len(name) > 150:
        raise ValueError(
            "Product name cannot exceed 150 characters."
        )

    try:
        category_id = int(form.get("category_id", ""))
        price = float(form.get("price", ""))
        quantity = int(form.get("quantity", ""))
    except (TypeError, ValueError):
        raise ValueError(
            "Category, price, and quantity must be valid numbers."
        ) from None

    if not (0 <= price < float("inf")) or quantity < 0:
        raise ValueError("Price and quantity must be nonnegative.")

    return name, category_id, price, quantity, description


# Home page: display all products
@app.route("/")
def home():
    with transaction() as conn:
        products = conn.execute(
            """
            SELECT p.product_id, p.name,
                   c.name AS category,
                   p.price, p.quantity, p.description
            FROM products AS p
            JOIN categories AS c
                ON p.category_id = c.category_id
            ORDER BY p.product_id
            """
        ).fetchall()

    return render_template("index.html", products=products)


# Requirement 1: INSERT a new product
@app.route("/products/new", methods=["GET", "POST"])
def add_product():
    with transaction(
        write=request.method == "POST"
    ) as conn:
        categories = get_categories(conn)

        if request.method == "POST":
            try:
                values = parse_product(request.form)

                if not any(
                    c["category_id"] == values[1] for c in categories
                ):
                    raise ValueError("Select a valid category.")

                conn.execute(
                    """
                    INSERT INTO products
                    (name, category_id, price, quantity, description)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    values
                )

                flash("Product added successfully.", "success")
                return redirect(url_for("home"))

            except (ValueError, sqlite3.IntegrityError) as exc:
                conn.rollback()
                flash(str(exc), "error")

        product = request.form if request.method == "POST" else None

        return render_template(
            "product_form.html",
            product=product,
            categories=categories,
            title="Add Product"
        )


# Requirement 1: UPDATE an existing product
@app.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
def edit_product(product_id):
    with transaction(
        write=request.method == "POST"
    ) as conn:
        product = conn.execute(
            "SELECT * FROM products WHERE product_id = ?",
            (product_id,)
        ).fetchone()

        if product is None:
            abort(404)

        categories = get_categories(conn)

        if request.method == "POST":
            try:
                values = parse_product(request.form)

                if not any(
                    c["category_id"] == values[1] for c in categories
                ):
                    raise ValueError("Select a valid category.")

                conn.execute(
                    """
                    UPDATE products
                    SET name = ?,
                        category_id = ?,
                        price = ?,
                        quantity = ?,
                        description = ?
                    WHERE product_id = ?
                    """,
                    (*values, product_id)
                )

                flash("Product updated successfully.", "success")
                return redirect(url_for("home"))

            except (ValueError, sqlite3.IntegrityError) as exc:
                conn.rollback()
                flash(str(exc), "error")

        form_product = (
            request.form if request.method == "POST" else product
        )

        return render_template(
            "product_form.html",
            product=form_product,
            categories=categories,
            title="Edit Product"
        )


# Requirement 1: DELETE a product
@app.post("/products/<int:product_id>/delete")
def delete_product(product_id):

    with transaction(write=True) as conn:
        result = conn.execute(
            "DELETE FROM products WHERE product_id = ?",
            (product_id,)
        )

        if result.rowcount == 0:
            abort(404)

    flash("Product deleted successfully.", "success")
    return redirect(url_for("home"))


# Validate optional price filters
def optional_float(value, label):
    if value is None or not value.strip():
        return None

    try:
        number = float(value)
    except ValueError:
        raise ValueError(f"{label} must be a number.") from None

    if not (0 <= number < float("inf")):
        raise ValueError(f"{label} must be a finite nonnegative number.")

    return number


# Validate optional quantity filters
def optional_int(value, label):
    if value is None or not value.strip():
        return None

    try:
        number = int(value)
    except ValueError:
        raise ValueError(f"{label} must be a whole number.") from None

    if number < 0:
        raise ValueError(f"{label} must be nonnegative.")

    return number


# Requirement 2: Filter products and generate a report
@app.route("/reports")
def report():
    filters = {
        key: request.args.get(key, "").strip()
        for key in (
            "category_id",
            "min_price",
            "max_price",
            "min_quantity",
            "max_quantity"
        )
    }

    with transaction() as conn:
        categories = get_categories(conn)

        sql = """
            SELECT p.product_id,
                   p.name,
                   c.name AS category,
                   p.price,
                   p.quantity,
                   (p.price * p.quantity) AS inventory_value
            FROM products AS p
            JOIN categories AS c
                ON p.category_id = c.category_id
            WHERE 1 = 1
        """

        params = []

        try:
            if filters["category_id"]:
                category_id = int(filters["category_id"])

                if not any(
                    c["category_id"] == category_id
                    for c in categories
                ):
                    raise ValueError("Select a valid category.")

                sql += " AND p.category_id = ?"
                params.append(category_id)

            filter_options = (
                ("min_price", "Minimum price",
                 "p.price", ">=", optional_float),
                ("max_price", "Maximum price",
                 "p.price", "<=", optional_float),
                ("min_quantity", "Minimum quantity",
                 "p.quantity", ">=", optional_int),
                ("max_quantity", "Maximum quantity",
                 "p.quantity", "<=", optional_int)
            )

            for key, label, column, operator, parser in filter_options:
                value = parser(filters[key], label)

                if value is not None:
                    sql += f" AND {column} {operator} ?"
                    params.append(value)

            sql += " ORDER BY p.name, p.product_id"

            rows = conn.execute(sql, params).fetchall()

        except ValueError as exc:
            flash(str(exc), "error")
            rows = []

    total_units = sum(row["quantity"] for row in rows)

    inventory_value = sum(
        row["inventory_value"] for row in rows
    )

    return render_template(
        "reports.html",
        categories=categories,
        filters=filters,
        rows=rows,
        total_units=total_units,
        inventory_value=inventory_value
    )


@app.errorhandler(sqlite3.OperationalError)
def handle_database_error(error):
    message = str(error).lower()

    if "locked" in message or "busy" in message:
        return (
            "The database is currently busy. "
            "Please try again.",
            503
        )

    app.logger.error("Database error: %s", error)
    return "A database error occurred.", 500


# Initialize database when application starts
init_db()

if __name__ == "__main__":
    app.run(debug=False)