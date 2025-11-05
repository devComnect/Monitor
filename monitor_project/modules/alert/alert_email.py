from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
import smtplib
import logging
import os


def send_alert_email(subject, body, attachment_paths=None):
    """
    Envia e-mail HTML de alerta individual (CPU, Memória, Disco ou Rede).
    """
    try:
        sender_email = 'rafaelzerort@gmail.com'
        receiver_email = ['esilva@comnect.com.br']  # pode ser lista de destinatários

        # Lê a senha do arquivo seguro
        with open('senha_rafaelzero.txt') as f:
            password = f.readline().strip()

        # Monta a mensagem principal
        msg = MIMEMultipart("related")
        msg['From'] = sender_email
        msg['To'] = ', '.join(receiver_email)
        msg['Subject'] = subject

        # Corpo HTML do e-mail (com estilo consistente e formatação limpa)
        html = f"""
        <html>
        <head>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    background-color: #f7f7f7;
                    margin: 0;
                    padding: 0;
                }}
                .container {{
                    background-color: #ffffff;
                    border-radius: 10px;
                    padding: 20px;
                    margin: 20px auto;
                    max-width: 600px;
                    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.15);
                }}
                .title {{
                    font-size: 20px;
                    font-weight: bold;
                    color: #d9534f;
                    text-align: center;
                    margin-bottom: 10px;
                }}
                .details {{
                    background-color: #fafafa;
                    border-left: 4px solid #d9534f;
                    padding: 12px 15px;
                    border-radius: 6px;
                    font-size: 15px;
                    color: #333;
                    line-height: 1.5;
                }}
                b {{
                    color: #000;
                }}
                .footer {{
                    text-align: center;
                    font-size: 12px;
                    color: #777;
                    margin-top: 20px;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="title">{subject}</div>
                <div class="details">
                    {body}
                </div>
                {"<img src='cid:disk_graph' alt='Gráfico' style='width:100%;margin-top:15px;border-radius:8px;'/>" if attachment_paths else ""}
                <div class="footer">
                    ⚙️ Monitoramento Automático do Sistema<br>
                    <span style="color:#999;">Este e-mail foi gerado automaticamente — não responda.</span>
                </div>
            </div>
        </body>
        </html>
        """

        msg.attach(MIMEText(html, 'html'))

        # Anexa imagens (como gráficos de uso, se houver)
        if attachment_paths:
            for attachment_path in attachment_paths:
                if os.path.exists(attachment_path):
                    with open(attachment_path, 'rb') as f:
                        img_data = f.read()
                        image = MIMEImage(img_data, name=os.path.basename(attachment_path))
                        image.add_header('Content-ID', '<disk_graph>')
                        msg.attach(image)

        # Envio via Gmail com SSL
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(sender_email, password)
            server.sendmail(sender_email, receiver_email, msg.as_string())

        logging.info(f"E-mail de alerta enviado: {subject}")

    except Exception as e:
        logging.error(f"Erro ao enviar e-mail de alerta: {e}")
