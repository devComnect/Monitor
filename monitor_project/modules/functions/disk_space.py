import psutil
import logging
import string
import os

def get_disk_space(host=None, disco="C:"):
    """
    Retorna dicionário compatível com o dashboard: {'usado': XX, 'livre': XX}
    Além disso, também retorna tupla (total_gb, usado_gb, livre_gb) para compatibilidade com outras funções.
    """
    try:
        path = f"{disco}/" if not disco.endswith("/") else disco
        usage = psutil.disk_usage(path)

        total_gb = round(usage.total / (1024 ** 3), 2)
        usado_gb = round(usage.used / (1024 ** 3), 2)
        livre_gb = round(usage.free / (1024 ** 3), 2)
        usado_percent = round(usage.percent, 2)
        livre_percent = round(100 - usado_percent, 2)

        logging.info(f"[{disco}] Disco - Usado: {usado_percent}%, Livre: {livre_percent}%")
        return {
            'usado': usado_percent,
            'livre': livre_percent,
            'total_gb': total_gb
        }

    except Exception as e:
        logging.error(f"Erro ao obter disco {disco}: {e}")
        return {'usado': 0, 'livre': 100, 'total_gb': 0}


def get_all_disks_usage():
    """
    Retorna uso real de todos os discos disponíveis, compatível com o dashboard.
    Exemplo:
    {
        "C:": {"usado": 42.2, "livre": 57.8, "total_gb": 237.5},
        "E:": {"usado": 69.8, "livre": 30.2, "total_gb": 931.4}
    }
    """
    disks_data = {}

    try:
        # 🔹 Detecta todas as letras de unidades possíveis no Windows
        all_letters = [f"{d}:" for d in string.ascii_uppercase]

        for disk_letter in all_letters:
            path = f"{disk_letter}\\"
            if os.path.exists(path):
                try:
                    usage = psutil.disk_usage(path)
                    total_gb = round(usage.total / (1024 ** 3), 2)
                    usado_percent = round(usage.percent, 2)
                    livre_percent = round(100 - usado_percent, 2)

                    disks_data[disk_letter] = {
                        "usado": usado_percent,
                        "livre": livre_percent,
                        "total_gb": total_gb
                    }

                    logging.info(f"[{disk_letter}] Disco - Usado: {usado_percent}%, Livre: {livre_percent}%")

                except PermissionError:
                    logging.warning(f"Sem permissão para acessar {disk_letter}")
                    continue
                except Exception as e:
                    # Ignora unidades não montadas (ex: leitor de DVD)
                    if "not ready" not in str(e).lower():
                        logging.error(f"Erro ao obter dados do disco {disk_letter}: {e}")

        if not disks_data:
            logging.warning("⚠️ Nenhum disco detectado!")

        logging.info(f"Discos detectados: {list(disks_data.keys())}")

    except Exception as e:
        logging.error(f"Erro ao obter uso de discos: {e}")

    return disks_data


def get_disk_space_tuple(disco="C:"):
    """
    Retorna tupla (total_gb, usado_gb, livre_gb) para compatibilidade com funções
    que esperam 3 valores, como save_daily_usage.
    """
    info = get_disk_space(disco=disco)
    total = info.get('total_gb', 0)
    usado = round(total * info.get('usado', 0)/100, 2)
    livre = round(total * info.get('livre', 0)/100, 2)
    return total, usado, livre
