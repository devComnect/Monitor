from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
import smtplib
import logging
import os

# Função para gerar alerta baseado no uso do disco
def get_disk_alert(used, total):
    used_percent = (used / total) * 100
    if used_percent >= 85:
        return "🚨 Atenção! O disco está crítico: {:.0f}% usado.".format(used_percent), '#fdecea', '#E74C3C'
    elif used_percent >= 70:
        return "⚠️ Aviso: O disco está alto: {:.0f}% usado.".format(used_percent), '#fff8e1', '#F39C12'
    else:
        return "✅ O disco está em bom estado: {:.0f}% usado.".format(used_percent), '#eafaf1', '#27AE60'


# Função para gerar corpo HTML do e-mail
def generate_email_html(subject, body):
    alert_text, alert_bg, alert_color = get_disk_alert(body['used'], body['total'])
    used_percent = (body['used'] / body['total']) * 100

    html = f"""
    <html>
    <head>
        <style>
            body {{
                font-family: Arial, sans-serif; 
                font-size: 14px; 
                color: #333; 
                background-color: #f6f8fa; 
                margin: 0; padding: 0;
            }}
            .container {{
                width: 90%; 
                max-width: 700px; 
                margin: 20px auto; 
                background-color: #ffffff; 
                border-radius: 10px; 
                box-shadow: 0 4px 10px rgba(0,0,0,0.1); 
                padding: 20px;
            }}
            h2 {{
                color: #2C3E50; 
                border-bottom: 2px solid #2980B9; 
                padding-bottom: 5px;
            }}
            .section {{
                margin-bottom: 20px;
            }}
            .alert {{
                color: {alert_color}; 
                font-weight: bold; 
                padding: 10px; 
                background-color: {alert_bg}; 
                border-left: 5px solid {alert_color};
                border-radius: 5px;
            }}
            .info {{
                color: #3498DB; 
                padding: 10px; 
                background-color: #eaf4fd; 
                border-left: 5px solid #3498DB;
                border-radius: 5px;
            }}
            .progress {{
                width: 100%;
                background-color: #eee;
                border-radius: 8px;
                margin-top: 8px;
                height: 20px;
                overflow: hidden;
            }}
            .progress-bar {{
                width: {used_percent:.0f}%;
                background-color: {alert_color};
                height: 100%;
                text-align: center;
                color: white;
                font-weight: bold;
                font-size: 12px;
            }}
            table {{
                width: 100%; 
                border-collapse: collapse; 
                margin-top: 10px;
            }}
            th, td {{
                padding: 10px; 
                text-align: left; 
            }}
            th {{
                background-color: #2980B9; 
                color: white; 
            }}
            td {{
                background-color: #f4f4f4;
            }}
            img {{
                display: block; 
                margin: 10px auto; 
                max-width: 100%;
                border-radius: 10px;
                box-shadow: 0 4px 10px rgba(0,0,0,0.1);
            }}
            .footer {{
                font-size: 12px; 
                color: #7F8C8D; 
                text-align: center; 
                margin-top: 20px;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h2>{subject}</h2>

            <div class="section info">
                <p>📊 <strong>Resumo do Espaço em Disco:</strong></p>
                <p>
                    <strong>Total:</strong> {body['total']:.2f} GB<br>
                    <strong>Usado:</strong> {body['used']:.2f} GB<br>
                    <strong>Disponível:</strong> {body['free']:.2f} GB
                </p>
            </div>

            <div class="section alert">
                {alert_text}
                <div class="progress">
                    <div class="progress-bar">{used_percent:.0f}%</div>
                </div>
            </div>

            <div class="section">
                <p>📁 <strong>Top 3 Pastas com Maior Crescimento:</strong></p>
                <table>
                    <tr>
                        <th>Pasta</th>
                        <th>Crescimento (GB/h)</th>
                        <th>Tamanho Atual (GB)</th>
                        <th>Crescimento Semanal (GB)</th>
                    </tr>
    """
    for folder, data in body['top_folders']:
        html += f"""
                    <tr>
                        <td>{folder}</td>
                        <td>{data['growth_rate']:.2f} GB/h</td>
                        <td>{data['last_size'] / 1024:.1f} GB</td>
                        <td>{data['weekly_growth']:.2f} GB</td>
                    </tr>
        """
    html += f"""
                </table>
            </div>

            <div class="section">
                <p>📈 <strong>Gráficos do Sistema:</strong></p>
                <img src="cid:system_graph" alt="Gráfico de uso do Sistema" />
            </div>

            <p class="footer">Este e-mail foi gerado automaticamente pelo sistema de monitoramento.</p>
        </div>
    </body>
    </html>
    """
    return html


# Função principal para enviar o e-mail
def send_email(subject, body, attachment_paths=[]):
    try:
        sender_email = 'rafaelzerort@gmail.com'
        receiver_email = ['esilva@comnect.com.br', 'rafaelndsilva0@gmail.com']

        with open('senha_rafaelzero.txt') as f:
            senha = f.readlines()
        password = senha[0].strip()

        # Cria corpo HTML
        html_body = generate_email_html(subject, body)

        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = ', '.join(receiver_email)
        msg['Subject'] = subject
        msg.attach(MIMEText(html_body, 'html'))

        # Anexa gráficos
        for attachment_path in attachment_paths:
            if not os.path.exists(attachment_path):
                logging.warning(f"Arquivo {attachment_path} não encontrado, será ignorado.")
                continue

            with open(attachment_path, 'rb') as f:
                img_data = f.read()
                image = MIMEImage(img_data)
                image.add_header('Content-ID', '<system_graph>')
                msg.attach(image)

        # Envia e-mail
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(sender_email, password)
            server.sendmail(sender_email, receiver_email, msg.as_string())

        logging.info('E-mail enviado com sucesso.')

    except Exception as e:
        logging.error(f"Erro ao enviar o e-mail: {e}")
        raise
    
