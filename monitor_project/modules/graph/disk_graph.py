import plotly.graph_objects as go
import logging
from monitor_project.modules.functions.disk_space import get_disk_space

# Função para gerar o gráfico de uso do disco
def generate_disk_graph():
    try:
        total, used, free = get_disk_space()

        # Criando gráfico de barras com Plotly
        fig = go.Figure(data=[ 
            go.Bar(name='Total', x=['Disco C:'], y=[total], marker_color='blue'),
            go.Bar(name='Usado', x=['Disco C:'], y=[used], marker_color='orange'),
            go.Bar(name='Livre', x=['Disco C:'], y=[free], marker_color='green')
        ])

        # Adicionando títulos e formatação
        fig.update_layout(
            title='Uso do Disco C:',
            xaxis_title='C: Drive',
            yaxis_title='Espaço (GB)',
            barmode='group',
            template='plotly_dark',
            height=500
        )

        # Salvando o gráfico como um arquivo PNG (alteração feita aqui)
        graph_path = 'disk_usage_graph.png'
        fig.write_image(graph_path)  # Usando o método `write_image` do Plotly

        logging.info(f"Gráfico de uso do disco gerado: {graph_path}")
        return graph_path
    except Exception as e:
        logging.error(f"Erro ao gerar gráfico de uso do disco: {e}")
        raise