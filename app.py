
from flask import (
    Flask, render_template, request, jsonify,
    redirect, url_for, session, flash
)
from werkzeug.security import generate_password_hash, check_password_hash
from google.genai import types
from google import genai
from dotenv import load_dotenv
import sqlite3
import json
import os

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = "minimart-secret-key"

# Gemini connection
api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key) if api_key else None


# Database path
if os.getenv("VERCEL"):
    DB_PATH = "/tmp/minimart.db"
else:
    DB_PATH = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "minimart.db"
    )


# Products
products = [
    (1, "Wireless Headphones", "Electronics", 1499, "🎧"),
    (2, "Smart Watch", "Electronics", 2199, "⌚"),
    (3, "Bluetooth Speaker", "Electronics", 999, "🔊"),
    (4, "Cotton T-Shirt", "Fashion", 499, "👕"),
    (5, "Casual Sneakers", "Fashion", 1799, "👟"),
    (6, "Backpack", "Fashion", 899, "🎒"),
    (7, "Coffee Mug", "Home", 249, "☕"),
    (8, "Desk Lamp", "Home", 799, "💡"),
    (9, "Water Bottle", "Home", 299, "🧴"),
    (10, "Notebook Set", "Stationery", 199, "📒")
]


# Database connection
def connect():

    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row

    # Always ensure users table exists
    con.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    con.commit()

    return con


# Initialize all database tables
def init_db():

    con = connect()

    try:

        con.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY,
                name TEXT,
                category TEXT,
                price INTEGER,
                emoji TEXT
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer TEXT,
                email TEXT,
                address TEXT,
                items TEXT,
                total INTEGER
            )
        """)

        count = con.execute(
            "SELECT COUNT(*) FROM products"
        ).fetchone()[0]

        if count == 0:
            con.executemany(
                "INSERT INTO products VALUES (?, ?, ?, ?, ?)",
                products
            )

        con.commit()

    finally:
        con.close()


# Initialize database when application starts
init_db()

print("Database location:", DB_PATH)
print("MiniMart database initialized successfully!")


# HOME PAGE
@app.route("/")
def home():

    con = connect()

    try:
        data = con.execute(
            "SELECT * FROM products"
        ).fetchall()

    finally:
        con.close()

    return render_template("index.html", products=data)


# PLACE ORDER
@app.route("/api/order", methods=["POST"])
def place_order():

    data = request.get_json(silent=True) or {}

    customer = data.get("customer", "").strip()
    email = data.get("email", "").strip()
    address = data.get("address", "").strip()
    items = data.get("items", [])

    if not customer or not email or not address or not items:
        return jsonify(
            success=False,
            message="Please fill all details."
        ), 400

    con = connect()

    try:

        total = 0
        valid_items = []

        for item in items:

            product = con.execute(
                "SELECT * FROM products WHERE id=?",
                (item["id"],)
            ).fetchone()

            qty = int(item["qty"])

            if product and 0 < qty <= 20:

                total += product["price"] * qty

                valid_items.append({
                    "id": product["id"],
                    "name": product["name"],
                    "qty": qty,
                    "price": product["price"]
                })

        if not valid_items:
            return jsonify(
                success=False,
                message="Invalid cart."
            ), 400

        cursor = con.execute("""
            INSERT INTO orders
            (customer, email, address, items, total)
            VALUES (?, ?, ?, ?, ?)
        """, (
            customer,
            email,
            address,
            json.dumps(valid_items),
            total
        ))

        order_id = cursor.lastrowid
        con.commit()

        return jsonify(
            success=True,
            order_id=order_id,
            total=total,
            message="Your order has been placed successfully!"
        )

    finally:
        con.close()


# GEMINI AI ASSISTANT
@app.route("/api/assistant", methods=["POST"])
def assistant():

    data = request.get_json(silent=True) or {}
    question = data.get("message", "").strip()

    if not question:
        return jsonify(reply="Please enter your question."), 400

    if len(question) > 1000:
        return jsonify(
            reply="Please keep your question under 1000 characters."
        ), 400

    if client is None:
        return jsonify(
            reply="Gemini API key is missing."
        ), 500

    try:

        con = connect()

        try:
            available_products = con.execute(
                "SELECT name, category, price FROM products"
            ).fetchall()
        finally:
            con.close()

        product_list = "\n".join([
            f"- {p['name']} | Category: {p['category']} | Price: Rs. {p['price']}"
            for p in available_products
        ])

        prompt = f"""
You are MiniMart's friendly AI Shopping Assistant.

Rules:
1. Recommend only available products.
2. Never invent product names or prices.
3. Suggest products according to budget.
4. Use simple English.
5. Keep answers short.

AVAILABLE PRODUCTS:
{product_list}

CUSTOMER QUESTION:
{question}
"""

        response = client.models.generate_content(
            model="gemini-3.8-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                thinking_config=types.ThinkingConfig(
                    thinking_level="LOW"
                ),
                max_output_tokens=120
            )
        )

        return jsonify(
            reply=response.text or "Please try again."
        )

    except Exception as e:

        print("Gemini AI Error:", str(e))

        return jsonify(
            reply="AI assistant is temporarily unavailable."
        ), 500


# USER REGISTRATION
@app.route("/register", methods=["GET", "POST"])
def register():

    con = connect()

    try:

        if request.method == "POST":

            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")

            if not name or not email or len(password) < 6:

                flash(
                    "Please fill all fields. Password must be at least 6 characters."
                )

                return redirect(url_for("register"))

            try:

                con.execute("""
                    INSERT INTO users (name, email, password)
                    VALUES (?, ?, ?)
                """, (
                    name,
                    email,
                    generate_password_hash(password)
                ))

                con.commit()

                flash("Account created! Please login.")
                return redirect(url_for("login"))

            except sqlite3.IntegrityError:

                flash("Email already registered.")
                return redirect(url_for("register"))

        return render_template("register.html")

    finally:
        con.close()


# USER LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        con = connect()

        try:
            user = con.execute(
                "SELECT * FROM users WHERE email = ?",
                (email,)
            ).fetchone()

        finally:
            con.close()

        if user and check_password_hash(user["password"], password):

            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]

            return redirect(url_for("home"))

        flash("Invalid email or password.")

    return render_template("login.html")


# USER LOGOUT
@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("home"))


# RUN APPLICATION
if __name__ == "__main__":
    app.run(debug=True)
