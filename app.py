from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from monitor_project.modules.functions.disk_space import get_disk_space
from monitor_project.modules.functions.disk_space import get_all_disks_usage
from monitor_project.modules.functions.cpu_memory import get_cpu_usage, get_memory_usage
from monitor_project.modules.functions.network import get_network_usage
from monitor_project.modules.alert.alert_email import send_alert_email
from monitor_project.modules.alert.alert import check_system_alert
from monitor_project.modules.report.weekly_report import weekly_report
from monitor_project.modules.report.weekly_data import save_daily_data, get_week_comparison, load_server_history
from monitor_project.modules.report.save_history import save_daily_usage
from monitor_project.modules.functions.services_status import get_services_status
from monitor_project.modules.functions.temperature import get_cpu_temperature
from monitor_project.modules.functions.top_processes import get_top_processes
from monitor_project.modules.alert.alert import generate_daily_alert_report
from monitor_project.modules.config_manager import load_config
from monitor_project.modules.functions.cpu_memory import start_background_updater as start_cpu_mem_updater, get_cpu_history, get_memory_history
from monitor_project.modules.functions.network import start_background_updater as start_network_updater, get_network_history

import os
import logging
import threading
import schedule
import time
from datetime import datetime
from dotenv import load_dotenv
from collections import deque
from time import time as now_time
import json

# ===========================
# CONFIGURAÇÕES INICIAIS
# ===========================
# Inicia threads de histórico para CPU, Memória e Rede
start_cpu_mem_updater(5)
start_network_updater(5)


load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv('SECRET_KEY', 'chave-secreta')

LOG_DIR = 'logs'
os.makedirs(LOG_DIR, exist_ok=True)

# Remove handlers antigos
for handler in logging.root.handlers[:]:
    logging.root.removeHandler(handler)

# Configuração do logging segura para mensagens com %
logging.basicConfig(
    filename=os.path.join(LOG_DIR, 'monitor_system.log'),
    level=logging.INFO,
    format='{asctime} - {levelname} - {message}',
    style='{'
)

# Reduz logs do Flask (Werkzeug) para WARNING
werkzeug_logger = logging.getLogger('werkzeug')
werkzeug_logger.setLevel(logging.WARNING)

logging.info("Servidor Central de Monitoramento iniciado...")

# ===========================
# CONFIGURAÇÃO DINÂMICA
# ===========================
CONFIG_PATH = os.path.join(os.path.dirname(__file__), 'config.json')

# Garante que o arquivo exista e tenha conteúdo mínimo
if not os.path.exists(CONFIG_PATH) or os.stat(CONFIG_PATH).st_size == 0:
    with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
        json.dump({"hosts": {}}, f, indent=4)

# Carrega a configuração
with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
    config_data = json.load(f)

config_data = load_config()

# Dicionário global para armazenar as últimas métricas de cada host
latest_metrics = {}

# ===========================
# ESTRUTURAS GLOBAIS
# ===========================
servers_data = {}  # { host_id: {'cpu':..., 'memory':..., 'disk':..., 'network':...} }
servers_history = {}  # Histórico de métricas
last_alert_time = {}  # Evita spam de alertas
USER = {'username': 'admin', 'password': '1234'}

# ===========================
# FUNÇÕES AUXILIARES
# ===========================
def salvar_log(host, mensagem):
    path = os.path.join(LOG_DIR, f'{host}.log')
    with open(path, 'a', encoding='utf-8') as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} - {mensagem}\n")


def save_servers_data_to_file():
    if os.getenv('SAVE_TO_FILE', 'false').lower() == 'true':
        with open('servers_data.json', 'w', encoding='utf-8') as f:
            json.dump(servers_data, f, indent=4)

