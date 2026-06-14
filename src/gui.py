import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import os
import requests
from io import BytesIO
from database_manager import DBManager

# Configuración del servidor Nextcloud
NC_URL = "http://192.168.1.151:8080"
NC_USER_WEBDAV = "tomas"           # Para la URL
NC_AUTH_USER = "sillo16@gmail.com"  # Para autenticación
NC_PASS = "34frEs8.oY"

# Configuración MariaDB remota
DB_HOST = "192.168.1.151"
DB_PORT = 3306
DB_USER = "nextcloud"
DB_PASS = "Te34UY58keun"
DB_NAME = "nextcloud"


class FaceVaultApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Nextcloud Face Editor - Remote")
        self.root.geometry("1400x850")
        
        # Conectar a MariaDB (sin ChromaDB, solo consultas)
        self.db = DBManager(host=DB_HOST, port=DB_PORT,
                            user=DB_USER, password=DB_PASS,
                            database=DB_NAME, use_chroma=False)
        
        self.selected_file_id = None
        self.faces_in_current_photo = []
        self.current_image_bytes = None
        self.fotos_del_grupo = []
        self.grupos_data = []
        
        self.setup_ui()
        self.cargar_grupos()

    # ──────────────── WebDAV ────────────────
    
    def _descargar_foto(self, ruta_relativa):
        """Descarga una foto desde Nextcloud vía WebDAV."""
        ruta_webdav = ruta_relativa
        if ruta_webdav.startswith("files/"):
            ruta_webdav = ruta_webdav[len("files/"):]
        
        url = f"{NC_URL}/remote.php/dav/files/{NC_USER_WEBDAV}/{ruta_webdav}"
        resp = requests.get(url, auth=(NC_AUTH_USER, NC_PASS), timeout=30)
        resp.raise_for_status()
        return resp.content

    # ──────────────── UI SETUP ────────────────

    def setup_ui(self):
        # Panel izquierdo
        self.nav_panel = ttk.Frame(self.root, padding="10")
        self.nav_panel.pack(side="left", fill="y")
        
        ttk.Label(self.nav_panel, text="1. Grupos (Clusters)", font=('Arial', 9, 'bold')).pack()
        self.lista_grupos = tk.Listbox(self.nav_panel, width=30, height=15)
        self.lista_grupos.pack(pady=5)
        self.lista_grupos.bind('<<ListboxSelect>>', self.on_group_select)
        
        ttk.Label(self.nav_panel, text="2. Imagen en el grupo", font=('Arial', 9, 'bold')).pack()
        self.lista_fotos = tk.Listbox(self.nav_panel, width=30, height=20)
        self.lista_fotos.pack(pady=5)
        self.lista_fotos.bind('<<ListboxSelect>>', self.on_photo_select)

        # Panel central (canvas)
        self.display_panel = ttk.Frame(self.root, padding="10")
        self.display_panel.pack(side="left", fill="both", expand=True)
        
        self.canvas = tk.Canvas(self.display_panel, bg="#2e2e2e", cursor="hand2")
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>", self.on_canvas_click)

        # Panel derecho
        self.info_panel = ttk.Frame(self.root, padding="10", width=300)
        self.info_panel.pack(side="right", fill="y")
        
        ttk.Label(self.info_panel, text="Detecciones en esta foto:", font=('Arial', 10, 'bold')).pack(pady=5)
        self.tree_faces = ttk.Treeview(self.info_panel, columns=("Nombre"), show="headings", height=20)
        self.tree_faces.heading("Nombre", text="Grupo Asignado")
        self.tree_faces.pack(fill="x")
        self.tree_faces.bind('<<TreeviewSelect>>', self.on_tree_select)

    # ──────────────── GRUPOS ────────────────

    def cargar_grupos(self):
        """Obtiene los grupos de oc_recognize_face_clusters."""
        self.lista_grupos.delete(0, tk.END)
        query = "SELECT id, title FROM oc_recognize_face_clusters WHERE user_id = 'tomas' ORDER BY title ASC"
        self.db.cursor.execute(query)
        self.grupos_data = self.db.cursor.fetchall()
        
        if not self.grupos_data:
            self.lista_grupos.insert(tk.END, "(No hay grupos)")
            return
        
        for g in self.grupos_data:
            self.lista_grupos.insert(tk.END, f"{g['title']} (ID: {g['id']})")

    def on_group_select(self, event):
        """Al seleccionar un grupo, busca las fotos asociadas."""
        idx = self.lista_grupos.curselection()
        if not idx or not self.grupos_data:
            return
        cluster_id = self.grupos_data[idx[0]]['id']
        
        query = """
            SELECT DISTINCT f.fileid, f.path
            FROM oc_filecache f
            JOIN oc_recognize_face_detections d ON f.fileid = d.file_id
            WHERE d.cluster_id = %s
        """
        self.db.cursor.execute(query, (cluster_id,))
        self.fotos_del_grupo = self.db.cursor.fetchall()
        
        self.lista_fotos.delete(0, tk.END)
        if not self.fotos_del_grupo:
            self.lista_fotos.insert(tk.END, "(Sin fotos)")
            return
        
        for f in self.fotos_del_grupo:
            self.lista_fotos.insert(tk.END, os.path.basename(f['path']))

    # ──────────────── FOTOS ────────────────

    def on_photo_select(self, event):
        """Al seleccionar una foto, la descarga y muestra junto a sus detecciones."""
        idx = self.lista_fotos.curselection()
        if not idx or not self.fotos_del_grupo:
            return
        
        foto_info = self.fotos_del_grupo[idx[0]]
        self.selected_file_id = foto_info['fileid']
        
        try:
            image_bytes = self._descargar_foto(foto_info['path'])
            self.current_image_bytes = image_bytes
            self.cargar_imagen_y_caras()
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo descargar la foto:\n{e}")

    def cargar_imagen_y_caras(self):
        """Obtiene las detecciones de la foto actual de MariaDB y renderiza."""
        query = """
            SELECT d.id, d.x, d.y, d.width, d.height, c.title as nombre_grupo, d.cluster_id
            FROM oc_recognize_face_detections d
            LEFT JOIN oc_recognize_face_clusters c ON d.cluster_id = c.id
            WHERE d.file_id = %s
        """
        self.db.cursor.execute(query, (self.selected_file_id,))
        res = self.db.cursor.fetchall()
        
        self.faces_in_current_photo = []
        for r in res:
            self.faces_in_current_photo.append({
                'id': r['id'],
                'nombre': r['nombre_grupo'] if r['nombre_grupo'] else "Sin Grupo",
                'cluster_id': r['cluster_id'],
                'coords_norm': (r['x'], r['y'], r['width'], r['height'])
            })
        
        self.render_canvas()
        self.update_tree()

    # ──────────────── CANVAS / RENDER ────────────────

    def render_canvas(self):
        """Renderiza la imagen descargada y los rectángulos de las caras."""
        if self.current_image_bytes is None:
            return

        img_orig = Image.open(BytesIO(self.current_image_bytes))
        w_real, h_real = img_orig.size
        
        ratio = min(800 / w_real, 600 / h_real)
        new_size = (int(w_real * ratio), int(h_real * ratio))
        img_resized = img_orig.resize(new_size, Image.Resampling.LANCZOS)
        
        self.tk_img = ImageTk.PhotoImage(img_resized)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=self.tk_img)

        for face in self.faces_in_current_photo:
            x_n, y_n, w_n, h_n = face['coords_norm']
            
            x1 = x_n * w_real * ratio
            y1 = y_n * h_real * ratio
            x2 = (x_n + w_n) * w_real * ratio
            y2 = (y_n + h_n) * h_real * ratio
            
            self.canvas.create_rectangle(x1, y1, x2, y2, outline="cyan", width=2)
            self.canvas.create_text(x1, y1 - 10, text=face['nombre'], fill="cyan", anchor="sw")

    def update_tree(self):
        """Actualiza la tabla de detecciones en el panel derecho."""
        for item in self.tree_faces.get_children():
            self.tree_faces.delete(item)
        for face in self.faces_in_current_photo:
            self.tree_faces.insert("", "end", iid=str(face['id']), values=(face['nombre'],))

    def on_canvas_click(self, event):
        """Detecta clic sobre una cara y abre el diálogo de reasignación."""
        if self.current_image_bytes is None:
            return

        img_orig = Image.open(BytesIO(self.current_image_bytes))
        w_real, h_real = img_orig.size
        ratio = min(800 / w_real, 600 / h_real)

        for face in self.faces_in_current_photo:
            x_n, y_n, w_n, h_n = face['coords_norm']
            x1 = x_n * w_real * ratio
            y1 = y_n * h_real * ratio
            x2 = (x_n + w_n) * w_real * ratio
            y2 = (y_n + h_n) * h_real * ratio
            
            if x1 <= event.x <= x2 and y1 <= event.y <= y2:
                self.abrir_dialogo_cambio(face)
                break

    def on_tree_select(self, event):
        """Al seleccionar una detección en la tabla, abre el diálogo."""
        sel = self.tree_faces.selection()
        if sel:
            face_id = int(sel[0])
            face = next((f for f in self.faces_in_current_photo if f['id'] == face_id), None)
            if face:
                self.abrir_dialogo_cambio(face)

    # ──────────────── DIÁLOGO DE REASIGNACIÓN ────────────────

    def abrir_dialogo_cambio(self, face_data):
        """Ventana para reasignar una cara a otro grupo."""
        win = tk.Toplevel(self.root)
        win.title("Reasignar Persona")
        win.geometry("350x200")
        
        ttk.Label(win, text=f"Mover esta cara al grupo:", padding=10).pack()
        
        nombres_grupos = [g['title'] for g in self.grupos_data]
        val = tk.StringVar(value=face_data['nombre'])
        combo = ttk.Combobox(win, textvariable=val, values=nombres_grupos, width=30)
        combo.pack(pady=5)

        def guardar():
            nuevo_nombre = val.get().strip()
            id_cluster_actual = face_data['cluster_id']
            if not nuevo_nombre:
                return

            try:
                id_destino = next(g['id'] for g in self.grupos_data if g['title'] == nuevo_nombre)
                # Mover la cara al grupo existente
                query = "UPDATE oc_recognize_face_detections SET cluster_id = %s WHERE id = %s"
                self.db.cursor.execute(query, (id_destino, face_data['id']))
            except StopIteration:
                # Renombrar el grupo actual
                query = "UPDATE oc_recognize_face_clusters SET title = %s WHERE id = %s"
                self.db.cursor.execute(query, (nuevo_nombre, id_cluster_actual))

            self.db.conn.commit()
            win.destroy()
            self.cargar_grupos()
            self.cargar_imagen_y_caras()

        ttk.Button(win, text="Confirmar Cambio", command=guardar).pack(pady=10)


if __name__ == "__main__":
    root = tk.Tk()
    app = FaceVaultApp(root)
    root.mainloop()
