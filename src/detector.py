import os

import dlib
import cv2
import numpy as np
from logger import log
# from ultralytics import YOLO
from config import CNN_MODEL_PATH, PREDICTOR_68, FACE_RECOG_MODEL, YOLO_MODEL

class Detector:
    def __init__(self, use_cnn=False):
        # Cargamos YOLO
        # self.yolo = YOLO(YOLO_MODEL)
        self.use_cnn = use_cnn
        # Herramientas de dlib con rutas seguras
        self.shape_predictor = dlib.shape_predictor(PREDICTOR_68)
        self.face_rec = dlib.face_recognition_model_v1(FACE_RECOG_MODEL)
        if self.use_cnn:
            # Requiere el archivo mmod_human_face_detector.dat
            self.face_detector = dlib.cnn_face_detection_model_v1(CNN_MODEL_PATH)
            log("🚀 Motor dlib inicializado con CNN (Alta precisión).")
        else:
            self.face_detector = dlib.get_frontal_face_detector()
            log("⚡ Motor dlib inicializado.")

        log("✅ Motor dlib inicializado.")

    def procesar_foto(self, path):
        """Procesa una foto y devuelve caras, objetos, alto y ancho."""
        # Normalizar ruta
        path = os.path.normpath(path)

        # Validar que el archivo exista y tenga contenido
        if not os.path.exists(path):
            log(f"⚠️ Archivo no encontrado: {path}")
            return [], [], 0, 0

        if os.path.getsize(path) == 0:
            log(f"⚠️ Archivo vacío (0 bytes): {path}")
            return [], [], 0, 0

        # Truco para leer rutas con tildes/caracteres especiales
        nparr = np.fromfile(path, np.uint8)

        if len(nparr) == 0:
            log(f"⚠️ Buffer vacío al leer: {path}")
            return [], [], 0, 0

        img_bgr = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

        if img_bgr is None:
            log(f"⚠️ No se pudo decodificar la imagen (corrupta o formato no soportado): {path}")
            return [], [], 0, 0

        alto_img, ancho_img, _ = img_bgr.shape
        MAX_DIM = 2000
        if max(alto_img, ancho_img) > MAX_DIM:
            escala = MAX_DIM / max(alto_img, ancho_img)
            nuevo_ancho = int(ancho_img * escala)
            nuevo_alto = int(alto_img * escala)
            img_bgr = cv2.resize(img_bgr, (nuevo_ancho, nuevo_alto), interpolation=cv2.INTER_LINEAR)
            log(f"   📐 Redimensionada de {ancho_img}x{alto_img} a {nuevo_ancho}x{nuevo_alto}")
            ancho_img, alto_img = nuevo_ancho, nuevo_alto
        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        
        if self.use_cnn:
            # El modelo CNN es muy potente, upsample 1 suele ser suficiente
            detections = self.face_detector(img_rgb, 0)
            # Extraemos el rectángulo de cada objeto mmod_detection
            faces = [d.rect for d in detections]
        else:
            # 1. Detectar Caras (Ubicaciones)
            faces = self.face_detector(img_rgb, 1)
            # 2. Si detecta pocas caras, probamos con un upsample de 2 
            # o incluso pre-procesando la imagen (ajuste de contraste)
            # if len(faces) < 2:
            #     # Ecualización suave para resaltar rasgos en sombras
            #     img_lab = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2LAB) 
            #     l, a, b = cv2.split(img_lab)
            #     clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8,8))
            #     cl = clahe.apply(l)
            #     img_enhanced = cv2.merge((cl,a,b))
                
            #     # Y aquí también: COLOR_LAB2RGB
            #     img_enhanced = cv2.cvtColor(img_enhanced, cv2.COLOR_LAB2RGB)
            #     log(f"   🖼️ Imagen mejorada para detección: {path}")
            #     faces = self.face_detector(img_enhanced, 2) # Buscamos más profundo
        
        caras_data = []
        for face in faces:
            # Obtener puntos clave
            shape = self.shape_predictor(img_rgb, face)
            
            # Generar Encoding (el vector de 128 números)
            encoding = np.array(self.face_rec.compute_face_descriptor(img_rgb, shape))

            # NORMALIZACIÓN: Convertimos píxeles a valores 0.0 - 1.0
            # Nextcloud usa: x, y (centro o inicio), height, width
            rel_x = face.left() / ancho_img
            rel_y = face.top() / alto_img
            rel_w = (face.right() - face.left()) / ancho_img
            rel_h = (face.bottom() - face.top()) / alto_img
            
            # Formato de ubicación: (top, right, bottom, left) para mantener compatibilidad
            loc = (rel_x, rel_y, rel_w, rel_h)
            caras_data.append((loc, encoding))
        
        # 2. Detectar Objetos (YOLO)
        # yolo_results = self.yolo(path, verbose=False)
        # objetos = []
        # for r in yolo_results:
        #     for c in r.boxes.cls:
        #         objetos.append(self.yolo.names[int(c)])
        
        # return caras_data, list(set(objetos))
        return caras_data, [], alto_img, ancho_img
