from flask import Flask, render_template, request, redirect, url_for, session
from werkzeug.security import generate_password_hash, check_password_hash
from pymongo import MongoClient
import oracledb
from datetime import datetime
app = Flask(__name__)
app.secret_key = "bakery_secret"

# ---------- MongoDB ----------
mongo_client = MongoClient("mongodb://localhost:27017/")
mongo_db = mongo_client["BakeryNoSQL"]
users_collection = mongo_db["users"]
reviews_col = mongo_db["ProductReviews"]

# ---------- Oracle ----------
def get_oracle_connection():
    return oracledb.connect(
        user="BAKERY",               # <--- New project user
        password="bakery123",        # <--- New password
        host="192.168.243.1",
        port=1521,
        service_name="XEPDB1"
    )

# Helper function to fetch all suppliers
def get_suppliers():
    conn = get_oracle_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT SupplierID, SupplierName FROM Suppliers ORDER BY SupplierName")
    suppliers = cursor.fetchall()
    cursor.close()
    conn.close()
    return suppliers
# ------------------ Home Route ------------------
# Replace your current @app.route("/") with this:
@app.route("/")
def home():
    # This ignores if you are already logged in and forces the login screen
    return redirect("/login")

# ------------------ Signup ------------------
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])
        
        # LOCKDOWN: Force every web signup to be a 'customer'
        role = "customer" 

        if users_collection.find_one({"email": email}):
            return "Email already exists!"
            
        users_collection.insert_one({
            "name": name, 
            "email": email, 
            "password": password, 
            "role": role
        })
        return redirect("/login")
    return render_template("signup.html")

# ------------------ Login ------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        user = users_collection.find_one({"email": email})

        if user and check_password_hash(user["password"], password):
            session["user_name"] = user["name"]
            session["user_role"] = user["role"]

            if user["role"] == "admin":
                return redirect("/admin/products")
            return redirect("/products")

        # 🔴 FIX IS HERE
        return render_template("login.html", error="Invalid email or password")

    return render_template("login.html")


# ------------------ Logout ------------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

# ------------------ Customer Products ------------------
@app.route("/products")
def products():
    if "user_role" not in session:
        return redirect("/login")

    conn = get_oracle_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT ProductID, ProductName, Price FROM Products"
    )

    products = cursor.fetchall()
    cursor.close()
    conn.close()

    return render_template("products.html", products=products)


# ------------------ Admin Products (with Search) ------------------
@app.route("/admin/products")
def admin_products():
    if "user_role" not in session or session["user_role"] != "admin":
        return "Access denied", 403

    # Check for search query in the URL (e.g., ?query=bread)
    search_query = request.args.get('query')
    
    conn = get_oracle_connection()
    cursor = conn.cursor()
    
    sql_query = "SELECT ProductID, ProductName, Price, SupplierID FROM Products"
    bind_vars = {}
    
    if search_query:
        # If a query exists, construct the WHERE clause
        # The UPPER() function makes the search case-insensitive
        # The LIKE operator uses the % wildcard for partial matching
        sql_query += " WHERE UPPER(ProductName) LIKE :q OR ProductID = :q_exact"
        # Store the query for use in the database call
        bind_vars['q'] = '%' + search_query.upper() + '%'
        bind_vars['q_exact'] = search_query # Check for exact ID match (case-sensitive GUID)
    
    try:
        # Execute the query, passing bind_vars if they exist
        cursor.execute(sql_query, bind_vars)
        products = cursor.fetchall()
        
    except oracledb.Error as e:
        print(f"Database Error during product search: {e}")
        conn.close()
        return f"Database error occurred: {e}", 500
        
    cursor.close()
    conn.close()
    
    return render_template("admin_products.html", products=products)

# ------------------ Add Product (with Supplier Dropdown) ------------------
@app.route("/admin/product/add", methods=["GET", "POST"])
def add_product():
    if "user_role" not in session or session["user_role"] != "admin":
        return "Access denied", 403
    
    # 1. Fetch the list of suppliers for the dropdown on both GET and POST requests
    suppliers = get_suppliers()

    if request.method == "POST":
        name = request.form["name"]
        price = float(request.form["price"])
        # The form now sends the SupplierID directly from the dropdown value
        supplier_id = int(request.form["supplier_id"]) 

        conn = get_oracle_connection()
        cursor = conn.cursor()

        try:
            cursor.callproc("AddProduct", [name, price, supplier_id])
        except oracledb.Error as e:
            print(f"Database Error: {e}")
            conn.close()
            # If an error occurs, render the form again with the error message and the supplier list
            return render_template("add_product.html", suppliers=suppliers, error=f"Database error occurred: {e}")

        cursor.close()
        conn.close()
        return redirect("/admin/products")

    # For GET request, pass the suppliers list to the template
    return render_template("add_product.html", suppliers=suppliers)
    return render_template("add_product.html")

