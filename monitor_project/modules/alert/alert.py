import time
import json
import os
import logging
from datetime import datetime
from monitor_project.modules.functions.disk_space import get_disk_space
from monitor_project.modules.functions.cpu_memory import get_cpu_usage, get_memory_usage
from monitor_project.modules.functions.network import get_network_usage
from monitor_project.modules.alert.alert_email import send_alert_email

# ==================================================
# Histórico de alertas para o resumo diário
# ==================================================
alert_history = []  # Cada item: {"host": str, "tipo": str, "valor": str, "hora": str}


# ==================================================
# Salva alertas em JSON (para o dashboard)
# ==================================================
def save_alert_to_json(host, alert_type, message):
    """Salva os últimos 20 alertas em static/alerts.json para exibição no dashboard."""
    try:
        alerts_path = os.path.join("static", "alerts.json")
        os.makedirs(os.path.dirname(alerts_path), exist_ok=True)

        # Carrega alertas existentes
        if os.path.exists(alerts_path):
            with open(alerts_path, "r", encoding="utf-8") as f:
                try:
                    alerts = json.load(f)
                except json.JSONDecodeError:
                    alerts = []
        else:
            alerts = []

        # Novo alerta
        alerts.append({
            "host": host,
            "type": alert_type,
            "message": message,
            "time": datetime.now().strftime("%d/%m %H:%M:%S")
        })

        # Mantém só os 20 mais recentes
        alerts = alerts[-20:]

        # Salva de volta
        with open(alerts_path, "w", encoding="utf-8") as f:
            json.dump(alerts, f, indent=4, ensure_ascii=False)

    except Exception as e:
        logging.error(f"[{host}] ❌ Falha ao salvar alerta em JSON: {e}")


# ==================================================
# Formata alerta individual
# ==================================================
def format_alert_message_minimal(host, alert_type, data):
    cpu = data.get('cpu')
    memory = data.get('memory')
    disk_usado = data.get('disk_usado')
    disk_livre = data.get('disk_livre')
    enviados, recebidos = data.get('network', (0, 0))

    if alert_type == "CPU":
        subject = f"🚨 Alerta {host}: Uso Elevado de CPU"
        body = (
            f"<b>Servidor:</b> {host}<br>"
            f"⚠️ O uso de CPU está acima do limite.<br><br>"
            f"<b>CPU:</b> {cpu}%"
        )

    elif alert_type == "Memória":
        subject = f"🚨 Alerta {host}: Uso Elevado de Memória"
        body = (
            f"<b>Servidor:</b> {host}<br>"
            f"⚠️ O consumo de memória está acima do limite.<br><br>"
            f"<b>Memória:</b> {memory}%"
        )

    elif alert_type == "Disco":
        subject = f"🚨 Alerta {host}: Espaço em Disco Crítico"
        body = (
            f"<b>Servidor:</b> {host}<br>"
            f"⚠️ O espaço em disco está abaixo do limite seguro.<br><br>"
            f"<b>Disco C:</b> {disk_usado}% usado / {disk_livre}% livre"
        )

    elif alert_type == "Rede":
        subject = f"🚨 Alerta {host}: Uso Elevado de Rede"
        body = (
            f"<b>Servidor:</b> {host}<br>"
            f"⚠️ Tráfego de rede acima do limite configurado.<br><br>"
            f"<b>Rede:</b> Enviados {enviados:.2f} MB / Recebidos {recebidos:.2f} MB"
        )

    else:
        subject = f"🚨 Alerta {host}: Evento do Sistema"
        body = (
            f"<b>Servidor:</b> {host}<br>"
            f"⚠️ Um evento inesperado foi detectado."
        )

    return subject, body


