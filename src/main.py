import os
import json
import sys

from cv2 import split
from logger import log
from detector import Detector
from database_manager import DBManager
from config import BATCH_LIMIT, PATH_BASE

def iniciar_escaneo(use_cnn):
    dt = Detector(use_cnn=use_cnn)
    db = DBManager()
    # db = DBManager(host="localhost", port=3307)
    
    # 1. Obtener solo el número definido de fotos pendientes
    fotos = db.obtener_fotos_pendientes(BATCH_LIMIT)
    log(f"🚀 Iniciando escaneo de {len(fotos)} fotos...")

    for foto in fotos:
        try:
            # Construimos la ruta absoluta (ajustar según tu volumen de Docker)
            # Nextcloud guarda rutas relativas, ej: 'files/Photos/foto.jpg'
            user_id = foto['id'].split('::')[1]
            ruta_completa = os.path.join(PATH_BASE, user_id, foto['path'])
            
            log(f"📸 Procesando ID {foto['fileid']}: {ruta_completa}...")
            
            if not os.path.exists(ruta_completa):
                print(f"⚠️  Archivo no encontrado: {ruta_completa}")
                continue
            caras, objetos, alto, ancho = dt.procesar_foto(ruta_completa)
            
            for loc, enc in caras:
                # --- LÓGICA DE CLUSTERIZACIÓN ---
                # Buscamos en el índice local si existe alguien parecido
                cluster_id_existente, distancia = db.buscar_cluster_parecido(enc, user_id)
                
                if cluster_id_existente is not None and cluster_id_existente != -1:
                    # Ya conocemos a esta persona
                    cluster_id_a_usar = cluster_id_existente
                    confianza = distancia
                    log(f"   🔗 Coincidencia: Cluster {cluster_id_a_usar} (dist: {distancia:.2f})")
                else:
                    # 2. Persona nueva: Creamos registro oficial en Nextcloud
                    cluster_id_a_usar = db.generar_nuevo_cluster(user_id=user_id)
                    confianza = 0.0
                    log(f"   ✨ Nueva persona detectada. Creado Cluster oficial: {cluster_id_a_usar}")

                # 3. Guardamos la detección vinculada al cluster oficial
                # Esta función (que ya teníamos) guarda en MariaDB y actualiza ChromaDB
                db.guardar_deteccion(
                    file_id=foto['fileid'],
                    user_id=user_id,
                    coords=loc,
                    vector=enc,
                    cluster_id=cluster_id_a_usar,
                    threshold=confianza
                )
                

            # 2. Marcar en ia_process_status para no volver a procesarla
            db.marcar_como_procesada(foto['fileid'], len(caras))
            log(f"   ✅ Finalizado. Caras: {len(caras)} | Objetos: {len(objetos)}")
        except Exception as e:
            log(f"❌ Error con {foto.get('ruta', '?')}: {e}")
            continue  # ← Sigue con la siguiente foto

if __name__ == "__main__":
    # argumento_cnn = "--cnn" in sys.argv
    # iniciar_escaneo(use_cnn=argumento_cnn)
    iniciar_escaneo(use_cnn=True)
    log("Escaneo finalizado. Ahora puedes abrir la interfaz para corregir nombres.")
