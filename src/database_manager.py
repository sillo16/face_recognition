import os
import mysql.connector
import chromadb
from chromadb.config import Settings
from config import DB_HOST, DB_USER, DB_PASS, DB_NAME, TOLERANCE

class DBManager:
    def __init__(self, host=DB_HOST, user=DB_USER, password=DB_PASS, database=DB_NAME, port=3306, use_chroma=True):
        # 1. Conexión a MariaDB
        self.conn = mysql.connector.connect(
            host=host,
            user=user,
            password=password,
            database=database,
            port=port,
            use_pure=True,
        )
        self.cursor = self.conn.cursor(dictionary=True)
        # 2. Conexión a ChromaDB (El Índice que vive "dentro")
        # Usamos PersistentClient para que escriba en el volumen montado
        self.chroma_client = None
        self.collection = None
        if use_chroma:
            chroma_path = os.getenv('CHROMA_PATH', '/app/chroma_db')
            self.chroma_client = chromadb.PersistentClient(path=chroma_path)
            self.collection = self.chroma_client.get_or_create_collection(name="face_index")

    def obtener_fotos_pendientes(self, limite):
        """Busca fotos en oc_filecache que no estén en ia_process_status"""
        query = """
            SELECT f.fileid, f.path, st.id
            FROM oc_filecache f
            LEFT JOIN ia_process_status s ON f.fileid = s.file_id
            INNER JOIN oc_storages st ON f.storage = st.numeric_id
            WHERE s.file_id IS NULL
            AND (f.path LIKE '%.jpg' OR f.path LIKE '%.jpeg' OR f.path LIKE '%.png')
            AND f.path NOT LIKE '%preview%'
            and path like 'files/SubidaInstantánea/Camera%'
            LIMIT %s
        """
        # and id='home::belen'
        self.cursor.execute(query, (limite,))
        return self.cursor.fetchall()

    def marcar_como_procesada(self, file_id, caras_encontradas):
        """Actualiza nuestra tabla de control"""
        query = "INSERT INTO ia_process_status (file_id, status, faces_found) VALUES (%s, 1, %s)"
        self.cursor.execute(query, (file_id, caras_encontradas))
        self.conn.commit()

    def buscar_cluster_parecido(self, vector_nuevo, user_id):
        """Busca en el índice local y verifica que el cluster pertenezca al mismo usuario"""
        res = self.collection.query(
            query_embeddings=[vector_nuevo.tolist()],
            n_results=1,
            where={"user_id": user_id}  # ← Filtra por usuario
        )

        if res['distances'] and res['distances'][0] and res['distances'][0][0] < TOLERANCE:
            # El ID de ChromaDB es el ID de la tabla oc_recognize_face_detections
            id_db = res['ids'][0][0]
            distancia = res['distances'][0][0]

            # Verificamos que la detección y su cluster pertenezcan al mismo usuario
            self.cursor.execute("""
                SELECT d.cluster_id, c.user_id as cluster_user_id
                FROM oc_recognize_face_detections d
                LEFT JOIN oc_recognize_face_clusters c ON d.cluster_id = c.id
                WHERE d.id = %s
            """, (id_db,))
            fila = self.cursor.fetchone()
            if fila and fila['cluster_user_id'] == user_id:
                    return fila['cluster_id'], distancia

        return None, 1.0

    def guardar_deteccion(self, file_id, user_id, coords, vector, cluster_id, threshold):
        """Guarda primero en MariaDB para obtener el ID real y luego indexa en Chroma"""
        # 1. Guardar en MariaDB
        query = """
            INSERT INTO oc_recognize_face_detections 
            (user_id, file_id, x, y, width, height, face_vector, cluster_id, threshold)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        x, y, w, h = coords
        vector_list = vector.tolist()
        self.cursor.execute(query, (user_id, file_id, x, y, w, h, str(vector_list), cluster_id, threshold))
        self.conn.commit()
        
        # Obtenemos el ID autogenerado por MariaDB
        ultimo_id = str(self.cursor.lastrowid)

        # 2. Indexar en ChromaDB
        self.collection.add(
            ids=[ultimo_id],
            embeddings=[vector_list],
            metadatas=[{"file_id": file_id, "user_id": user_id}] # Solo metadatos mínimos
        )
        return ultimo_id

    def generar_nuevo_cluster(self, user_id='tomas'):
        """Crea un nuevo cluster en la tabla oficial de Nextcloud y devuelve su ID"""
        # 1. Insertamos el nuevo grupo con un título provisional
        # Buscamos el siguiente número para el título (ej: Persona 1, Persona 2...)
        query_max = """
            SELECT MAX(CAST(SUBSTRING(title, 8) AS UNSIGNED)) as max_num
            FROM oc_recognize_face_clusters
            WHERE user_id = %s AND title REGEXP '^Persona [0-9]+$'
        """
        self.cursor.execute(query_max, (user_id,))
        resultado = self.cursor.fetchone()
        siguiente_num = (resultado['max_num'] or 0) + 1
        titulo = f"Persona {siguiente_num}"

        query_insert = "INSERT INTO oc_recognize_face_clusters (title, user_id) VALUES (%s, %s)"
        self.cursor.execute(query_insert, (titulo, user_id))
        self.conn.commit()

        # 2. Devolvemos el ID que MariaDB acaba de generar
        return self.cursor.lastrowid