# ==================================================
# Checa alertas de todos os hosts (corrigido e estável)
# ==================================================
def check_system_alert(hosts, last_alert_times, servers_data, config_data, cooldown_seconds=3600):
    """
    Para cada host, verifica CPU, memória, disco e rede conforme config.json.
    Envia alertas separados, registra no log e salva em JSON.
    """
    for host in hosts:
        try:
            host_conf = config_data.get("hosts", {}).get(host, {})
            if not host_conf.get("enabled", True):
                logging.info(f"[{host}] Monitoramento desativado — ignorando verificação.")
                continue

            monitor_conf = host_conf.get("monitor", {})
            alerts_conf = host_conf.get("alerts", {})

            if not alerts_conf.get("enabled", True):
                logging.info(f"[{host}] Alertas desativados — ignorando verificações de limites.")
                continue

            # Limites personalizados (com fallback)
            cpu_limite = alerts_conf.get("cpu_limit", 85)
            memory_limite = alerts_conf.get("memory_limit", 90)
            disk_limite = alerts_conf.get("disk_limit", 80)
            email_destino = alerts_conf.get("email")

            # Inicializa controle de alertas
            if host not in last_alert_times:
                last_alert_times[host] = {"CPU": 0, "Memória": 0, "Disco": 0, "Rede": 0}

            # --- Coleta de métricas ---
            if host == "Servidor Local":
                cpu = round(get_cpu_usage(), 1)
                memory = round(get_memory_usage(), 1)
                total, used, free = get_disk_space()
                disk_usado = round((used / total) * 100, 2)
                disk_livre = round((free / total) * 100, 2)
                network = get_network_usage()
            else:
                host_data = servers_data.get(host)
                if not host_data:
                    logging.warning(f"[{host}] ⚠️ Sem dados recentes — ignorando verificação.")
                    continue

                cpu = host_data.get('cpu', 0.0)
                memory = host_data.get('memory', 0.0)
                disk = host_data.get('disk', {'usado': 0.0, 'livre': 100.0})
                disk_usado = disk.get('usado', 0.0)
                disk_livre = disk.get('livre', 100.0)
                network = host_data.get('network', [0.0, 0.0])

            # --- Estrutura comum ---
            data = {
                "cpu": cpu,
                "memory": memory,
                "disk_usado": disk_usado,
                "disk_livre": disk_livre,
                "network": network,
            }

            now_ts = time.time()
            hora = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

            logging.info(f"[{host}] Verificando alertas — CPU>{cpu_limite} | Mem>{memory_limite} | Disco>{disk_limite}")

            # ===========================
            # ALERTAS PERSONALIZADOS
            # ===========================
            if cpu >= cpu_limite and now_ts - last_alert_times[host]["CPU"] >= cooldown_seconds:
                subject, body = format_alert_message_minimal(host, "CPU", data)
                send_alert_email(subject, body, [email_destino])
                message = f"O uso de CPU está em {cpu}% (limite: {cpu_limite}%)"
                alert_history.append({"host": host, "tipo": "CPU", "valor": f"{cpu}%", "hora": hora})
                save_alert_to_json(host, "CPU", message)
                logging.warning(f"[{host}] 🚨 ALERTA CPU — {cpu}% (limite {cpu_limite}%)")
                last_alert_times[host]["CPU"] = now_ts

            if memory >= memory_limite and now_ts - last_alert_times[host]["Memória"] >= cooldown_seconds:
                subject, body = format_alert_message_minimal(host, "Memória", data)
                send_alert_email(subject, body, [email_destino])
                message = f"O uso de memória está em {memory}% (limite: {memory_limite}%)"
                alert_history.append({"host": host, "tipo": "Memória", "valor": f"{memory}%", "hora": hora})
                save_alert_to_json(host, "Memória", message)
                logging.warning(f"[{host}] 🚨 ALERTA Memória — {memory}% (limite {memory_limite}%)")
                last_alert_times[host]["Memória"] = now_ts

            if disk_usado >= disk_limite and now_ts - last_alert_times[host]["Disco"] >= cooldown_seconds:
                subject, body = format_alert_message_minimal(host, "Disco", data)
                send_alert_email(subject, body, [email_destino])
                message = f"Disco C: {disk_usado}% usado (limite: {disk_limite}%)"
                alert_history.append({"host": host, "tipo": "Disco", "valor": f"{disk_usado}%", "hora": hora})
                save_alert_to_json(host, "Disco", message)
                logging.warning(f"[{host}] 🚨 ALERTA Disco — {disk_usado}% (limite {disk_limite}%)")
                last_alert_times[host]["Disco"] = now_ts

            # Rede: opcional, mantém o padrão
            if (network[0] > 500 or network[1] > 500) and now_ts - last_alert_times[host]["Rede"] >= cooldown_seconds:
                subject, body = format_alert_message_minimal(host, "Rede", data)
                send_alert_email(subject, body, [email_destino])
                message = f"Tráfego elevado: ↑{network[0]:.2f} MB / ↓{network[1]:.2f} MB"
                alert_history.append({
                    "host": host,
                    "tipo": "Rede",
                    "valor": f"↑{network[0]:.2f} MB / ↓{network[1]:.2f} MB",
                    "hora": hora
                })
                save_alert_to_json(host, "Rede", message)
                logging.warning(f"[{host}] 🚨 ALERTA Rede — ↑{network[0]:.2f} / ↓{network[1]:.2f}")
                last_alert_times[host]["Rede"] = now_ts

        except Exception as e:
            logging.error(f"[{host}] ❌ Erro ao verificar alertas: {e}")

    return last_alert_times



# ==================================================
# Gera e envia o resumo diário de alertas
# ==================================================
def generate_daily_alert_report():
    """Cria e envia um e-mail com o resumo dos alertas do dia."""
    if not alert_history:
        logging.info("📭 Nenhum alerta foi disparado hoje — relatório não enviado.")
        return

    date_str = datetime.now().strftime("%d/%m/%Y")
    subject = f"📊 Relatório Diário de Alertas — {date_str}"

    # Monta tabela HTML
    rows = "".join([
        f"<tr>"
        f"<td>{item['hora']}</td>"
        f"<td>{item['host']}</td>"
        f"<td>{item['tipo']}</td>"
        f"<td>{item['valor']}</td>"
        f"</tr>"
        for item in alert_history
    ])

    body = f"""
    <h2>📅 Relatório Diário de Alertas — {date_str}</h2>
    <p>Segue abaixo o resumo dos alertas disparados pelo sistema de monitoramento:</p>
    <table border="1" cellspacing="0" cellpadding="6" style="border-collapse:collapse; font-family:Arial; font-size:13px;">
        <thead style="background-color:#f2f2f2;">
            <tr>
                <th>Horário</th>
                <th>Servidor</th>
                <th>Tipo de Alerta</th>
                <th>Valor</th>
            </tr>
        </thead>
        <tbody>{rows}</tbody>
    </table>
    <br>
    <p>💡 Total de alertas: <b>{len(alert_history)}</b></p>
    <p>Atenciosamente,<br><b>Sistema Central de Monitoramento</b></p>
    """

    try:
        send_alert_email(subject, body)
        logging.info(f"📤 Relatório diário de {len(alert_history)} alertas enviado com sucesso.")
    except Exception as e:
        logging.error(f"❌ Falha ao enviar relatório diário: {e}")

    # Limpa histórico após envio
    alert_history.clear()
