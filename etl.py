"""ETL de MercaBox: lee mercabox, transforma con Pandas y escribe mercabox_analitica.

Uso:
    python etl.py            -> lee de Atlas (mercabox) y escribe en Atlas (mercabox_analitica)
    python etl.py --local    -> prueba sin Atlas: lee los JSON de la carpeta datos/ y solo muestra resultados

Requiere un archivo .env con:  MONGO_URI=mongodb+srv://usuario:clave@host/
"""
import json
import os
import sys
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()


def numero_pedido(serie):
    """ped_1392 -> 1392 (para ordenar de forma estable)."""
    return serie.str.extract(r"(\d+)")[0].astype(int)


def transformar(clientes, productos, pedidos):
    """Aplica T1..T6. Devuelve (pedidos_limpios, detalle_ventas, resumen)."""
    cli = pd.DataFrame(clientes).rename(columns={"_id": "cliente_id"})
    prod = pd.DataFrame(productos).rename(
        columns={"_id": "producto_id", "nombre": "producto"}
    )
    ped = pd.DataFrame(pedidos).rename(columns={"_id": "pedido_id"})
    resumen = {"pedidos_antes": len(ped)}

    # T1. Eliminar duplicados (mismo cliente_id y misma fecha). Se conserva el _id menor.
    ped = ped.sort_values("pedido_id", key=numero_pedido)
    ped = ped.drop_duplicates(subset=["cliente_id", "fecha"], keep="first")
    resumen["pedidos_despues_T1"] = len(ped)

    # T2. Normalizar la region (strip + title).
    resumen["regiones_antes"] = cli["region"].nunique()
    cli["region"] = cli["region"].str.strip().str.title()
    resumen["regiones_despues"] = cli["region"].nunique()

    # T4. Fecha de texto a fecha, y mes AAAA-MM.
    ped["fecha"] = pd.to_datetime(ped["fecha"])
    ped["mes"] = ped["fecha"].dt.strftime("%Y-%m")
    cli["fecha_registro"] = pd.to_datetime(cli["fecha_registro"])

    # T5 (parte 1). Desanidar items: un registro por item.
    items = ped[["pedido_id", "items"]].explode("items", ignore_index=True)
    items = pd.concat(
        [items[["pedido_id"]], pd.json_normalize(items["items"].tolist())], axis=1
    )
    resumen["items_total"] = len(items)

    # T3. precio_unitario a numero.
    resumen["precios_texto_antes"] = int(
        items["precio_unitario"].map(lambda x: isinstance(x, str)).sum()
    )
    items["precio_unitario"] = pd.to_numeric(items["precio_unitario"], errors="coerce")
    resumen["precios_invalidos_despues"] = int(items["precio_unitario"].isna().sum())
    items["monto"] = items["cantidad"] * items["precio_unitario"]

    # T6 (parte 1). total del pedido = suma de cantidad x precio_unitario.
    totales = items.groupby("pedido_id")["monto"].sum().rename("total")
    ped = ped.merge(totales, on="pedido_id", how="left")

    # T5 (parte 2). Cruzar con clientes y productos.
    ped = ped.merge(
        cli[["cliente_id", "nombre", "region", "fecha_registro"]],
        on="cliente_id",
        how="left",
    ).rename(columns={"nombre": "cliente_nombre"})
    resumen["pedidos_sin_cliente"] = int(ped["cliente_nombre"].isna().sum())

    # T6 (parte 2). completado y cliente_nuevo.
    ped["completado"] = (ped["estado"] == "Completado").astype(int)
    ped["cliente_nuevo"] = (ped["fecha_registro"].dt.year == 2025).astype(int)
    ped["campana"] = ped["campana"].fillna("Sin campaña")

    pedidos_limpios = ped[
        ["pedido_id", "cliente_id", "cliente_nombre", "region", "fecha", "mes",
         "estado", "campana", "total", "completado", "cliente_nuevo"]
    ].copy()

    # detalle_ventas: un documento por item de un pedido "Completado".
    detalle = items.merge(
        pedidos_limpios[["pedido_id", "mes", "region", "campana", "estado"]],
        on="pedido_id",
        how="inner",
    )
    detalle = detalle[detalle["estado"] == "Completado"]
    detalle = detalle.merge(
        prod[["producto_id", "producto", "categoria"]], on="producto_id", how="left"
    )
    resumen["items_sin_producto"] = int(detalle["producto"].isna().sum())
    detalle = detalle[
        ["pedido_id", "mes", "region", "campana", "producto", "categoria",
         "cantidad", "precio_unitario", "monto"]
    ].reset_index(drop=True)

    resumen["pedidos_limpios"] = len(pedidos_limpios)
    resumen["detalle_ventas"] = len(detalle)
    return pedidos_limpios, detalle, resumen


def a_documentos(df):
    """DataFrame -> lista de dicts con tipos nativos de Python (aptos para MongoDB)."""
    df = df.astype(object).where(df.notna(), None)
    docs = df.to_dict("records")
    for d in docs:
        if isinstance(d.get("fecha"), pd.Timestamp):
            d["fecha"] = d["fecha"].to_pydatetime()
    return docs


def main():
    local = "--local" in sys.argv
    if local:
        carpeta = Path(__file__).parent / "datos"
        leer = lambda n: json.loads((carpeta / f"{n}.json").read_text(encoding="utf-8"))
        clientes, productos, pedidos = leer("clientes"), leer("productos"), leer("pedidos")
    else:
        uri = os.environ.get("MONGO_URI")
        if not uri:
            sys.exit("Falta MONGO_URI en el archivo .env")
        cliente = MongoClient(uri)
        origen = cliente["mercabox"]
        clientes = list(origen.clientes.find())
        productos = list(origen.productos.find())
        pedidos = list(origen.pedidos.find())

    pedidos_limpios, detalle, resumen = transformar(clientes, productos, pedidos)

    print("--- Resumen de transformaciones ---")
    for clave, valor in resumen.items():
        print(f"{clave}: {valor}")

    if local:
        print("\n(modo --local: no se escribió nada en Atlas)")
        return

    destino = cliente["mercabox_analitica"]
    for nombre, df in [("pedidos_limpios", pedidos_limpios), ("detalle_ventas", detalle)]:
        destino[nombre].delete_many({})  # reemplaza sin duplicar
        destino[nombre].insert_many(a_documentos(df))
        print(f"{nombre}: {destino[nombre].count_documents({})} documentos")


if __name__ == "__main__":
    main()