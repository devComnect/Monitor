from monitor_project.modules.alert.alert_email import send_alert_email
from monitor_project.modules.functions.network import get_network_usage
import logging
import time


def alert_network(last_alert_time=None, threshold_mb=500, host="Servidor Local"):
    """
    Verifica se o tráfego de rede (upload/download) ultrapassou o limite definido.
    Envia alerta por e-mail se necessário.
    """
    try:
        sent_mb, recv_mb = get_network_usage()
        logging.info(f"[{host}] Verificando tráfego de rede...")

        if sent_mb > threshold_mb or recv_mb > threshold_mb:
            logging.warning(f"[{host}] Uso de rede acima do limite: Enviado={sent_mb:.1f}MB | Recebido={recv_mb:.1f}MB")

            # Verifica se passou 1h desde o último alerta
            if last_alert_time is None or time.time() - last_alert_time >= 3600:
                subject = f"🚨 Alerta {host}: Uso de Rede Elevado"
                body = (
                    f"O servidor <b>{host}</b> apresentou alto tráfego de rede.<br>"
                    f"<b>Enviado:</b> {sent_mb:.1f} MB<br>"
                    f"<b>Recebido:</b> {recv_mb:.1f} MB"
                )

                send_alert_email(subject, body)
                last_alert_time = time.time()
                logging.info(f"[{host}] E-mail de alerta de rede enviado com sucesso.")

        return last_alert_time

    except Exception as e:
        logging.error(f"Erro ao verificar rede em {host}: {e}")
        raise
