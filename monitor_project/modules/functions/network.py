# network.py
import psutil
import logging
from collections import deque
import threading
import time

HISTORY_SIZE = 20
_previous_bytes = {'sent': psutil.net_io_counters().bytes_sent,
                   'recv': psutil.net_io_counters().bytes_recv}
_network_history = deque([[0,0]]*HISTORY_SIZE, maxlen=HISTORY_SIZE)
_history_lock = threading.Lock()

def get_network_usage():
    try:
        net_io = psutil.net_io_counters()
        delta_sent = (net_io.bytes_sent - _previous_bytes['sent']) / (1024*1024)
        delta_recv = (net_io.bytes_recv - _previous_bytes['recv']) / (1024*1024)
        _previous_bytes['sent'] = net_io.bytes_sent
        _previous_bytes['recv'] = net_io.bytes_recv

        with _history_lock:
            _network_history.append([round(delta_sent, 2), round(delta_recv, 2)])

        logging.info(f'Uso de rede - Enviados: {delta_sent:.2f} MB, Recebidos: {delta_recv:.2f} MB')
        return [round(delta_sent, 2), round(delta_recv, 2)]
    except Exception as e:
        logging.error(f'Erro ao obter uso de rede: {e}')
        with _history_lock:
            _network_history.append([0,0])
        return [0,0]

def get_network_history():
    with _history_lock:
        return list(_network_history)

def start_background_updater(interval=5):
    """Atualiza rede em background para manter histórico consistente."""
    def updater():
        while True:
            get_network_usage()
            time.sleep(interval)
    thread = threading.Thread(target=updater, daemon=True)
    thread.start()
