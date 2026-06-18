import os
import json
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from datetime import datetime

from database import (
    init_db, get_contratos, get_contrato, save_contrato, delete_contrato,
    get_assinaturas, save_assinatura, delete_assinatura,
    get_config, set_config, salvar_historico, seed_contratos
)
from buscar_notas import listar_notas, buscar_nota_mais_recente, PASTA_BASE, verificar_pastas
from ocr import extrair_dados_nota, extrair_dados_manual
from utils import gerar_documentos_gemini

app = Flask(__name__)
CORS(app)

# Inicializar banco de dados
init_db()
seed_contratos()

# Configuração
GEMINI_API_KEY = get_config('gemini_api_key') or ''

# ─── PROGRESS STATUS DETALHADO ──────────────────────────────────────────────────
progress_status = {
    "show": False,
    "label": "",
    "pct": 0,
    "step": "",
    "detalhes": [],
    "dados_nf": None
}

def set_progress(show, label="", pct=None, step="", detalhe=""):
    """Atualiza o progresso com detalhes"""
    global progress_status
    progress_status["show"] = show
    if label:
        progress_status["label"] = label
    if pct is not None:
        progress_status["pct"] = pct
    if step:
        progress_status["step"] = step
    if detalhe:
        progress_status["detalhes"].append({
            "tempo": datetime.now().strftime("%H:%M:%S"),
            "msg": detalhe
        })
        if len(progress_status["detalhes"]) > 30:
            progress_status["detalhes"] = progress_status["detalhes"][-30:]

def set_dados_nf(dados):
    global progress_status
    progress_status["dados_nf"] = dados

@app.route('/')
def index():
    contratos = get_contratos()
    assinaturas = get_assinaturas()
    return render_template('index.html', contratos=contratos, assinaturas=assinaturas)

@app.route('/api/contratos')
def api_contratos():
    return jsonify(get_contratos())

@app.route('/api/contrato/<contrato_id>')
def api_contrato(contrato_id):
    contrato = get_contrato(contrato_id)
    if not contrato:
        return jsonify({'error': 'Contrato não encontrado'}), 404
    return jsonify(contrato)

@app.route('/api/contrato', methods=['POST'])
def api_salvar_contrato():
    data = request.json
    try:
        save_contrato(data)
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/contrato/<contrato_id>', methods=['DELETE'])
def api_remover_contrato(contrato_id):
    try:
        delete_contrato(contrato_id)
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/assinaturas')
def api_assinaturas():
    return jsonify(get_assinaturas())

@app.route('/api/assinatura', methods=['POST'])
def api_salvar_assinatura():
    data = request.json
    try:
        save_assinatura(data)
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/assinatura/<int:assinatura_id>', methods=['DELETE'])
def api_remover_assinatura(assinatura_id):
    try:
        delete_assinatura(assinatura_id)
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/config', methods=['GET', 'POST'])
def api_config():
    global GEMINI_API_KEY
    if request.method == 'POST':
        data = request.json
        if 'gemini_api_key' in data:
            GEMINI_API_KEY = data['gemini_api_key']
            set_config('gemini_api_key', GEMINI_API_KEY)
        return jsonify({'success': True})
    return jsonify({'gemini_api_key': GEMINI_API_KEY})

@app.route('/api/notas/<contrato_id>')
def api_buscar_notas(contrato_id):
    mes = request.args.get('mes')
    ano = request.args.get('ano')
    if mes and ano:
        mes = int(mes)
        ano = int(ano)
    arquivos = listar_notas(contrato_id, mes, ano)
    return jsonify(arquivos)

@app.route('/api/debug/pastas')
def api_debug_pastas():
    """Rota de debug para verificar pastas"""
    return jsonify(verificar_pastas())