# ===========================
# PROCESSAMENTO DE DADOS
# ===========================
def process_server_data(host_id, data):
    """
    Processa e armazena as métricas recebidas (CPU, memória, rede e disco)
    para o servidor informado, garantindo que a estrutura do histórico
    esteja sempre completa e compatível com os gráficos em tempo real.
    """
    global servers_history

    # Se o servidor ainda não existe no histórico, cria com estrutura padrão
    if host_id not in servers_history:
        servers_history[host_id] = {
            "cpu": [],
            "memory": [],
            "network": [],
            "disk": []
        }

    # Garante que todas as chaves existem (proteção contra históricos antigos)
    for key in ["cpu", "memory", "network", "disk"]:
        if key not in servers_history[host_id]:
            servers_history[host_id][key] = []

    # Extrai valores recebidos com segurança
    cpu = data.get("cpu", 0)
    memory = data.get("memory", 0)
    network = data.get("network", 0)
    disk_data = data.get("disk", {})

    # Armazena no histórico
    servers_history[host_id]["cpu"].append(cpu)
    servers_history[host_id]["memory"].append(memory)
    servers_history[host_id]["network"].append(network)
    servers_history[host_id]["disk"].append(disk_data)

    # Mantém apenas os últimos 30 registros de histórico para evitar crescimento excessivo
    for key in servers_history[host_id]:
        if isinstance(servers_history[host_id][key], list):
            servers_history[host_id][key] = servers_history[host_id][key][-30:]

    # Log opcional para depuração
    if host_id == "Servidor Local":
        print(f"[{host_id}] Histórico atualizado: CPU={cpu}%, Mem={memory}%, Net={network}, Discos={list(disk_data.keys()) if isinstance(disk_data, dict) else disk_data}")


# ===========================
# ROTAS DE DADOS UNIFICADAS
# ===========================
HISTORY_SIZE = 20  # garante compatibilidade com front-end

def get_host_history(host, key, default):
    """
    Retorna os últimos HISTORY_SIZE valores do histórico para um host e chave.
    """
    host = host.replace('%20', ' ').strip()
    hist = servers_history.get(host, {})
    return list(hist.get(key, deque(default, maxlen=HISTORY_SIZE)))[-HISTORY_SIZE:]

# --- API: Retorna uso de CPU por servidor ---
@app.route("/get_cpu_data/<host>")
def get_cpu_data(host):
    host = host.replace('%20', ' ').strip()
    hist = servers_history.get(host, {})
    cpu_hist = hist.get("cpu", [])
    return jsonify(cpu_hist[-20:])  # garante que sempre retorne os últimos 20

# --- API: Retorna uso de memória por servidor ---
@app.route("/get_memory_data/<host>")
def get_memory_data(host):
    host = host.replace('%20', ' ').strip()
    hist = servers_history.get(host, {})
    mem_hist = hist.get("memory", [])
    return jsonify(mem_hist[-20:])


@app.route("/get_network_data/<host>")
def get_network_data(host):
    host = host.replace('%20', ' ').strip()
    hist = servers_history.get(host, {})
    net_hist = hist.get("network", [])
    return jsonify(net_hist[-20:])

# --- API: Retorna uso de disco por servidor ---
@app.route('/get_disk_data/<host>')
def get_disk_data(host):
    try:
        host = host.replace('%20', ' ').strip()

        # === Servidor Local ===
        if host == "Servidor Local":
            host_settings = config_data.get("hosts", {}).get(host, {})
            configured_disks = host_settings.get("monitor", {}).get("disks", [])
            all_disks = get_all_disks_usage()

            if configured_disks:
                # filtra apenas os discos configurados
                disk_data = {d: all_disks.get(d, {"usado": 0, "livre": 0, "total_gb": 0}) for d in configured_disks}
            else:
                # se não tiver configurado, retorna todos
                disk_data = all_disks

            servers_history.setdefault(host, {}).setdefault("disk", deque([], maxlen=20)).append(disk_data)
            return jsonify(disk_data)

        # === Servidores Remotos ===
        else:
            host_settings = config_data.get("hosts", {}).get(host, {})
            configured_disks = host_settings.get("monitor", {}).get("disks", [])

            historico = servers_history.get(host, {}).get("disk", [])
            if historico and len(historico) > 0:
                all_disk_data = historico[-1]

                # Caso só tenha 'usado' e 'livre', assume disco C:
                if "usado" in all_disk_data and "livre" in all_disk_data:
                    all_disk_data = {"C:": all_disk_data}

                # 🔹 Filtra conforme config.json, se definido
                if configured_disks:
                    disk_data = {d: all_disk_data.get(d, {"usado": 0, "livre": 0, "total_gb": 0}) for d in configured_disks}
                else:
                    disk_data = all_disk_data

                return jsonify(disk_data)
            else:
                return jsonify({"C:": {"usado": 0, "livre": 100, "total_gb": 0}})

    except Exception as e:
        print(f"[ERRO get_disk_data] {e}")
        return jsonify({"erro": str(e)})


