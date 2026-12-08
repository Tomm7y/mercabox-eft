"""Operaciones CRUD sobre mercabox: crear, leer, actualizar y eliminar."""
import os

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()
db = MongoClient(os.environ["MONGO_URI"])["mercabox"]

# Si quedó un cliente de una ejecución anterior que falló, se limpia
db.clientes.delete_many({"_id": "cli_999"})

# CREATE: crear un cliente nuevo
nuevo = {
    "_id": "cli_999",
    "nombre": "Cliente de Prueba",
    "email": "cliente.prueba999@correo-ejemplo.com",
    "region": "Metropolitana",
    "fecha_registro": "2025-06-30T12:00:00",
}
db.clientes.insert_one(nuevo)
print("CREATE ->", nuevo["_id"], "insertado")

# READ: leer el cliente creado
print("READ ->", db.clientes.find_one({"_id": "cli_999"}))

# UPDATE: actualizar el precio de un producto (prod_1, Audífonos Bluetooth)
antes = db.productos.find_one({"_id": "prod_1"})["precio"]
db.productos.update_one({"_id": "prod_1"}, {"$set": {"precio": 45000}})
despues = db.productos.find_one({"_id": "prod_1"})["precio"]
print(f"UPDATE -> precio de prod_1: {antes} -> {despues}")

# DELETE: eliminar el cliente creado
res = db.clientes.delete_one({"_id": "cli_999"})
print("DELETE ->", res.deleted_count, "documento eliminado")
print("Verificación:", db.clientes.find_one({"_id": "cli_999"}))  # debe ser None