@app.route('/api/gerar', methods=['POST'])
def api_gerar():
    data = request.json
    contrato_id = data.get('contrato_id')
    mes = data.get('mes')
    observacao = data.get('observacao', '')
    entrada_manual = data.get('entrada_manual', True)
    
    contrato = get_contrato(contrato_id)
    if not contrato:
        return jsonify({'error': 'Contrato não encontrado'}), 404
    
    # Limpar progresso anterior
    global progress_status
    progress_status["detalhes"] = []
    progress_status["dados_nf"] = None
    progress_status["show"] = True
    
    try:
        set_progress(True, "Iniciando processamento...", 5, "inicio", "🔍 Iniciando processamento...")
        
        if entrada_manual:
            set_progress(True, "Usando dados manuais...", 10, "manual", "✏️ Usando dados inseridos manualmente")
            numero = data.get('numero_nf')
            valor = data.get('valor_nf')
            dados_nf = extrair_dados_manual(numero, valor)
            set_dados_nf(dados_nf)
            set_progress(True, "Dados manuais carregados", 20, "manual", f"📄 Nota Nº {numero} - R$ {valor}")
        else:
            set_progress(True, "Buscando nota na rede...", 10, "busca", "🔍 Procurando nota fiscal na pasta de rede...")
            
            arquivo_nota = buscar_nota_mais_recente(contrato_id)
            if not arquivo_nota:
                return jsonify({'error': f'Nenhuma nota fiscal encontrada para {contrato_id}. Use entrada manual.'}), 404
            
            nome_arquivo = os.path.basename(arquivo_nota)
            set_progress(True, "Nota encontrada!", 15, "busca", f"📁 Nota encontrada: {nome_arquivo}")
            
            set_progress(True, "Lendo nota com IA...", 25, "ocr", "🤖 Enviando nota para IA (Gemini)...")
            
            def on_ocr_model_change(model):
                set_progress(True, f"Usando modelo: {model}", 30, "ocr", f"🧠 Modelo ativo: {model}")
            
            dados_nf = extrair_dados_nota(GEMINI_API_KEY, arquivo_nota, mes, on_ocr_model_change)
            set_dados_nf(dados_nf)
            
            set_progress(True, "Dados extraídos!", 40, "ocr", 
                f"📄 Nota Nº {dados_nf.get('numero_nf', 'N/A')} - R$ {dados_nf.get('valor_numerico', 'N/A')}")
            set_progress(True, "Dados extraídos!", 40, "ocr", 
                f"📅 Mês: {dados_nf.get('mes_referencia', 'N/A')}")
        
        is_ntsec = contrato.get('tipo') == 'ntsec'
        if is_ntsec:
            nf1 = data.get('nf1', {})
            nf2 = data.get('nf2', {})
            dados_nf = {'nf1': nf1, 'nf2': nf2}
            set_progress(True, "Modo NTSEC", 45, "ntsec", "📄 Processando duas notas fiscais")
        
        set_progress(True, "Gerando documentos...", 50, "geracao", "📝 Criando Parecer e Despacho...")
        
        def on_doc_model_change(model):
            set_progress(True, f"Gerando com: {model}", 60, "geracao", f"🧠 Gerando documentos com {model}")
        
        assinaturas = get_assinaturas()
        docs = gerar_documentos_gemini(
            GEMINI_API_KEY,
            dados_nf,
            contrato,
            mes,
            is_ntsec,
            lambda m: set_progress(True, f"Gerando com {m}...", 60),
            assinaturas
        )
        set_progress(True, "Documentos gerados!", 90, "concluido", "✅ Parecer e Despacho gerados com sucesso!")
        
        historico_data = {
            'contrato_id': contrato_id,
            'mes': mes,
            'nota_numero': dados_nf.get('numero_nf', ''),
            'nota_valor': dados_nf.get('valor_numerico', ''),
            'parecer': docs['parecer'],
            'despacho': docs['despacho'],
            'observacao': observacao
        }
        salvar_historico(historico_data)
        
        set_progress(True, "✅ Concluído!", 100, "fim", "🎉 Processo finalizado com sucesso!")
        
        return jsonify({
            'success': True,
            'dados_nf': dados_nf,
            'parecer': docs['parecer'],
            'despacho': docs['despacho']
        })
        
    except Exception as e:
        set_progress(False, "❌ Erro", 0, "erro", f"❌ Erro: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/progress')
def api_progress():
    global progress_status
    return jsonify({
        'show': progress_status.get('show', False),
        'label': progress_status.get('label', ''),
        'pct': progress_status.get('pct', 0),
        'step': progress_status.get('step', ''),
        'detalhes': progress_status.get('detalhes', []),
        'dados_nf': progress_status.get('dados_nf', None)
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)