import sqlite3
import json
from datetime import datetime

DB_PATH = "codin.db"

def init_db():
    """Cria as tabelas do banco de dados"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Tabela de contratos
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS contratos (
            id TEXT PRIMARY KEY,
            label TEXT NOT NULL,
            nome_desp TEXT NOT NULL,
            numero_contrato TEXT NOT NULL,
            clausula TEXT NOT NULL,
            servico1 TEXT,
            servico2 TEXT,
            favorecido TEXT NOT NULL,
            tipo TEXT DEFAULT 'normal',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Tabela de assinaturas
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS assinaturas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            cargo TEXT NOT NULL,
            matricula TEXT NOT NULL,
            ordem INTEGER DEFAULT 0,
            active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Tabela de configurações (chave-valor)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS configuracoes (
            chave TEXT PRIMARY KEY,
            valor TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Tabela de histórico (opcional, mas útil)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS historico (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            contrato_id TEXT,
            mes TEXT,
            nota_numero TEXT,
            nota_valor TEXT,
            parecer TEXT,
            despacho TEXT,
            observacao TEXT,
            criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (contrato_id) REFERENCES contratos(id)
        )
    ''')
    
    conn.commit()
    conn.close()

def get_contratos():
    """Retorna todos os contratos"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM contratos ORDER BY label')
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def get_contrato(contrato_id):
    """Retorna um contrato específico"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM contratos WHERE id = ?', (contrato_id,))
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None

def save_contrato(data):
    """Salva ou atualiza um contrato"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        INSERT OR REPLACE INTO contratos (
            id, label, nome_desp, numero_contrato, clausula,
            servico1, servico2, favorecido, tipo, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
    ''', (
        data['id'], data['label'], data['nome_desp'],
        data['numero_contrato'], data['clausula'],
        data.get('servico1', ''), data.get('servico2', ''),
        data['favorecido'], data.get('tipo', 'normal')
    ))
    
    conn.commit()
    conn.close()

def delete_contrato(contrato_id):
    """Remove um contrato"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM contratos WHERE id = ?', (contrato_id,))
    conn.commit()
    conn.close()

def get_assinaturas():
    """Retorna lista de assinaturas ativas"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM assinaturas WHERE active = 1 ORDER BY ordem')
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]

def save_assinatura(data):
    """Salva uma assinatura"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    if 'id' in data and data['id']:
        cursor.execute('''
            UPDATE assinaturas 
            SET nome = ?, cargo = ?, matricula = ?, ordem = ?, active = ?
            WHERE id = ?
        ''', (data['nome'], data['cargo'], data['matricula'], data.get('ordem', 0), data.get('active', 1), data['id']))
    else:
        cursor.execute('''
            INSERT INTO assinaturas (nome, cargo, matricula, ordem, active)
            VALUES (?, ?, ?, ?, ?)
        ''', (data['nome'], data['cargo'], data['matricula'], data.get('ordem', 0), data.get('active', 1)))
    
    conn.commit()
    conn.close()

def delete_assinatura(assinatura_id):
    """Remove uma assinatura"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM assinaturas WHERE id = ?', (assinatura_id,))
    conn.commit()
    conn.close()

def get_config(chave):
    """Retorna o valor de uma configuração"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT valor FROM configuracoes WHERE chave = ?', (chave,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else None

def set_config(chave, valor):
    """Salva uma configuração"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT OR REPLACE INTO configuracoes (chave, valor, updated_at)
        VALUES (?, ?, CURRENT_TIMESTAMP)
    ''', (chave, valor))
    conn.commit()
    conn.close()

