from flask import Blueprint, request, redirect, url_for, make_response, render_template, session, flash

card_bp = Blueprint("card", __name__, template_folder="templates")

@card_bp.route("/save_card", methods=["GET", "POST"])
def save_card():

    if request.method == "POST":
        card_number = request.form.get("card_number", "")
        card_holder = request.form.get("card_holder", "")
        expiry_date = request.form.get("expiry_date", "")
        password = request.form.get("password", "")

        resp = make_response(redirect(url_for("card.card_info")))
        resp.set_cookie("card_number", card_number)
        resp.set_cookie("card_holder", card_holder)
        resp.set_cookie("expiry_date", expiry_date)
        resp.set_cookie("password", password)
        return resp

    return render_template("save_card.html")

@card_bp.route("/card_info")
def card_info():
    card_number = request.cookies.get("card_number", "")
    card_holder = request.cookies.get("card_holder", "")
    expiry_date = request.cookies.get("expiry_date", "")
    password = request.cookies.get("password", "")

    return f"""
    <h2>Card Info:</h2>
    <p>Holder: {card_holder}</p>
    <p>Number: {card_number}</p>
    <p>Expiry: {expiry_date}</p>
    <p>Password: {password}</p>
    """
