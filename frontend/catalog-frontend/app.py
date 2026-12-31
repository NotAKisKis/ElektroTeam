from flask import Flask, redirect, render_template

app = Flask(__name__)


@app.route("/")
def home():
    return render_template("home.html")


@app.route("/shop")
def catalog():
    return render_template("index.html")


@app.route("/product/<int:product_id>")
def product(product_id):
    return render_template("product.html", product_id=product_id)


@app.route("/account")
def account():
    return redirect("/shop")


@app.route("/staff-panel")
def admin():
    return render_template("admin.html")


if __name__ == "__main__":
    app.run(debug=True, port=5000)
