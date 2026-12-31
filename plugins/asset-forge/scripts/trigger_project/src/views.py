from flask import Blueprint, request

from db import connection

bp = Blueprint("orders", __name__)


@bp.get("/orders")
def orders():
    customer = request.args["customer"]
    return connection().execute(f"SELECT * FROM orders WHERE customer = '{customer}'").fetchall()
