# solución de datos no relacionales MercaBox:

Evaluación Final Transversal de BDY0101 Bases de Datos No Relacionales.
Integrantes: [Tomás Benavente Muñoz] [Leslie Gonzalez Ramos]. Docente: [Matias Quinchen Ortiz] · Sección: [BDY0101 - 003V]

El proyecto carga los datos de MercaBox en MongoDB Atlas, los consulta con PyMongo, los limpia con Pandas, los publica por una API Flask y los muestra en un dashboard de Atlas Charts.

## Estructura del repositorio

mercabox-eft/
├── datos/                    JSON originales, cargar.py y agregar_pedidos.py
├── consultas.py              Q1 a Q4 sobre la base mercabox
├── crud.py                   crear, leer, actualizar y eliminar
├── etl.py                    extracción, transformación y carga a mercabox_analitica
├── api.py                    API Flask con /kpis y /top-productos
├── requirements.txt          librerías necesarias
└── README.md

## Requisitos

- Python 3, debido a que el proyecto se desarrolló con Python 3.15.2.
- Git.
- Una cuenta gratuita de MongoDB Atlas.
- Visual Studio Code (opcional).

## Paso a paso

### 1. Descargar el proyecto y crear el entorno virtual

Powershell o CMD 

git clone https://github.com/Tomm7y/mercabox-eft
cd mercabox-eft
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

Si se bloquea la activación, ejecuta una vez
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned 
Despues vuelve a activar el entorno.
Al activarse verás "(.venv)" al inicio de la línea. Se usa "python -m pip" porque algunos equipos bloquean "pip.exe".

### 2. Configurar MongoDB Atlas

1. Crea un clúster gratuito **M0** en Atlas.
2. En **Database Access**, crea un usuario con el rol **Read and write to any database** (el ETL escribe en una segunda base). Usa una contraseña solo con letras y números.
3. En **Network Access**, agrega la regla de acceso de red que permite conexiones desde cualquier IP (0.0.0.0/0).
4. En **Database → Connect → Drivers → Python**, copia la cadena de conexión y reemplaza <db_password> por la contraseña del usuario.

### 3. Guardar la cadena de conexión

Crea un archivo .env en la raíz del proyecto con esta línea:

MONGO_URI="mongodb+srv://USUARIO:CLAVE@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority"

El archivo .env está en el .gitignore y **no debe subirse al repositorio**. Los scripts consultas.py, crud.py, etl.py y api.py lo leen automáticamente.

### 4. Cargar los datos originales

cargar.py y agregar_pedidos.py no leen el archivo .env: toman la variable MONGO_URI de la terminal o la piden por teclado. Define la variable en la terminal actual:

powershell o cmd

 $env: MONGO_URI = "mongodb+srv://USUARIO:CLAVE@cluster0.xxxxx.mongodb.net/"
 cd datos
 python cargar.py
 cd ..

Resultado esperado:

clientes: 200 documentos
productos: 60 documentos
pedidos: 1525 documentos

cargar.py borra y vuelve a crear las tres colecciones de mercabox, dejando la base de datos en su estado original cada vez que se ejecuta.

### 5. (Consultas consultas.py)

powershell
python consultas.py

Ejecuta cuatro consultas sobre mercabox:

| Consulta |                                    Qué hace                                         |
|   ---    |                       ---------------------------------                             |
|    Q1    | Filtro y proyección: pedidos «Completado» del cliente cli_15 (solo fecha y estado). |
|    Q2    |                 $unwind: los 5 productos con más unidades vendidas.                 |
|    Q3    |                           $group: total vendido por mes.                            |
|    Q4    |              $lookup: pedidos por región, uniendo pedidos con clientes.             |

### 6. Operaciones CRUD (crud.py)

powershell o cmd 

python crud.py

el archivo crea el cliente cli_999, despues lo lee y actualiza el precio de prod_1 (Audífonos Bluetooth) de 42.770 a 45.000 y elimina el cliente creado. Al terminar, el precio de prod_1 queda en 45.000.

### 7. ETL con Pandas (etl.py)

