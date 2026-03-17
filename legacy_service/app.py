from flask import Flask, jsonify
import psycopg2

app = Flask(__name__)

def get_orders():
    conn = psycopg2.connect(
        host="legacy_db",
        database="postgres",
        user="postgres",
        password="postgres"
    )
    cur = conn.cursor()
    cur.execute("SELECT * FROM orders ORDER BY order_id DESC LIMIT 10;")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

@app.route("/orders")
def orders():
    orders = get_orders()
    return jsonify([
        {
            "order_id": row[0],
            "customer_id": row[1],
            "amount": float(row[2]),
            "status": row[3],
            "created_at": str(row[4])
        } for row in orders
    ])

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8081)