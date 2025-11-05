from monitor_project.modules.growth.folder_growth import monitor_folder_growth
from monitor_project.modules.functions.disk_space import get_disk_space
from monitor_project.modules.graph.disk_graph import generate_disk_graph
from monitor_project.modules.graph.cpu_memory_graph import generate_system_graph
from monitor_project.modules.sender_email.send_email import send_email
import logging


# ==================== Função para gerar relatório semanal ====================
def weekly_report():
    try:
        # Obtém informações do disco: total, usado e livre
        total, used, free = get_disk_space()

        # Monitora crescimento de pastas importantes do sistema
        # Retorna dicionário com last_size, growth_rate, weekly_growth de cada pasta
        growth_data = monitor_folder_growth(folder_paths=['C:/Users', 'C:/Program Files', 'C:/Windows'])

        # Seleciona as 3 pastas com maior taxa de crescimento
        top_folders = sorted(growth_data.items(), key=lambda x: x[1]['growth_rate'], reverse=True)[:3]

        # Prepara o corpo do email com informações importantes
        body = {
            'total': total,  # Espaço total do disco
            'used': used,    # Espaço usado
            'free': free,    # Espaço livre
            'alert': f'O espaço em disco está acima de 90%. Usado: {used / total * 100:.2f}%',  # Mensagem de alerta
            'top_folders': top_folders  # As 3 pastas que mais cresceram
        }

        # Gera gráfico do uso do disco
        disk_graph_path = generate_disk_graph()

        # Gera gráfico de uso do sistema (CPU e memória)
        system_graph_path = generate_system_graph()

        # Envia o email com assunto, corpo e anexos (gráficos)
        send_email('Relatório semanal do espaço em disco C:', body, [disk_graph_path, system_graph_path])
        logging.info("Relatório semanal enviado com sucesso.")

    except Exception as e:
        # Em caso de erro, registra no log e propaga exceção
        logging.error(f"Erro ao gerar o relatório semanal: {e}")
        raise
