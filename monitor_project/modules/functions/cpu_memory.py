# cpu_memory.py
import psutil
import logging
from collections import deque
import threading
import time

HISTORY_SIZE = 20
_cpu_history = deque([0]*HISTORY_SIZE, maxlen=HISTORY_SIZE)
_memory_history = deque([0]*HISTORY_SIZE, maxlen=HISTORY_SIZE)
_history_lock = threading.Lock()

def get_cpu_usage():
    try:
        cpu_percent = psutil.cpu_percent(interval=1)
        with _history_lock:
            _cpu_history.append(cpu_percent)
        logging.debug(f"Uso da CPU retornado: {cpu_percent}")
        return cpu_percent
    except Exception as e:
        logging.error(f"Erro ao obter uso da CPU: {e}")
        return 0

def get_memory_usage():
    try:
        memory = psutil.virtual_memory()
        memory_percent = memory.percent
        with _history_lock:
            _memory_history.append(memory_percent)
        logging.info(f"Uso de memória: {memory_percent}%")
        return memory_percent
    except Exception as e:
        logging.error(f"Erro ao obter uso da memória: {e}")
        return 0

def get_cpu_history():
    with _history_lock:
        return list(_cpu_history)

def get_memory_history():
    with _history_lock:
        return list(_memory_history)

def start_background_updater(interval=5):
    """Atualiza CPU e Memória em background para manter histórico consistente."""
    def updater():
        while True:
            get_cpu_usage()
            get_memory_usage()
            time.sleep(interval)
    thread = threading.Thread(target=updater, daemon=True)
    thread.start()
