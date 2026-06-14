import chromadb
import os

# Usar la ruta relativa a la carpeta chroma_db del proyecto
ruta = "/app/chroma_db"
print(f"📂 Ruta ChromaDB: {ruta}")

client = chromadb.PersistentClient(path=ruta)
col = client.get_collection("face_index")
total = col.count()
print(f"📊 Total registros: {total}")

if total > 0:
    sample = col.get(limit=5)
    for i in range(len(sample["ids"])):
        meta = sample["metadatas"][i]
        tiene_user = "user_id" in meta
        user_val = meta.get("user_id", "❌ NO TIENE")
        file_val = meta.get("file_id", "?")
        estado = f"✅ {user_val}" if tiene_user else "❌ NO TIENE"
        print(f"  ID: {sample['ids'][i]} | user_id: {estado} | file_id: {file_val}")
    
    todos = col.get()
    con_user_belen = sum(1 for m in todos["metadatas"] if m.get("user_id")=="belen")
    con_user_tomas = sum(1 for m in todos["metadatas"] if m.get("user_id")=="tomas")
    sin_user = sum(1 for m in todos["metadatas"] if (m.get("user_id") != "belen" and m.get("user_id") != "tomas"))
    # sin_user = total - con_user_belen - con_user_tomas
    print(f"\n✅ Con user_id belen: {con_user_belen}")
    print(f"✅ Con user_id tomas: {con_user_tomas}")
    print(f"❌ Sin user_id: {sin_user}")
else:
    print("⚠️ ChromaDB vacía")