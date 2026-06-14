# 1. Imagen base: Usamos una que ya tenga Python instalado
FROM python:3.11-slim

# 2. Instalar dependencias del sistema (necesarias para compilar dlib y usar OpenCV)
RUN apt-get update && apt-get install -y \
    build-essential \
    cmake \
    libopenblas-dev \
    liblapack-dev \
    libx11-dev \
    && rm -rf /var/lib/apt/lists/*

# 3. Crear carpeta de trabajo dentro del contenedor
WORKDIR /app

# 4. Copiar la lista de librerías e instalarlas
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copiar tu script y los modelos al contenedor
COPY src/ ./src/
COPY models/ /app/models/

# 6. Comando para que el script se ejecute al arrancar
CMD ["python", "src/main.py"]

# El código viene por volumen (NO COPY src)
# CMD ["sleep", "infinity"]
