"""Cuatro consultas sobre la base mercabox (datos originales, sin limpiar)."""
import os

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()
db = MongoClient(os.environ["MONGO_URI"])["mercabox"]

# Q1. Filtro y proyección: pedidos "Completado" de un cliente (solo fecha y estado)
print("--- Q1: pedidos completados de cli_15 (fecha y estado) ---")
q1 = list(db.pedidos.find(
    {"cliente_id": "cli_15", "estado": "Completado"},
    {"_id": 0, "fecha": 1, "estado": 1},
))
print(f"Total: {len(q1)} pedidos. Primeros 5:")
for doc in q1[:5]:
    print(doc)

# Q2. $unwind: 5 productos con más unidades vendidas (solo pedidos completados)
print("\n--- Q2: top 5 productos por unidades vendidas ---")
q2 = db.pedidos.aggregate([
    {"$match": {"estado": "Completado"}},
    {"$unwind": "$items"},
    {"$group": {"_id": "$items.producto_id", "unidades": {"$sum": "$items.cantidad"}}},
    {"$sort": {"unidades": -1}},
    {"$limit": 5},
    {"$lookup": {"from": "productos", "localField": "_id",
                 "foreignField": "_id", "as": "producto"}},
    {"$unwind": "$producto"},
    {"$project": {"_id": 0, "producto": "$producto.nombre", "unidades": 1}},
])
for doc in q2:
    print(doc)

# Q3. $group: total vendido por mes (pedidos completados).
# precio_unitario puede venir como texto, por eso se convierte con $toDouble.
print("\n--- Q3: total vendido por mes ---")
q3 = db.pedidos.aggregate([
    {"$match": {"estado": "Completado"}},
    {"$group": {
        "_id": {"$substrCP": ["$fecha", 0, 7]},   # "2025-06-23T..." -> "2025-06"
        "total": {"$sum": {"$sum": {"$map": {
            "input": "$items", "as": "i",
            "in": {"$multiply": ["$$i.cantidad", {"$toDouble": "$$i.precio_unitario"}]},
        }}}},
    }},
    {"$sort": {"_id": 1}},
])
for doc in q3:
    print(doc)

# Q4. $lookup: pedidos por región (se limpia espacios y mayúsculas solo para agrupar)
print("\n--- Q4: pedidos por región ---")
q4 = db.pedidos.aggregate([
    {"$lookup": {"from": "clientes", "localField": "cliente_id",
                 "foreignField": "_id", "as": "cliente"}},
    {"$unwind": "$cliente"},
    {"$group": {"_id": {"$toLower": {"$trim": {"input": "$cliente.region"}}},
                "pedidos": {"$sum": 1}}},
    {"$sort": {"pedidos": -1}},
])
for doc in q4:
    print(doc)