def salvar_historico(data):
    """Salva o histórico de uma geração"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO historico (contrato_id, mes, nota_numero, nota_valor, parecer, despacho, observacao)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (data['contrato_id'], data['mes'], data['nota_numero'], data['nota_valor'], data['parecer'], data['despacho'], data.get('observacao', '')))
    conn.commit()
    conn.close()

def seed_contratos():
    """Popula os contratos iniciais se estiver vazio"""
    contratos = get_contratos()
    if contratos:
        return
    
    contratos_iniciais = [
        {
            "id": "DADY_ILHA",
            "label": "DADY ILHA",
            "nome_desp": "Dady Ilha Soluções Integradas Ltda.",
            "numero_contrato": "018/2022",
            "clausula": "7ª",
            "servico1": "solução continuada de impressão, cópia e digitalização corporativa",
            "servico2": "",
            "favorecido": "DADY ILHA SOLUCOES INTEGRADAS LTDA",
            "tipo": "normal"
        },
        {
            "id": "ZIMBRA",
            "label": "ZIMBRA / PRODERJ",
            "nome_desp": "PRODERJ Centro de Tecnologia de Informação e Comunicação do Estado do Rio de Janeiro",
            "numero_contrato": "009/2022",
            "clausula": "7ª",
            "servico1": "Hospedagem de Mensageria Eletrônica, incluindo armazenamento de arquivo na nuvem, infraestrutura de hardware, software, armazenamento, backup dos dados, segurança e monitoramento",
            "servico2": "",
            "favorecido": "PRODERJ CENTRO DE TECNOLOGIA DE INFORMAÇÃO E COMUNICAÇÃO DO ESTADO DO RIO DE JANEIRO",
            "tipo": "normal"
        },
        {
            "id": "CLARO",
            "label": "CLARO",
            "nome_desp": "Claro S/A",
            "numero_contrato": "002/2022",
            "clausula": "3ª",
            "servico1": "acesso à internet",
            "servico2": "",
            "favorecido": "CLARO S/A (FILIAL)",
            "tipo": "normal"
        },
        {
            "id": "VIVO",
            "label": "VIVO",
            "nome_desp": "Telefônica Brasil S/A (Vivo)",
            "numero_contrato": "006/2024",
            "clausula": "3ª",
            "servico1": "telefonia fixa",
            "servico2": "",
            "favorecido": "TELEFÔNICA BRASIL S/A (VIVO)",
            "tipo": "normal"
        },
        {
            "id": "SIMPRESS",
            "label": "SIMPRESS",
            "nome_desp": "Simpress Comércio, Locação e Serviços Ltda.",
            "numero_contrato": "001/2024",
            "clausula": "8ª",
            "servico1": "locação de computadores",
            "servico2": "",
            "favorecido": "SIMPRESS COMÉRCIO, LOCAÇÃO E SERVIÇOS LTDA.",
            "tipo": "normal"
        },
        {
            "id": "DATACORPORE",
            "label": "DATACORPORE",
            "nome_desp": "Data Corpore Serviços de Telecomunicações e Informática Ltda.",
            "numero_contrato": "014/2022",
            "clausula": "7ª",
            "servico1": "locação de acesso à internet",
            "servico2": "",
            "favorecido": "DATA CORPORE SERVIÇOS DE TELECOMUNICAÇÕES E INFORMATICA LTDA",
            "tipo": "normal"
        },
        {
            "id": "GIGALINK",
            "label": "GIGALINK",
            "nome_desp": "Gigalink de Nova Friburgo Soluções em Rede Multimídia Ltda.",
            "numero_contrato": "010/2025",
            "clausula": "3ª",
            "servico1": "acesso à internet (unidade Campos)",
            "servico2": "",
            "favorecido": "GIGALINK DE NOVA FRIBURGO SOLUÇÕES EM REDE MULTIMÍDIA LTDA",
            "tipo": "normal"
        },
        {
            "id": "NTSEC",
            "label": "NTSEC",
            "nome_desp": "NTSEC Soluções em Teleinformática Ltda.",
            "numero_contrato": "011/2022",
            "clausula": "7ª",
            "servico1": "licenças de software para solução antivírus",
            "servico2": "suporte técnico para solução antivírus — estações de trabalho e servidores",
            "favorecido": "NTSEC SOLUÇÕES EM TELEINFORMÁTICA LTDA",
            "tipo": "ntsec"
        }
    ]
    
    for contrato in contratos_iniciais:
        save_contrato(contrato)