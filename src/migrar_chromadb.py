# src/migrar_chromadb.py
import os
from database_manager import DBManager

def migrar_chromadb():
    """Migra los metadatos de ChromaDB para incluir user_id en cada registro"""
    #db = DBManager()
    db = DBManager(host="192.168.1.151", port=3306)
    
    # Obtener todos los registros actuales de ChromaDB
    contenido = db.collection.get()
    total = len(contenido['ids'])
    # print(contenido)
    
    if total == 0:
        print("📭 ChromaDB está vacía. No hay nada que migrar.")
        return
    
    print(f"🔄 Migrando {total} registros de ChromaDB...")
    
    actualizados = 0
    for i, id_db_str in enumerate(contenido['ids']):
        # print(i, id_db_str)
        # print("ids: ",contenido['ids'][i])
        # print("metadatas: ",contenido['metadatas'][i])
        # Consultar MariaDB para obtener el user_id
        db.cursor.execute(
            "SELECT user_id FROM oc_recognize_face_detections WHERE id = %s", 
            (id_db_str,)
        )
        fila = db.cursor.fetchone()
        
        if fila:
            user_id = fila['user_id']
            # Actualizar metadata en ChromaDB (conservar file_id y agregar user_id)
            old_meta = contenido['metadatas'][i]
            old_meta['user_id'] = user_id
            db.collection.update(
                ids=[id_db_str],
                metadatas=[old_meta]
            )
            actualizados += 1
            if actualizados % 50 == 0:
                print(f"  ✅ {actualizados}/{total} actualizados...")

            # print("ids: ",contenido['ids'][i])
            # print("metadatas: ",contenido['metadatas'][i])
        else:
            print(f"  ⚠️  ID {id_db_str} no encontrado en MariaDB, se omite")
    
    print(f"\n✅ Migración completada: {actualizados}/{total} registros actualizados")

if __name__ == "__main__":
    print("🚀 Iniciando migración de ChromaDB...")
    migrar_chromadb()
    print("🎉 ¡Migración finalizada!")