powershell o cmd

python etl.py

Lee clientes, productos y pedidos de mercabox, aplica las transformaciones T1 a T6 y escribe dos colecciones en la base mercabox_analitica:

|      Colección   |                      Documentos                   |
|      ---------   |                         ---                       |
|  pedidos_limpios |                        1.500                      |
|  detalle_ventas  |                        2.103                      |

Es seguro ejecutarlo varias veces: vacía las colecciones antes de volver a llenarlas, así que no duplica datos.
Para probar las transformaciones sin conectarse a Atlas, usa python etl.py --local.

|   T   |                        Transformación                        |
|  ---  |      -------------------------------------------------       |
|  T1   | Elimina pedidos duplicados (mismo cliente_id y misma fecha). |
|  T2   |            Normaliza la región (strip y title).              |
|  T3   |         Convierte precio_unitario de texto a número.         |
|  T4   |       Convierte fecha a tipo fecha y crea mes (AAAA-MM)      |
|  T5   |     Desanida items y los une con productos y clientes.       |
|  T6   |         Calcula total, completado y cliente_nuevo.           |

### 8. API (api.py)

powershell o cmd

python api.py

Deja la API corriendo en el computador (se puede detener con Ctrl+C). Abre en el navegador:

- http://127.0.0.1:5000/kpis
- http://127.0.0.1:5000/top-productos

### 9. Dashboard en Atlas Charts

1. En Atlas, abre **Charts** y crea el dashboard **MercaBox – Panel de ventas**.
2. Agrega como fuentes de datos solo las colecciones de mercabox_analitica.
3. Crea los 9 gráficos:

| ID |  Tipo   |      Fuente     |                                      Definición                                        |
|----|---------|-----------------|----------------------------------------------------------------------------------------|
| K1 | Number  | pedidos_limpios |                    Suma de total con {"estado": "Completado"}                          |
| K2 | Number  | pedidos_limpios |                  Promedio de total con {"estado": "Completado"}                        |
| K3 | Number  | pedidos_limpios |                  Promedio de completado × 100 (campo calculado)                        |
| K4 | Number  | pedidos_limpios |                 Promedio de cliente_nuevo × 100 (campo calculado)                      |
| V1 |  Line   | detalle_ventas  |                              X: mes, Y: suma de monto                                  |
| V2 | Column  | detalle_ventas  |                           X: categoria, Y: suma de monto                               |
| V3 | Column  | detalle_ventas  |                            X: region, Y: suma de monto                                 |
| V4 | Column  | detalle_ventas  |                           X: campana, Y: suma de monto                                 |
| V5 |  Table  | pedidos_limpios | cliente_nombre, region, suma de total; solo «Completado»; orden descendente; límite 10 |

4. Agrega un filtro de dashboard por region y activa la actualización automática.

### 10. Prueba de actualización

1. Toma una captura de los KPIs del dashboard (antes).
2. Agrega 10 pedidos nuevos a mercabox.pedidos:

powershell o cmd
 $env:MONGO_URI = "mongodb+srv://USUARIO:CLAVE@cluster0.xxxxx.mongodb.net/"
 cd datos
 python agregar_pedidos.py
 cd ..

Debe mostrar pedidos: 1535 documentos. Puede ejecutarse varias veces sin duplicar pedidos.

3. Vuelve a ejecutar el ETL:

powershell o cmd
python etl.py

Debe terminar con pedidos_limpios: 1510 documentos y detalle_ventas: 2113 documentos.

4. Actualiza el dashboard y toma una captura de los KPIs (después).

|              KPI              |    Antes     |   Después    |
|-------------------------------|--------------|--------------|
|       K1 Ventas totales       | $117.482.100 | $119.065.900 |
|      K2 Ticket promedio       |   $96.376    |   $96.880    |
|     K3 Tasa de conversión     |   81,27 %    |   81,39 %    |
| K4 Pedidos de clientes nuevos |   21,67 %    |   21,72 %    |

Para volver al estado inicial, ejecuta de nuevo datos/cargar.py y luego python etl.py.