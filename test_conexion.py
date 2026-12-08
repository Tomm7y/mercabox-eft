import os
from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()
cliente = MongoClient(os.environ["MONGO_URI"])
print(cliente.admin.command("ping"))