from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash


# =========================
# SECURITY LOGGING
# =========================

def log_security_event(event, username=None):

    connection = sqlite3.connect("ecommerce.db")
    cursor = connection.cursor()

    cursor.execute(
        """
        INSERT INTO security_logs (event, username, ip_address)
        VALUES (?, ?, ?)
        """,
        (
            event,
            username,
            request.remote_addr
        )
    )

    connection.commit()
    connection.close()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")

app = Flask(__name__, template_folder=TEMPLATE_DIR)
app.secret_key = "my_secret_key"

# =========================
# HOME
# =========================

@app.route("/")
def home():
    return render_template("index.html")


# =========================
# PRODUCTS
# =========================

@app.route("/products")
def products():

    products = [
        {"id": 1, "name": "Laptop", "price": 50000},
        {"id": 2, "name": "Headphones", "price": 2000},
        {"id": 3, "name": "Smart Watch", "price": 3000},
        {"id": 4, "name": "Smart Phone", "price": 25000}
    ]

    return render_template("product.html", products=products)


# =========================
# LOGIN
# =========================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"].strip()
        password = request.form["password"]

        connection = sqlite3.connect("ecommerce.db")
        cursor = connection.cursor()

        cursor.execute(
            "SELECT username, password_hash FROM users WHERE username = ?",
            (username,)
        )

        user = cursor.fetchone()

        connection.close()

        # Successful login
        if user and check_password_hash(user[1], password):

            session["username"] = user[0]

            log_security_event(
                "Successful login",
                username
            )

            return redirect(url_for("dashboard"))

        # Failed login
        log_security_event(
            "Failed login attempt",
            username
        )

        return "Invalid username or password"

    return render_template("login.html")

# =========================
# DASHBOARD
# =========================

@app.route("/dashboard")
def dashboard():

    if "username" not in session:
        return redirect(url_for("login"))

    return render_template(
        "dashboard.html",
        username=session["username"]
    )


# =========================
# REGISTER
# =========================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form["username"].strip()
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        # Input validation
        if len(username) < 3:
            return "Username must contain at least 3 characters"

        if "@" not in email or "." not in email:
            return "Please enter a valid email address"

        if len(password) < 6:
            return "Password must contain at least 6 characters"

        # Hash password
        password_hash = generate_password_hash(password)

        connection = sqlite3.connect("ecommerce.db")
        cursor = connection.cursor()

        # Check duplicate username/email
        cursor.execute(
            "SELECT id FROM users WHERE username = ? OR email = ?",
            (username, email)
        )

        existing_user = cursor.fetchone()

        if existing_user:
            connection.close()
            return "Username or email already exists"

        # Insert user
        cursor.execute(
            """
            INSERT INTO users (username, email, password_hash)
            VALUES (?, ?, ?)
            """,
            (username, email, password_hash)
        )

        connection.commit()
        connection.close()

        session["username"] = username

        log_security_event(
            "User registered successfully",
            username
        )

        return redirect(url_for("dashboard"))

    return render_template("register.html")
# =========================
# ADD TO CART
# =========================

@app.route("/add_to_cart/<int:product_id>")
def add_to_cart(product_id):

    products = {
        1: {"name": "Laptop", "price": 50000},
        2: {"name": "Headphones", "price": 2000},
        3: {"name": "Smart Watch", "price": 3000},
        4: {"name": "Smart Phone", "price": 25000}
    }

    product = products.get(product_id)

    if product:

        cart = session.get("cart", [])

        # Check whether product is already in cart
        for item in cart:

            if item["name"] == product["name"]:

                item["quantity"] = item.get("quantity", 1) + 1

                session["cart"] = cart

                return redirect(url_for("cart"))

        # Add new product
        product["quantity"] = 1

        cart.append(product)

        session["cart"] = cart

    return redirect(url_for("cart"))


# =========================
# CART
# =========================

@app.route("/cart")
def cart():

    cart = session.get("cart", [])

    total = sum(
        item["price"] * item.get("quantity", 1)
        for item in cart
    )

    return render_template(
        "cart.html",
        cart=cart,
        total=total
    )
# CHECKOUT
@app.route("/checkout", methods=["GET", "POST"])
def checkout():

    cart = session.get("cart", [])

    if not cart:
        return redirect(url_for("cart"))

    total = sum(
        item["price"] * item.get("quantity", 1)
        for item in cart
    )

    if request.method == "POST":

        name = request.form["name"]
        address = request.form["address"]

        session["order_name"] = name
        session["order_address"] = address
        session["order_total"] = total

        return redirect(url_for("order_success"))

    return render_template(
        "checkout.html",
        cart=cart,
        total=total
    )


# ORDER SUCCESS
@app.route("/order_success")
def order_success():

    name = session.get("order_name")
    address = session.get("order_address")
    total = session.get("order_total")

    if not name:
        return redirect(url_for("home"))

    # Clear cart after order
    session.pop("cart", None)

    return render_template(
        "order_success.html",
        name=name,
        address=address,
        total=total
    )


# =========================
# INCREASE QUANTITY
# =========================

@app.route("/increase/<int:index>")
def increase(index):

    cart = session.get("cart", [])

    if 0 <= index < len(cart):

        cart[index]["quantity"] = cart[index].get("quantity", 1) + 1

        session["cart"] = cart

    return redirect(url_for("cart"))


# =========================
# DECREASE QUANTITY
# =========================

@app.route("/decrease/<int:index>")
def decrease(index):

    cart = session.get("cart", [])

    if 0 <= index < len(cart):

        quantity = cart[index].get("quantity", 1)

        if quantity > 1:

            cart[index]["quantity"] = quantity - 1

        else:

            cart.pop(index)

        session["cart"] = cart

    return redirect(url_for("cart"))


# =========================
# REMOVE FROM CART
# =========================

@app.route("/remove_from_cart/<int:index>")
def remove_from_cart(index):

    cart = session.get("cart", [])

    if 0 <= index < len(cart):

        cart.pop(index)

        session["cart"] = cart

    return redirect(url_for("cart")) 

# CLEAR CART
@app.route("/clear_cart")
def clear_cart():
    session.pop("cart", None)
    return redirect(url_for("cart"))



# =========================
# LOGOUT
# =========================

@app.route("/logout")
def logout():

    username = session.get("username")

    if username:
        log_security_event(
            "User logged out",
            username
        )

    session.clear()

    return redirect(url_for("login"))
    session.clear()

    return redirect(url_for("home"))


# =========================
# RUN APPLICATION
# =========================

if __name__ == "__main__":
    app.run(debug=True)



# =========================
# SECURITY LOGGING
# =========================

def log_security_event(event, username=None):
    connection = sqlite3.connect("ecommerce.db")
    cursor = connection.cursor()

    cursor.execute(
        """
        INSERT INTO security_logs (event, username, ip_address)
        VALUES (?, ?, ?)
        """,
        (
            event,
            username,
            request.remote_addr
        )
    )

    connection.commit()
    connection.close()