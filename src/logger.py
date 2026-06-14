# src/logger.py
from datetime import datetime

def log(mensaje):
    """Imprime un mensaje con timestamp"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"[{timestamp}] {mensaje}")
