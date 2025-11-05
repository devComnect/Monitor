import json
import os
from datetime import datetime, timedelta
from monitor_project.modules.functions.cpu_memory import get_cpu_usage, get_memory_usage
from monitor_project.modules.functions.disk_space import get_disk_space_tuple  # <== Importa a função de tupla
from statistics import mean

# Arquivo que vai armazenar o histórico de uso dos recursos
HISTORY_FILE = 'historico.json'

# Função para salvar os dados coletados diariamente (CPU, memória e disco)
def save_daily_usage():
    # Coleta dados reais do sistema
    cpu = get_cpu_usage()  # Uso da CPU em %
    memory = get_memory_usage()  # Uso da memória em %
    total, used, free = get_disk_space_tuple()  # <== Usa a função que retorna 3 valores
    disk = round((used / total) * 100 if total else 0)  # Calcula porcentagem de uso do disco

    now = datetime.now()
    today = now.strftime('%Y-%m-%d')  # Formata a data (ex: "2025-08-21")
    data_point = {"cpu": cpu, "memory": memory, "disk": disk}  # Dados de um ponto de coleta

    # Se o arquivo não existir ainda, cria um novo histórico
    if not os.path.exists(HISTORY_FILE):
        historico = {}
    else:
        with open(HISTORY_FILE, 'r') as f:
            try:
                historico = json.load(f)  # Carrega histórico existente
            except json.JSONDecodeError:
                historico = {}  # Se o arquivo estiver vazio ou corrompido, cria novo

    # Se não existir registro para o dia atual, cria uma lista
    if today not in historico:
        historico[today] = []

    # Adiciona o ponto de coleta ao dia correspondente
    historico[today].append(data_point)

    # Salva o histórico atualizado no arquivo JSON
    with open(HISTORY_FILE, 'w') as f:
        json.dump(historico, f, indent=4)


# Função para calcular médias semanais de uso de CPU, memória e disco
def get_weekly_averages_from_history():
    # Se não existir histórico, retorna None
    if not os.path.exists(HISTORY_FILE):
        return None
    
    # Carrega o histórico salvo
    with open(HISTORY_FILE, 'r') as f:
        data = json.load(f)

    today = datetime.now().date()  # Data de hoje

    # Função auxiliar para calcular a média diária de CPU, memória e disco
    def get_daily_avg(day_str):
        day_data = data.get(day_str, [])
        if not day_data:
            # Se não houver dados no dia, retorna 0
            return {"cpu": 0, "memory": 0, "disk": 0}
        # Calcula as médias do dia
        cpu_avg = mean(d.get("cpu", 0) for d in day_data)
        memory_avg = mean(d.get("memory", 0) for d in day_data)
        disk_avg = mean(d.get("disk", 0) for d in day_data)
        return {
            "cpu": round(cpu_avg, 2),
            "memory": round(memory_avg, 2),
            "disk": round(disk_avg, 2)
        }

    current_week = []   # Lista com dados da semana atual (7 dias)
    previous_week = []  # Lista com dados da semana anterior (7 dias)

    # Percorre os últimos 14 dias (7 dias atuais + 7 da semana passada)
    for i in range(7):
        # Dia da semana atual
        day_current = (today - timedelta(days=i)).strftime("%Y-%m-%d")
        # Dia da semana anterior
        day_previous = (today - timedelta(days=i+7)).strftime("%Y-%m-%d")

        # Insere as médias no início da lista para manter a ordem cronológica
        current_week.insert(0, get_daily_avg(day_current))
        previous_week.insert(0, get_daily_avg(day_previous))

    # Retorna um dicionário com as duas semanas comparativas
    return {
        "current": current_week,
        "previous": previous_week
    }
