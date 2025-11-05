import psutil

# Evita superaquecimento da CPU 
def get_cpu_temperature():
    try:
        temps = psutil.sensors_temperatures()
        if not temps:
            return {'cpu_temp': None, 'status': 'não suportado'}
        
        for name, entries in temps.items():
            for entry in entries:
                if entry.current:
                    return {'cpu_temp': entry.current, 'status': 'ok'}
        return {'cpu_temp': None, 'status': 'sem dados'}
    except Exception as e:
        return {'cpu_temp': None, 'status': str(e)}