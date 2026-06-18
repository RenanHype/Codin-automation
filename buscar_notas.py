import os
from pathlib import Path
from datetime import datetime

PASTA_BASE = r"\\columbia\BACKUP\GERENCIAIS\ASSTIN\ASSTIN 2024\Controle de Contratos\NOTAS 2026"

PASTAS_CONTRATOS = {
    "DADY_ILHA": "DADY ILHA",
    "ZIMBRA": "ZIMBRA",
    "CLARO": "CLARO",
    "VIVO": "VIVO",
    "SIMPRESS": "SIMPRESS",
    "DATACORPORE": "DATACORPORE",
    "GIGALINK": "GIGALINK",
    "NTSEC": "NTSEC",
}

MESES = {
    1: "JANEIRO",
    2: "FEVEREIRO",
    3: "MARÇO",
    4: "ABRIL",
    5: "MAIO",
    6: "JUNHO",
    7: "JULHO",
    8: "AGOSTO",
    9: "SETEMBRO",
    10: "OUTUBRO",
    11: "NOVEMBRO",
    12: "DEZEMBRO"
}

def listar_notas(contrato_id, mes=None, ano=None):
    """
    Lista notas fiscais para um contrato específico.
    1. Primeiro tenta encontrar pelo mês/ano
    2. Se não encontrar, retorna a nota mais recente (última modificação)
    """
    if mes is None or ano is None:
        now = datetime.now()
        mes = now.month
        ano = now.year
    
    pasta_contrato = PASTAS_CONTRATOS.get(contrato_id)
    if not pasta_contrato:
        return []
    
    caminho = Path(PASTA_BASE) / pasta_contrato
    
    if not caminho.exists():
        return []
    
    mes_extenso = MESES.get(mes, "").upper()
    mes_num = f"{mes:02d}"
    ano_str = str(ano)
    
    # ─── 1. TENTA ENCONTRAR PELO MÊS/ANO ──────────────────────────────────────
    arquivos_encontrados = []
    
    for arquivo in caminho.glob("*.*"):
        if arquivo.suffix.lower() not in ['.pdf', '.jpg', '.jpeg', '.png', '.tiff']:
            continue
        
        nome = arquivo.name.upper()
        
        # Verifica se tem o mês (por extenso ou número) E o ano
        tem_mes = mes_extenso in nome or mes_num in nome
        tem_ano = ano_str in nome
        
        if tem_mes and tem_ano:
            arquivos_encontrados.append({
                'nome': arquivo.name,
                'caminho': str(arquivo),
                'tamanho': arquivo.stat().st_size,
                'modificado': datetime.fromtimestamp(arquivo.stat().st_mtime),
                'mes_ano_encontrado': True
            })
    
    # ─── 2. SE NÃO ENCONTROU COM MÊS/ANO, TENTA SÓ PELO MÊS ──────────────────
    if not arquivos_encontrados:
        for arquivo in caminho.glob("*.*"):
            if arquivo.suffix.lower() not in ['.pdf', '.jpg', '.jpeg', '.png', '.tiff']:
                continue
            
            nome = arquivo.name.upper()
            tem_mes = mes_extenso in nome or mes_num in nome
            
            if tem_mes:
                arquivos_encontrados.append({
                    'nome': arquivo.name,
                    'caminho': str(arquivo),
                    'tamanho': arquivo.stat().st_size,
                    'modificado': datetime.fromtimestamp(arquivo.stat().st_mtime),
                    'mes_ano_encontrado': True
                })
    
    # ─── 3. SE AINDA NÃO ENCONTROU, PEGA A MAIS RECENTE ──────────────────────
    if not arquivos_encontrados:
        # Pega TODOS os arquivos da pasta
        for arquivo in caminho.glob("*.*"):
            if arquivo.suffix.lower() in ['.pdf', '.jpg', '.jpeg', '.png', '.tiff']:
                arquivos_encontrados.append({
                    'nome': arquivo.name,
                    'caminho': str(arquivo),
                    'tamanho': arquivo.stat().st_size,
                    'modificado': datetime.fromtimestamp(arquivo.stat().st_mtime),
                    'mes_ano_encontrado': False
                })
    
    # Ordena por data de modificação (mais recente primeiro)
    arquivos_encontrados.sort(key=lambda x: x['modificado'], reverse=True)
    
    return arquivos_encontrados

def buscar_nota_mais_recente(contrato_id, mes=None, ano=None):
    """
    Retorna a nota mais recente que bate com o mês/ano, ou a mais recente da pasta
    """
    arquivos = listar_notas(contrato_id, mes, ano)
    if arquivos:
        return arquivos[0]['caminho']
    return None

def verificar_pastas():
    """Verifica quais contratos têm pastas e notas"""
    resultado = {}
    for contrato_id, pasta in PASTAS_CONTRATOS.items():
        caminho = Path(PASTA_BASE) / pasta
        if caminho.exists():
            arquivos = list(caminho.glob("*.*"))
            notas = [f for f in arquivos if f.suffix.lower() in ['.pdf', '.jpg', '.jpeg', '.png', '.tiff']]
            resultado[contrato_id] = {
                "pasta_existe": True,
                "quantidade_arquivos": len(arquivos),
                "quantidade_notas": len(notas),
                "arquivos": [f.name for f in notas[:10]]
            }
        else:
            resultado[contrato_id] = {
                "pasta_existe": False,
                "quantidade_arquivos": 0,
                "quantidade_notas": 0,
                "arquivos": []
            }
    return resultado