# --- Wrapper routes para compatibilidade com dash.html antigo ---
@app.route("/get_cpu_data")
def get_cpu_data_local():
    return get_cpu_data("Servidor Local")

@app.route("/get_memory_data")
def get_memory_data_local():
    return get_memory_data("Servidor Local")

@app.route("/get_network_data")
def get_network_data_local():
    return get_network_data("Servidor Local")

#============================

# ===========================
# CONFIGURAÇÃO VIA INTERFACE
# ===========================
@app.route('/config', methods=['GET'])
def config_page():
    if 'user' not in session:
        return redirect(url_for('login'))
    global config_data
    if not config_data:
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            config_data = json.load(f)
    return render_template('config.html', hosts=config_data.get('hosts', {}))

@app.route('/save_config', methods=['POST'])
def save_config():
    if 'user' not in session:
        return jsonify({'error': 'Não autorizado'}), 403

    try:
        new_config = request.get_json()
        if not new_config or not isinstance(new_config, dict):
            return jsonify({'error': 'Dados inválidos'}), 400

        global config_data

        # Garante que a estrutura seja sempre {"hosts": {...}}
        config_data = {"hosts": new_config}

        # Caminho absoluto do config.json
        config_path = CONFIG_PATH
        os.makedirs(os.path.dirname(config_path), exist_ok=True)

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, indent=2, ensure_ascii=False)

        logging.info("✅ Configuração salva com sucesso via interface.")

        return jsonify({'status': 'ok'}), 200

    except Exception as e:
        logging.error(f"❌ Erro ao salvar configuração: {e}")
        return jsonify({'error': str(e)}), 500


# ===========================
# FUNÇÃO PARA ALERTAS RECENTES
# ===========================
def get_recent_alerts(limit=50):
    alerts_path = os.path.join("static", "alerts.json")
    alerts = []
    if os.path.exists(alerts_path):
        with open(alerts_path, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
            except json.JSONDecodeError:
                data = []
        if isinstance(data, list):
            for alert in data[-limit:]:
                alerts.append({
                    "host": alert.get("host", "Desconhecido"),
                    "type": alert.get("type", "Desconhecido"),
                    "value": alert.get("value", 0),
                    "limit": alert.get("limit", 0),
                    "timestamp": alert.get("timestamp", time.strftime("%Y-%m-%d %H:%M:%S")),
                    "severity": "high" if alert.get("value", 0) >= alert.get("limit", 0) else "low"
                })
    alerts.sort(key=lambda x: x["timestamp"], reverse=True)
    return alerts

# ===========================
# ROTAS FLASK
# ===========================
@app.route('/', methods=['GET', 'POST'])
def login():
    error = None
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        if username == USER['username'] and password == USER['password']:
            session['user'] = username
            return redirect(url_for('dashboard'))
        else:
            error = 'Usuário ou senha inválidos.'
    return render_template('login.html', error=error)

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))

    # --- Coleta CPU, Memória e Rede ---
    cpu = get_cpu_usage()
    mem = get_memory_usage()
    net = get_network_usage()

    # --- Obtém configuração de discos do config.json ---
    host_config = config_data.get("hosts", {}).get("Servidor Local", {})
    discos_config = host_config.get("monitor", {}).get("disks", [])

    disk_data = {}

    if discos_config:
        # Coleta todos os discos configurados corretamente
        all_disks = get_all_disks_usage()
        for disco in discos_config:
            try:
                if disco in all_disks:
                    disk_data[disco] = all_disks[disco]
                else:
                    # Se o disco não for encontrado, mantém zerado
                    disk_data[disco] = {"usado": 0, "livre": 100}
            except Exception as e:
                logging.warning(f"[Servidor Local] Erro ao coletar disco {disco}: {e}")
    else:
        # Mantém comportamento padrão (todos os discos detectados)
        disk_data = get_all_disks_usage()


    # --- Atualiza dados ---
    process_server_data('Servidor Local', {
        'cpu': cpu,
        'memory': mem,
        'disk': disk_data,
        'network': net
    })

    return render_template('dash.html', servers=servers_data)


