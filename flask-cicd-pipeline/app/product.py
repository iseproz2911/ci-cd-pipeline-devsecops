from flask import Blueprint, render_template, request
from config import get_db_connection
from jinja2 import Template
 
products_bp = Blueprint('products', __name__)
 
#SSTI Basic
@products_bp.route("/products/greet", methods=["GET"])
def greet_customer():
    name = request.args.get("name", "bạn")
 
    template = Template("Xin chào khách hàng " + name + "!")
    return template.render()
#StoredXSS
@products_bp.route("/products/greet", methods=["GET"], endpoint="greet_customer_v2")
def greet_customer():
    name = request.args.get("name", "bạn")
    return render_template("greet_customer.html", name=name)
 
@products_bp.route("/products", methods=["GET"])
def products():
    search_query = request.args.get("search", "")
    conn = get_db_connection()
    cursor = conn.cursor()
 
    if search_query:
        cursor.execute("SELECT id, name, price, description FROM products WHERE name LIKE %s", (f"%{search_query}%",))
    else:
        cursor.execute("SELECT id, name, price, description FROM products")
 
    products = cursor.fetchall()
 
    cursor.close()
    conn.close()
 
    return render_template("products.html", products=products, search_query=search_query)
 
 