import os
from pathlib import Path

# Rutas Base del Proyecto
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "database", "family_vault")
INPUT_FOLDER = os.path.join(BASE_DIR, "resources", "fotos")

PATH_BASE_DOCKER = "/var/www/html/data"  # Ajusta según tu volumen de Docker
PATH_BASE_WINDOWS = r"C:\Users\face_recognition\nextcloud_data"  # Para desarrollo local en Windows
PATH_BASE = PATH_BASE_DOCKER

# --- NUEVA SECCIÓN DE MODELOS DLIB (Ruta Segura) ---
# Usamos r'' para evitar problemas con tildes en el sistema
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREDICTOR_68 = os.path.join(BASE_DIR, "models", "shape_predictor_68_face_landmarks.dat")
FACE_RECOG_MODEL = os.path.join(BASE_DIR, "models", "dlib_face_recognition_resnet_model_v1.dat")
CNN_MODEL_PATH = os.path.join(BASE_DIR, "models", "mmod_human_face_detector.dat")
# ---------------------------------------------------

# Configuración de Modelos
TOLERANCE = 0.25
YOLO_MODEL = "yolov8n.pt"

# Asegurar que existan las carpetas necesarias
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
os.makedirs(INPUT_FOLDER, exist_ok=True)

# --- MARIADB ---
DB_HOST = os.getenv('DB_HOST', 'db-test') # Nombre del contenedor en tu docker-compose
DB_USER = os.getenv('DB_USER', 'nextcloud')
DB_PASS = os.getenv('DB_PASS', 'secret_pass')
DB_NAME = os.getenv('DB_NAME', 'nextcloud_test')

# -----------------------------

# Límite de fotos por escaneo
BATCH_LIMIT = 30
