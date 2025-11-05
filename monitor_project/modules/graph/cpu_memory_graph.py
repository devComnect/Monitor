import plotly.graph_objects as go
import logging
from monitor_project.modules.functions.cpu_memory import get_cpu_usage, get_memory_usage


# Função para gerar gráficos de uso de CPU e Memória
def generate_system_graph():
    try:
        cpu_percent = get_cpu_usage()
        memory_percent = get_memory_usage()

        # Criando gráfico de barras com Plotly
        fig = go.Figure(data=[ 
            go.Bar(name='CPU', x=['CPU'], y=[cpu_percent], marker_color='red'),
            go.Bar(name='Memória RAM', x=['Memória RAM'], y=[memory_percent], marker_color='green')
        ])

        # Adicionando títulos e formatação
        fig.update_layout(
            title='Uso do Sistema: CPU e Memória RAM',
            xaxis_title='Componentes',
            yaxis_title='Uso (%)',
            barmode='group',  # Barra agrupada
            template='plotly_dark',  # Tema escuro para o gráfico
            height=500,  # Definindo altura do gráfico
            yaxis=dict(range=[0, 100])  # Definindo o range do eixo Y de 0 a 100%
        )

        # Salvando o gráfico como uma imagem PNG
        graph_path = 'system_usage_graph.png'
        fig.write_image(graph_path)  # Usando Kaleido para salvar como imagem
        logging.info(f"Gráfico de uso do sistema gerado: {graph_path}")
        return graph_path
    except Exception as e:
        logging.error(f"Erro ao gerar gráfico de uso do sistema: {e}")
        raise