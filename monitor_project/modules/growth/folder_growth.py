import time
import json
import os
import logging


# Essa função monitora o crescimento de pastas específicas
def monitor_folder_growth(folder_paths=None, log_file='registro_crescimento_log.json'):
    growth_data = {}

    # Se já existir um arquivo de histórico, eu carrego os dados
    if os.path.exists(log_file):
        try:
            with open(log_file, 'r') as f:
                growth_data = json.load(f)
                logging.info(f"Arquivo {log_file} carregado com sucesso!")
        except json.JSONDecodeError:
            # Se o arquivo estiver vazio ou corrompido, crio um novo
            logging.error(f"O arquivo {log_file} esta vazio ou corrompido. Criando novo arquivo.")
            growth_data = {}
    else:
        # Se não existir, também crio um novo
        logging.warning(f"Arquivo {log_file} nao encontrado, criando novo arquivo.")

    current_sizes = {}

    # Se eu não passar nenhuma pasta, uso algumas padrão do Windows
    if folder_paths is None:
        folder_paths = ['C:/Users', 'C:/Program Files', 'C:/Windows']

    # Para cada pasta na lista
    for folder in folder_paths:
        try:
            # Pego o tamanho atual da pasta
            current_size = get_folder_size(folder)

            # Se for a primeira vez que monitoro essa pasta
            if folder not in growth_data:
                growth_data[folder] = {
                    'last_size': current_size,
                    'growth_rate': 0,
                    'last_checked': time.time(),
                    'weekly_growth': 0
                }

            # Pego os dados da última verificação
            last_size = growth_data[folder]['last_size']
            time_diff = time.time() - growth_data[folder]['last_checked']

            # Se não passou tempo, taxa de crescimento = 0
            if time_diff == 0:
                grow_rate = 0
            else:
                # Calculo a taxa de crescimento em MB/h
                grow_rate = (current_size - last_size) / (time_diff / 3600)

            # Converto para GB/h
            growth_data[folder]['growth_rate'] = grow_rate / 1024
            # Atualizo o tamanho atual
            growth_data[folder]['last_size'] = current_size
            # Atualizo o timestamp
            growth_data[folder]['last_checked'] = time.time()

            # Calculo crescimento semanal em GB (baseado na diferença)
            weekly_growth = current_size - growth_data[folder]['last_size']
            growth_data[folder]['weekly_growth'] = weekly_growth / 1024

            # Guardo o tamanho atual dessa pasta
            current_sizes[folder] = current_size

        except Exception as e:
            logging.error(f"Erro ao monitorar o crescimento da pasta {folder}: {e}")
            continue

    # Salvo os dados atualizados em JSON
    with open(log_file, 'w') as f:
        json.dump(growth_data, f, indent=4)

    logging.info("Crescimento das pastas monitorado e dados atualizados.")
    return growth_data


# Essa função calcula o tamanho total de uma pasta em MB
def get_folder_size(folder_path):
    total_size = 0
    try:
        # Percorro todos os arquivos dentro da pasta
        for dirpath, dirnames, filenames in os.walk(folder_path):
            for filename in filenames:
                filepath = os.path.join(dirpath, filename)
                if os.path.isfile(filepath):
                    total_size += os.path.getsize(filepath)
        # Converto de bytes para MB
        folder_size_mb = total_size / (1024 * 1024)
        logging.info(f"Tamanho da pasta {folder_path}: {folder_size_mb:.2f} MB")
        return folder_size_mb
    except Exception as e:
        logging.error(f"Erro ao calcular o tamanho da pasta {folder_path}: {e}")
        raise
