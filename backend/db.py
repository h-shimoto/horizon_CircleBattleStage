import firebase_admin
from firebase_admin import credentials, firestore

cred = credentials.Certificate("serviceAccountKey.json")  # 鍵を読み込む
firebase_admin.initialize_app(cred)                       # 鍵でFirebaseにつなぐ
db = firestore.client()                                   # Firestoreの入り口