import json
import os
import logging

CONFIG_PATH = os.path.join(os.path.dirname(__file__), '..', 'config.json')

def load_config():
    try:
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            config = json.load(f)
            logging.info(f"Configuração carregada: {list(config.keys())}")
            return config
    except FileNotFoundError:
        logging.error(f"Arquivo de configuração não encontrado: {CONFIG_PATH}")
        return {}
    except json.JSONDecodeError as e:
        logging.error(f"Erro ao decodificar JSON: {e}")
        return {}

def save_config(config):
    try:
        with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=4, ensure_ascii=False)
        logging.info("Configuração salva com sucesso.")
    except Exception as e:
        logging.error(f"Erro ao salvar configuração: {e}")
