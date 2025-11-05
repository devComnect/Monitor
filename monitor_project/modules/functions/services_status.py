import psutil

# Detecta se se algo parou

# Retorna status dos principais serviços do Windows
def get_services_status():
    services_list = ["Dnscache", "IperiusService", "MSSQLSERVER", "Spooler", "W32Time"]
    status_info = {}

    for service_name in services_list:
        try:
            service = psutil.win_service_get(service_name)
            info = service.as_dict()
            status_info[service_name] = info['status'] # running / stopped
        except Exception:
            status_info[service_name] = 'não encontrado'

    return status_info