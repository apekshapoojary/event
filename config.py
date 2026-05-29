from pymongo import MongoClient
import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'secret123'
    MONGO_URI = os.environ.get('MONGO_URI') or 'mongodb+srv://apeksha:2127apeksha@cluster0.t2kdfkh.mongodb.net/?appName=Cluster0'
    DB_NAME = os.environ.get('DB_NAME') or 'event_db'
    FIREBASE_API_KEY = os.environ.get('FIREBASE_API_KEY') or 'AIzaSyByNC6aSVFye8rEDwFyq-IMyVawdMU_Wtk'

client = MongoClient(Config.MONGO_URI)
db = client[Config.DB_NAME]