# ------------------ Delete Product ------------------
# FIX: Changed <int:id> to <string:id> to handle the SYS_GUID (VARCHAR2) value
@app.route("/admin/product/delete/<string:id>", methods=["POST"])
def delete_product(id):
    if "user_role" not in session or session["user_role"] != "admin":
        return "Access denied", 403

    conn = get_oracle_connection()
    cursor = conn.cursor()
    
    try:
        # The ID is already a string, so we pass it directly
        # Bind variable :1 prevents SQL injection
        cursor.execute("DELETE FROM Products WHERE ProductID = :1", (id,))
        conn.commit()
    except oracledb.Error as e:
        # Log and show error if delete fails (e.g., due to Foreign Key violation)
        print(f"Database Error on Delete: {e}")
        conn.close()
        return f"Database error occurred during deletion: {e}", 500

    cursor.close()
    conn.close()
    return redirect("/admin/products")
# ------------------ Edit Product - GET (Display Form) ------------------
@app.route("/admin/product/edit/<string:id>", methods=["GET"])
def edit_product(id):
    if "user_role" not in session or session["user_role"] != "admin":
        return "Access denied", 403

    conn = get_oracle_connection()
    cursor = conn.cursor()
    
    try:
        # Fetch the current product data using the string ID
        cursor.execute(
            "SELECT ProductID, ProductName, Price, SupplierID FROM Products WHERE ProductID = :1", 
            (id,)
        )
        product = cursor.fetchone()
    except oracledb.Error as e:
        print(f"Database Error on Fetching Product: {e}")
        conn.close()
        return f"Database error occurred: {e}", 500
    
    cursor.close()
    conn.close()
    
    if product is None:
        return "Product not found", 404
    
    # Render a new template for editing
    return render_template("edit_product.html", product=product)

# ------------------ Edit Product - POST (Submit Update) ------------------
@app.route("/admin/product/edit/<string:id>", methods=["POST"])
def update_product(id):
    if "user_role" not in session or session["user_role"] != "admin":
        return "Access denied", 403

    # 1. Get updated data from the form
    name = request.form["name"]
    price = float(request.form["price"])
    supplier_id = int(request.form["supplier_id"]) # Must be an INT for the database column

    conn = get_oracle_connection()
    cursor = conn.cursor()

    try:
        # 2. Execute UPDATE query using bind variables
        cursor.execute(
            """
            UPDATE Products 
            SET ProductName = :name, Price = :price, SupplierID = :supplier_id 
            WHERE ProductID = :id
            """,
            {
                "name": name,
                "price": price,
                "supplier_id": supplier_id,
                "id": id 
            }
        )
        conn.commit()
    except oracledb.Error as e:
        print(f"Database Error on Update: {e}")
        conn.close()
        return f"Database error occurred during update: {e}", 500

    cursor.close()
    conn.close()
    return redirect("/admin/products")

# ------------------ Single Product View (Customer) ------------------
# ------------------ Single Product View (Customer) ------------------
@app.route("/product/<string:id>", methods=["GET", "POST"])
def view_product(id):
    if "user_role" not in session:
        return redirect("/login")
    
    # 1. FETCH PRODUCT DETAILS (MUST HAPPEN BEFORE POST OR GET LOGIC)
    conn = get_oracle_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            "SELECT ProductID, ProductName, Price FROM Products WHERE ProductID = :1", (id,)
        )
        product = cursor.fetchone() # <--- 'product' is defined here
    except oracledb.Error as e:
        print(f"Oracle Error fetching product: {e}")
        conn.close()
        return "Database error fetching product details.", 500

    cursor.close()
    conn.close()

    if product is None:
        return "Product not found", 404
        
    reviews_list = [] # Initialize list to avoid NameError if no reviews are found
    
    # 2. Handle New Review Submission (POST)
    if request.method == "POST":
        review_text = request.form.get("review_text")
        rating = int(request.form.get("rating"))
        
        # Insert the review into MongoDB
        reviews_col.insert_one({
            "product_id": id,
            "user_name": session.get("user_name"),
            "review": review_text,
            "rating": rating,
            "date": datetime.now()
        })
        # Redirect back to GET to prevent form resubmission
        return redirect(url_for('view_product', id=id)) 
    
    # 3. Fetch Existing Reviews from MongoDB (GET)
    mongo_cursor = reviews_col.find({"product_id": id}).sort("date", -1) 
    reviews_list = list(mongo_cursor) # FIX: Convert Cursor to List
    
    # 4. Render Template
    # 'product' and 'reviews_list' are guaranteed to be defined here.
    return render_template("product_detail.html", product=product, reviews=reviews_list)

