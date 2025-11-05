import json
import os
from datetime import datetime
from statistics import mean
from monitor_project.modules.functions.cpu_memory import get_cpu_usage, get_memory_usage
from monitor_project.modules.functions.disk_space import get_disk_space
from datetime import datetime, timedelta


# Caminho do arquivo onde os dados semanais serão armazenados
DATA_PATH = 'weekly_data.json'

# Função que coleta os dados atuais de uso de CPU, memória e disco
def get_daily_averages():
    cpu = get_cpu_usage()  # Obtém o uso da CPU em %
    memory = get_memory_usage()  # Obtém o uso da memória em %
    total, used, _ = get_disk_space()  # Obtém espaço total, usado e livre do disco
    disk = round((used / total) * 100)  # Calcula porcentagem usada do disco

    # Exibe valores no console para debug
    print(f"CPU: {cpu}, Memory: {memory}, Disk: {disk}")

    # Retorna os dados do dia em formato de dicionário
    return {
        'cpu': cpu,
        'memory': memory,
        'disk': disk
    }

# Função que salva os dados do dia no arquivo JSON
def save_daily_data():
    today = datetime.now().strftime("%Y-%m-%d")  # Data atual no formato YYYY-MM-DD
    daily_data = get_daily_averages()  # Coleta os dados do dia

    # Se o arquivo já existir, carrega os dados antigos
    if os.path.exists(DATA_PATH):
        with open(DATA_PATH, 'r') as f:
            data = json.load(f)
    else:
        data = {}  # Se não existir, começa com dicionário vazio

    # Adiciona/atualiza os dados do dia
    data[today] = daily_data
    
    # Salva novamente no arquivo JSON
    with open(DATA_PATH, 'w') as f:
        json.dump(data, f, indent=4)

# Função que compara dados da semana atual com a semana anterior
def get_week_comparison():
    # Se não existe arquivo de dados, retorna None
    if not os.path.exists(DATA_PATH):
        return None
    
    # Carrega os dados salvos no JSON
    with open(DATA_PATH, 'r') as f:
        data = json.load(f)

    today = datetime.now().date()  # Data de hoje
    current_week = []  # Lista para semana atual
    previous_week = []  # Lista para semana anterior

    # Percorre os últimos 7 dias
    for i in range(7):
        # Data da semana atual
        day_current = (today - timedelta(days=i)).strftime("%Y-%m-%d")
        # Data da semana anterior (7 dias antes)
        day_previous = (today - timedelta(days=i+7)).strftime("%Y-%m-%d")

        # Obtém dados do dia, se não tiver coloca 0
        current = data.get(day_current, {"cpu": 0, "memory": 0, "disk": 0})
        previous = data.get(day_previous, {"cpu": 0, "memory": 0, "disk": 0})

        # Insere no início da lista (mantendo ordem cronológica)
        current_week.insert(0, current)
        previous_week.insert(0, previous)

    # Retorna comparação das duas semanas
    return {
        'current': current_week,
        'previous': previous_week
    }

# Função simples para testar a coleta de CPU
def test_cpu_usage():
    cpu = get_cpu_usage()
    print(f"CPU usage obtido no teste: {cpu}")

# ==============================
# 🔹 Função: load_server_history
# ==============================

def load_server_history(host):
    """
    Carrega o histórico de métricas de um servidor salvo em JSON.
    Retorna um dicionário com chaves como 'cpu', 'memory', 'disk', etc.
    Se o arquivo não existir, retorna um dicionário vazio.
    """
    base_dir = os.path.join("logs", "servers_history")
    os.makedirs(base_dir, exist_ok=True)

    # Corrige nome do host (sem espaços)
    safe_host = host.replace(" ", "_")
    file_path = os.path.join(base_dir, f"{safe_host}_history.json")

    if not os.path.exists(file_path):
        return {}

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
            # Normaliza timestamps antigos, se faltarem
            for key, value in data.items():
                if isinstance(value, list) and value and isinstance(value[0], dict):
                    for v in value:
                        if "timestamp" not in v:
                            v["timestamp"] = datetime.now().strftime("%H:%M:%S")
            return data
    except Exception as e:
        print(f"Erro ao carregar histórico de {host}: {e}")
        return {}


# Execução principal (quando o arquivo é rodado diretamente)
if __name__ == "__main__":
    data = get_daily_averages()  # Coleta os dados atuais
    print("Dados coletados:", data)  # Mostra no console
    save_daily_data()  # Salva no arquivo JSON
    test_cpu_usage()  # Testa coleta de CPU
