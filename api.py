"""API de MercaBox (Flask). Lee desde mercabox_analitica en MongoDB Atlas.

Uso:
    python api.py
Luego abre en el navegador:
    http://127.0.0.1:5000/kpis
    http://127.0.0.1:5000/top-productos
"""
import os

from dotenv import load_dotenv
from flask import Flask, jsonify
from pymongo import MongoClient

load_dotenv()

app = Flask(__name__)
app.json.ensure_ascii = False  # para que las tildes se vean bien

db = MongoClient(os.environ["MONGO_URI"])["mercabox_analitica"]


@app.get("/kpis")
def kpis():
    # K1 y K2: solo pedidos "Completado"
    completados = list(db.pedidos_limpios.aggregate([
        {"$match": {"estado": "Completado"}},
        {"$group": {"_id": None, "ventas": {"$sum": "$total"}, "ticket": {"$avg": "$total"}}},
    ]))[0]
    # K3 y K4: sobre todos los pedidos
    todos = list(db.pedidos_limpios.aggregate([
        {"$group": {"_id": None,
                    "conversion": {"$avg": "$completado"},
                    "nuevos": {"$avg": "$cliente_nuevo"}}},
    ]))[0]
    return jsonify({
        "ventas_totales": round(completados["ventas"]),
        "ticket_promedio": round(completados["ticket"]),
        "tasa_conversion_pct": round(todos["conversion"] * 100, 1),
        "pedidos_clientes_nuevos_pct": round(todos["nuevos"] * 100, 1),
    })


@app.get("/top-productos")
def top_productos():
    datos = db.detalle_ventas.aggregate([
        {"$group": {"_id": "$producto", "monto_vendido": {"$sum": "$monto"}}},
        {"$sort": {"monto_vendido": -1}},
        {"$limit": 5},
    ])
    return jsonify([
        {"producto": d["_id"], "monto_vendido": round(d["monto_vendido"])} for d in datos
    ])


if __name__ == "__main__":
    app.run(port=5000)