# ------------------ Shopping Cart Management ------------------
@app.route("/cart/add/<string:id>", methods=["POST"])
def add_to_cart(id):
    if "user_role" not in session:
        return redirect(url_for('login'))
    
    # Check if the cart exists in the session. If not, create it.
    if 'cart' not in session:
        session['cart'] = {}
    
    # The session data is immutable, so we make a copy to modify it
    cart = session.get('cart', {}) 

    # We only store the ProductID and Quantity
    
    # Check if the product is already in the cart
    if id in cart:
        # Increase the quantity
        cart[id]['quantity'] += 1
    else:
        # Fetch the product name and price from Oracle to display in the cart
        conn = get_oracle_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT ProductName, Price FROM Products WHERE ProductID = :1", (id,))
        product_info = cursor.fetchone()
        cursor.close()
        conn.close()

        if product_info is None:
            return "Product not found", 404
        
        # Add the new product to the cart with quantity 1
        cart[id] = {
            'name': product_info[0],
            'price': float(product_info[1]),
            'quantity': 1
        }
    
    # Update the session with the modified cart data
    session['cart'] = cart
    
    # Redirect the user back to the product list or detail page
    # A simple redirect to the product list for now:
    return redirect(url_for('products'))

# ------------------ Remove Item from Cart ------------------
@app.route("/cart/remove/<string:id>")
def remove_from_cart(id):
    if "user_role" not in session:
        return redirect(url_for('login'))
    
    cart = session.get('cart', {})

    # Check if the product ID is in the cart
    if id in cart:
        # We need to modify the session data
        del cart[id]
        
        # Update the session with the modified cart data
        session['cart'] = cart
    
    # Redirect back to the cart view page
    return redirect(url_for('view_cart'))

# ------------------ REAL CHECKOUT: Save Order to Oracle ------------------
@app.route("/checkout")
def checkout():
    if "user_role" not in session:
        return redirect(url_for('login'))
    
    cart = session.get('cart', {})
    if not cart:
        return redirect(url_for('view_cart')) 

    # --- 1. PREPARE DATA ---
    total_amount = sum(item['price'] * item['quantity'] for item in cart.values())
    
    # 🔴 ASSUMPTION: We must have the CustomerID for the order.
    # We will use the hardcoded ID '1' for now, but in a real app, 
    # you would fetch this from your MongoDB user record and store it in the session.
    customer_oracle_id = 1 

    conn = get_oracle_connection()
    cursor = conn.cursor()
    
    try:
        # --- 2. INSERT MASTER ORDER (ORDERS TABLE) ---
        # Get the next value for the OrderID, assuming you have an ORDERS_SEQ sequence 
        # OR you can let the IDENTITY column handle it if you used that setup.
        # Since your original table had a simple NUMBER PK, let's use IDENTITY or a Sequence.
        
        # Method 1: Get the next OrderID (Assuming an Orders_Seq exists or use a query to get MAX ID)
        cursor.execute("SELECT MAX(OrderID) FROM Orders")
        last_id = cursor.fetchone()[0] or 0
        new_order_id = last_id + 1
        
        cursor.execute(
            """
            INSERT INTO Orders (OrderID, CustomerID, TotalAmount, OrderDate) 
            VALUES (:oid, :cid, :total, SYSDATE) 
            """,
            {'oid': new_order_id, 'cid': customer_oracle_id, 'total': total_amount}
        )

        # --- 3. INSERT ORDER ITEMS (ORDERITEMS TABLE - using your existing name) ---
        for product_id, item in cart.items():
            # Get next OrderItemID
            cursor.execute("SELECT MAX(OrderItemID) FROM OrderItems")
            last_item_id = cursor.fetchone()[0] or 0
            new_item_id = last_item_id + 1
            
            cursor.execute(
                """
                INSERT INTO OrderItems (OrderItemID, OrderID, ProductID, Quantity)
                VALUES (:oiid, :oid, :pid, :qty)
                """,
                {
                    'oiid': new_item_id,
                    'oid': new_order_id,
                    'pid': product_id, # This is the VARCHAR2(32) SYS_GUID
                    'qty': item['quantity']
                    # PriceAtPurchase is not in your original OrderItems table, so we omit it
                }
            )
        
        # --- 4. COMMIT AND CLEAR CART ---
        conn.commit()
        session.pop('cart') # Clear cart ONLY if transaction succeeds

    except oracledb.Error as e:
        conn.rollback() 
        print(f"FATAL ORACLE ORDER ERROR: {e}")
        return "Order failed due to database error. Please contact support.", 500
        
    finally:
        cursor.close()
        conn.close()

    # --- 5. RENDER CONFIRMATION ---
    return render_template("checkout_confirmation.html")

# ------------------ View Cart ------------------
@app.route("/cart")
def view_cart():
    if "user_role" not in session:
        return redirect(url_for('login'))
    
    # Get the cart dictionary from the session, defaulting to an empty dict
    cart = session.get('cart', {})
    total = 0
    
    # Calculate the total amount
    for item in cart.values():
        total += item['price'] * item['quantity']
        
    # 'cart' is a dictionary of items, and 'total' is the calculated sum
    return render_template("cart.html", cart=cart, total=total)
if __name__ == "__main__":
    app.run(debug=True)