@app.route('/servers_dashboard')
def servers_dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))

    # Monta os dados de cada host para o template
    server_data = {}
    for host_id in config_data.get("hosts", {}).keys():
        # Pega métricas existentes ou inicializa
        hist = servers_history.get(host_id, {})
        cpu_hist = list(hist.get('cpu', deque([0]*HISTORY_SIZE)))
        mem_hist = list(hist.get('memory', deque([0]*HISTORY_SIZE)))
        net_hist = list(hist.get('network', deque([[0, 0]]*HISTORY_SIZE)))

        # Disco (dados reais)
        disk_data = servers_data.get(host_id, {}).get('disk', {})

        # --- 🔹 Filtro de discos conforme configuração ---
        allowed_disks = config_data["hosts"].get(host_id, {}).get("monitor", {}).get("disks", [])
        disk_data_filtered = {k: v for k, v in disk_data.items() if k in allowed_disks}
        # ---------------------------------------------------

        server_data[host_id] = {
            'cpu': cpu_hist,
            'memory': mem_hist,
            'network': net_hist,
            'disk': disk_data_filtered
        }

    # 🔹 também envia os discos permitidos ao template (para segurança no JS)
    discos_permitidos = {
        host: cfg["monitor"]["disks"]
        for host, cfg in config_data.get("hosts", {}).items()
    }

    return render_template('servers.html', servers=server_data, discos_permitidos=discos_permitidos)



@app.route('/servers_data')
def servers_data_api():
    return jsonify(servers_data)

@app.route('/servers/<host>')
def server_detail(host):
    data = servers_data.get(host, {})
    return jsonify(data)

@app.route('/view_logs')
def view_logs():
    logs_dir = 'logs'
    logs = {}
    ordem = ['monitor_system.log', 'Servidor Local.log', 'AD2022.log', 'Iperius Backup Corp.log', 'MBI-CORP-WINTESTEDEV.log']
    if os.path.exists(logs_dir):
        for filename in ordem:
            path = os.path.join(logs_dir, filename)
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                    lines = f.read().splitlines()[-30:]
                    logs[filename] = lines
    return render_template('view_logs.html', logs=logs)

@app.route('/logs/<host>')
def view_host_log(host):
    logs_dir = 'logs'
    log_content = []
    path = os.path.join(logs_dir, f"{host}.log")
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8', errors='ignore') as f:
            log_content = f.read().splitlines()[-30:]
    return render_template('logs.html', logs=log_content, host=host)

@app.route('/api/submit_data', methods=['POST'])
def receive_data():
    data = request.get_json()
    host_id = data.get('host_id')
    metrics = data.get('metrics')
    if not host_id or not metrics:
        return jsonify({'error': 'Dados inválidos'}), 400
    process_server_data(host_id, metrics)
    latest_metrics[host_id] = metrics
    return jsonify({'status': 'ok'})

@app.route('/get_weekly_comparison')
def get_weekly():
    return jsonify(get_week_comparison())

@app.route('/get_services_status')
def get_services_status_api():
    return jsonify(get_services_status())

@app.route('/get_cpu_temperature')
def get_cpu_tempature_api():
    return jsonify(get_cpu_temperature())

@app.route('/get_top_processes')
def get_top_processes_api():
    return jsonify(get_top_processes())

@app.route('/reload_config')
def reload_config():
    global config_data
    config_data = load_config()
    return jsonify({"status": "config reloaded", "hosts": list(config_data["hosts"].keys())})

@app.route('/get_metrics/<host>')
def get_metrics(host):
    host = host.replace('%20', ' ')
    data = latest_metrics.get(host, {})
    return jsonify(data)

@app.route("/get_alerts")
def get_alerts():
    alerts_path = os.path.join("static", "alerts.json")
    if os.path.exists(alerts_path):
        with open(alerts_path, "r", encoding="utf-8") as f:
            try:
                return jsonify(json.load(f))
            except json.JSONDecodeError:
                return jsonify([])
    return jsonify([])

@app.route('/alerts')
def alerts_page():
    alerts = get_recent_alerts()
    return render_template('alerts.html', alerts=alerts)

@app.route('/get_recent_alerts')
def get_recent_alerts_api():
    alerts = get_recent_alerts()
    return jsonify(alerts)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/api/available_disks/<host>')
