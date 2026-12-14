from google.genai import types
from flask import Flask, render_template, request, jsonify
import sqlite3
import json
import os
from dotenv import load_dotenv
from google import genai

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.secret_key = "minimart-secret-key"

# Gemini AI connection
api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key) if api_key else None


# Database connection
def connect():
    con = sqlite3.connect("minimart.db")
    con.row_factory = sqlite3.Row
    return con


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


# Create database
def init_db():
    con = connect()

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
    con.close()


# Home page
@app.route("/")
def home():
    con = connect()

    data = con.execute(
        "SELECT * FROM products"
    ).fetchall()

    con.close()

    return render_template("index.html", products=data)


# Place order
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
        con.close()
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
    con.close()

    return jsonify(
        success=True,
        order_id=order_id,
        total=total,
        message="Your order has been placed successfully!"
    )


# REAL GEMINI AI SHOPPING ASSISTANT
@app.route("/api/assistant", methods=["POST"])
def assistant():

    data = request.get_json(silent=True) or {}
    question = data.get("message", "").strip()

    if not question:
        return jsonify(
            reply="Please enter your question."
        ), 400

    if len(question) > 1000:
        return jsonify(
            reply="Please keep your question under 1000 characters."
        ), 400

    if client is None:
        return jsonify(
            reply="Gemini API key is missing. Please check your .env file."
        ), 500

    try:

        # Get real products from database
        con = connect()

        available_products = con.execute(
            "SELECT name, category, price FROM products"
        ).fetchall()

        con.close()

        product_list = "\n".join([
            f"- {p['name']} | Category: {p['category']} | Price: Rs. {p['price']}"
            for p in available_products
        ])

        prompt = f"""
You are MiniMart's friendly AI Shopping Assistant.

Your job is to help customers choose products.

IMPORTANT RULES:
1. Only recommend products available in the store.
2. Never invent product names or prices.
3. Suggest products according to the customer's budget.
4. Explain recommendations in simple English.
5. Compare products when customers ask.
6. If no product matches the budget, explain politely.
7. Keep answers short and easy to understand.
8. Do not claim that an order has been placed.

AVAILABLE MINIMART PRODUCTS:

{product_list}

CUSTOMER QUESTION:
{question}

Give a helpful and friendly shopping recommendation.
"""

        # Generate AI response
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

        reply = response.text

        if not reply:
            reply = "Sorry, I could not generate a response. Please try again."

        return jsonify(reply=reply)

    except Exception as e:

     print("Gemini AI Error:", str(e))

    return jsonify(
            reply="Sorry, the AI assistant is temporarily unavailable. Please try again."
        ), 500


# Start website
if __name__ == "__main__":
    init_db()
    app.run(debug=True)
