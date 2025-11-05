import psutil

# Mostra quais processos estão sobrecarregando o servidor
# Ideal pra diagnosticar lentidão repentina.

def get_top_processes(limit=5):
    process_list = []
    for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
        try:
            process_list.append(proc.info)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    top_cpu = sorted(process_list, key=lambda x: x['cpu_percent'], reverse=True)[:limit]
    top_mem = sorted(process_list, key=lambda x: x['memory_percent'], reverse=True)[:limit]

    return {
        'top_cpu': top_cpu,
        'top_memory': top_mem
    }
