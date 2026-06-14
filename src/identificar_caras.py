import cv2
from src.database_manager import DBManager

def etiquetar_desconocidos():
    db = DBManager()
    contenido = db.collection.get()
    
    ids = contenido['ids']
    metadatas = contenido['metadatas']
    
    # Usamos un set para no preguntar por la misma persona mil veces
    procesados = set()

    print("🔍 Buscando caras desconocidas para etiquetar...")

    for i in range(len(ids)):
        if metadatas[i]['nombre'] == "Desconocido":
            ruta_foto = metadatas[i]['ruta']
            
            # Mostrar la foto para que sepas quién es
            img = cv2.imread(ruta_foto)
            if img is None: continue
            
            # Redimensionar solo para visualización
            display_img = cv2.resize(img, (800, 600))
            cv2.imshow("¿Quien es esta persona? (Presiona cualquier tecla para escribir el nombre)", display_img)
            cv2.waitKey(1) # Forzar que se vea la ventana
            
            nuevo_nombre = input(f"\nFoto: {ruta_foto}\nEscribe el nombre para esta persona (o deja vacío para saltar): ")
            
            if nuevo_nombre.strip():
                # Actualizar el nombre en la base de datos
                db.actualizar_nombre(ids[i], nuevo_nombre)
                print(f"✅ ID {ids[i]} ahora es {nuevo_nombre}")
                
                # OPCIONAL: Podríamos actualizar todos los que se parecen a este ID 
                # pero por ahora vamos uno a uno para ser precisos.
            
            cv2.destroyAllWindows()

if __name__ == "__main__":
    etiquetar_desconocidos()
