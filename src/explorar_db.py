from database_manager import DBManager

def ver_contenido():
    db = DBManager()
    
    # Obtenemos todo lo que hay en la colección
    # (ids, metadatos y embeddings)
    contenido = db.collection.get()
    
    total = len(contenido['ids'])
    print(f"\n📊 Total de registros en la base de datos: {total}")
    print("-" * 50)
    
    if total == 0:
        print("La base de datos está vacía. Revisa la carpeta de fotos.")
        return

    for i in range(total):
        face_id = contenido['ids'][i]
        metadata = contenido['metadatas'][i]
        
        nombre = metadata.get('nombre', 'Sin nombre')
        ruta = metadata.get('ruta', 'Ruta desconocida')
        objetos = metadata.get('objetos', 'Ninguno')
        
        print(f"🆔 ID: {face_id}")
        print(f"👤 Nombre: {nombre}")
        print(f"🖼️  Foto: {ruta.split('\\')[-1]}") # Solo el nombre del archivo
        print(f"📦 Objetos en la imagen: {objetos}")
        print("-" * 30)

if __name__ == "__main__":
    ver_contenido()
