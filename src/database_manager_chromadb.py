import chromadb
from config import DB_PATH

class DBManager:
    def __init__(self):
        self.client = chromadb.PersistentClient(path=DB_PATH)
        self.collection = self.client.get_or_create_collection(name="family_assets")

    def guardar_cara(self, face_id, encoding, metadata):
        self.collection.add(
            ids=[face_id],
            embeddings=[encoding.tolist()],
            metadatas=[metadata]
        )

    def buscar_por_similitud(self, encoding):
        return self.collection.query(
            query_embeddings=[encoding.tolist()],
            n_results=1
        )

    def actualizar_nombre(self, face_id, nuevo_nombre):
        self.collection.update(ids=[face_id], metadatas=[{"nombre": nuevo_nombre}])
