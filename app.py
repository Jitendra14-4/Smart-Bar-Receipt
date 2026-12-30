
import os
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from datetime import datetime

from flask import Flask, jsonify, render_template, request

# ================= CONFIGURATION =================

BAR_NAME = os.getenv("BAR_NAME", "Night Owl Bar")

GST_RATE = Decimal("0.18")
BAR_CHARGE_RATE = Decimal("0.01")

app = Flask(__name__)

# Temporary receipt storage (no database)
receipts = []
next_receipt_id = 1


# ================= MONEY CALCULATION =================

def money(value):
    return value.quantize(
        Decimal("0.01"),
        rounding=ROUND_HALF_UP
    )


# ================= FORMAT RECEIPT =================

def as_receipt(row):
    return {
        "id": row["id"],
        "bar_name": BAR_NAME,
        "date": row["created_at"].strftime("%d-%m-%Y %I:%M %p"),
        "items": row["items"],
        "subtotal": str(row["subtotal"]),
        "gst": str(row["gst"]),
        "bar_charge": str(row["bar_charge"]),
        "total": str(row["total"])
    }


# ================= HOME PAGE =================

@app.get("/")
def home():
    return render_template(
        "index.html",
        bar_name=BAR_NAME
    )


# ================= CREATE RECEIPT =================

@app.post("/api/receipts")
def create():

    global next_receipt_id

    data = request.get_json(silent=True) or {}

    items = []
    subtotal = Decimal("0.00")

    try:
        for item in data["items"]:

            name = str(item["name"]).strip()[:60]

            amount = money(
                Decimal(str(item["amount"]))
            )

            if not name or not Decimal("0") < amount <= Decimal("100000"):
                raise ValueError

            items.append({
                "name": name,
                "amount": str(amount)
            })

            subtotal += amount

        if not 0 < len(items) <= 50:
            raise ValueError

    except (KeyError, TypeError, ValueError, InvalidOperation):
        return jsonify(
            error="Enter a valid product name and amount."
        ), 400

    gst = money(subtotal * GST_RATE)

    charge = (
        money(subtotal * BAR_CHARGE_RATE)
        if data.get("bar_charge")
        else Decimal("0.00")
    )

    total = subtotal + gst + charge

    receipt = {
        "id": next_receipt_id,
        "items": items,
        "subtotal": subtotal,
        "gst": gst,
        "bar_charge": charge,
        "total": total,
        "created_at": datetime.now()
    }

    receipts.append(receipt)
    next_receipt_id += 1

    return jsonify(as_receipt(receipt))


# ================= RECEIPT HISTORY =================

@app.get("/api/receipts")
def history():

    return jsonify([
        {
            "id": row["id"],
            "total": str(row["total"]),
            "date": row["created_at"].strftime("%d-%m-%Y %I:%M %p")
        }
        for row in reversed(receipts[-100:])
    ])


# ================= GET SINGLE RECEIPT =================

@app.get("/api/receipts/<int:rid>")
def get_one(rid):

    for row in receipts:
        if row["id"] == rid:
            return jsonify(as_receipt(row))

    return jsonify(
        error="Receipt not found."
    ), 404


# ================= RUN APPLICATION =================

if __name__ == "__main__":

    print("Starting Bar Receipt Application...")
    print("Database: Not used")
    print("Barcode / QR Code: Removed")

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