def available_disks(host):
    """
    Retorna a lista de discos disponíveis para o host.
    Para 'Servidor Local', detecta via psutil.
    Para remotos, lê do histórico do servidor (dados enviados pelo agente).
    """
    host = host.replace('%20', ' ').strip()

    try:
        if host == "Servidor Local":
            disks = list(get_all_disks_usage().keys())
        else:
            historico = servers_history.get(host, {}).get("disk", [])
            if historico and isinstance(historico[-1], dict):
                disks = list(historico[-1].keys())
            else:
                disks = ["C:"]

        return jsonify({"available": disks})

    except Exception as e:
        return jsonify({"erro": str(e), "available": []}), 500

# ===========================
# SCHEDULER
# ===========================
def log_local_metrics():
    try:
        # Coleta métricas
        cpu_percent = get_cpu_usage()
        memory_percent = get_memory_usage()
        disks_info = get_all_disks_usage()  # discos C:, E:, etc.
        network_usage = get_network_usage()

        # Prepara dados para log
        log_data = {
            "cpu": cpu_percent,
            "memory": memory_percent,
            "disk": disks_info,
            "network": network_usage,
        }
        salvar_log("Servidor Local", log_data)

        # Inicializa histórico se necessário
        host_hist = servers_history.setdefault("Servidor Local", {})
        host_hist.setdefault("cpu", [])
        host_hist.setdefault("memory", [])
        host_hist.setdefault("network", [])
        host_hist.setdefault("disk", deque([], maxlen=20))

        # --- Atualiza histórico usado pelas APIs (CPU, memória, rede) ---
        host_hist["cpu"].append(cpu_percent)
        host_hist["memory"].append(memory_percent)
        host_hist["network"].append(network_usage)

        # Limita histórico a 20 registros
        host_hist["cpu"] = host_hist["cpu"][-20:]
        host_hist["memory"] = host_hist["memory"][-20:]
        host_hist["network"] = host_hist["network"][-20:]

        # --- Mantém histórico de discos intacto ---
        host_hist["disk"].append(disks_info)

        # --- Atualiza histórico duplicado usado pelas APIs antigas (compatibilidade) ---
        cpu_history = host_hist.setdefault("cpu_history", [])
        memory_history = host_hist.setdefault("memory_history", [])
        network_history = host_hist.setdefault("network_history", [])

        cpu_history.append(cpu_percent)
        memory_history.append(memory_percent)
        network_history.append(network_usage)

        host_hist["cpu_history"] = cpu_history[-20:]
        host_hist["memory_history"] = memory_history[-20:]
        host_hist["network_history"] = network_history[-20:]

        # Checa alertas
        check_system_alert("Servidor Local", cpu_percent, memory_percent, disks_info)

    except Exception as e:
        print(f"Erro ao registrar métricas locais: {e}")


def run_scheduler():
    logging.info('Iniciando scheduler central...')
    hosts_data = config_data.get("hosts", {})
    hosts = [h for h, data in hosts_data.items() if data.get("enabled", False)]

    logging.info("===== Hosts monitorados =====")
    for host, data in hosts_data.items():
        if not data.get("enabled", False):
            logging.info(f"[{host}] ❌ Monitoramento desativado")
            continue
        monitor_cfg = data.get("monitor", {})
        email = data.get("alert_email", "Não definido")
        cpu_t = monitor_cfg.get("cpu_threshold", "—")
        mem_t = monitor_cfg.get("memory_threshold", "—")
        disk_t = monitor_cfg.get("disk_threshold", "—")
        logging.info(
            f"[{host}] ✅ Monitoramento ativo — "
            f"CPU>{cpu_t}% | Mem>{mem_t}% | Disco>{disk_t}% | Alerta: {email}"
        )
    logging.info("=============================")

    def safe_check_alerts():
        check_system_alert(
            hosts=hosts,
            last_alert_times=last_alert_time,
            servers_data=servers_data,
            config_data=config_data
        )

    schedule.every(2).minutes.do(safe_check_alerts)
    schedule.every(10).minutes.do(save_daily_usage)
    schedule.every(1).minutes.do(log_local_metrics)
    schedule.every().day.at('23:59').do(save_daily_data)
    schedule.every().monday.at('15:20').do(weekly_report)
    schedule.every().day.at('18:00').do(generate_daily_alert_report)

    while True:
        schedule.run_pending()
        time.sleep(10)

# ===========================
# MAIN
# ===========================
if __name__ == '__main__':
    thread = threading.Thread(target=run_scheduler)
    thread.daemon = True
    thread.start()
    app.run(host='0.0.0.0', port=5000, debug=True, use_reloader=False)
