import re
import json
import base64
import requests
from typing import Dict, Any, Optional, Tuple
from io import BytesIO
from PIL import Image
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ─── Cadeia de fallback de modelos ────────────────────────────────────────────
MODEL_CHAIN = [
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-2.0-flash-lite",
    "gemini-2.5-flash-lite",
]

# ─── Verifica se erro é de quota ──────────────────────────────────────────────
def is_quota_error(status: int, message: str = "") -> bool:
    if status in [429, 403]:
        return True
    msg = message.lower()
    keywords = ["quota", "rate", "limit", "resource_exhausted"]
    return any(kw in msg for kw in keywords)

# ─── Chamada Gemini com fallback automático ───────────────────────────────────
def chamar_gemini_com_fallback(
    gemini_key: str,
    body: Dict[str, Any],
    on_model_change: Optional[callable] = None
) -> Tuple[Dict[str, Any], str]:
    last_error = None
    
    for model in MODEL_CHAIN:
        try:
            if on_model_change:
                on_model_change(model)
            
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={gemini_key}"
            
            response = requests.post(
                url,
                headers={"Content-Type": "application/json"},
                json=body,
                timeout=60
            )
            
            if response.status_code != 200:
                error_data = response.json()
                msg = error_data.get("error", {}).get("message", "")
                
                if is_quota_error(response.status_code, msg):
                    logger.warning(f"[Fallback] {model}: quota esgotada, tentando próximo...")
                    last_error = Exception(f"{model}: quota esgotada")
                    continue
                
                raise Exception(f"Gemini ({model}): {msg or response.status_code}")
            
            data = response.json()
            return data, model
            
        except requests.exceptions.Timeout:
            logger.warning(f"[Fallback] {model}: timeout, tentando próximo...")
            last_error = Exception(f"{model}: timeout")
            continue
        except Exception as e:
            if "quota esgotada" in str(e) or "Fallback" in str(e):
                last_error = e
                continue
            raise e
    
    raise Exception(
        f"Todos os modelos atingiram o limite de quota. Tente novamente em alguns minutos.\n"
        f"Último erro: {str(last_error)}"
    )

# ─── Chamada Gemini simples com fallback ──────────────────────────────────────
def chamar_gemini(
    gemini_key: str,
    prompt: str,
    on_model_change: Optional[callable] = None
) -> Dict[str, Any]:
    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.2, "topP": 0.3}
    }
    
    data, model = chamar_gemini_com_fallback(gemini_key, body, on_model_change)
    
    text = data.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
    
    if not text or not text.strip():
        raise Exception(f"Resposta vazia do modelo {model}")
    
    return {"text": text.strip(), "model": model}

# ─── Compressão de imagem ──────────────────────────────────────────────────────
def compress_image(base64_data: str, mime_type: str, max_size: int = 2 * 1024 * 1024) -> str:
    try:
        image_data = base64.b64decode(base64_data)
        img = Image.open(BytesIO(image_data))
        
        width, height = img.size
        quality = 85
        
        while len(image_data) > max_size and width > 100 and height > 100:
            width = int(width * 0.9)
            height = int(height * 0.9)
            img = img.resize((width, height), Image.Resampling.LANCZOS)
            
            buffer = BytesIO()
            img.save(buffer, format=img.format or 'JPEG', quality=quality)
            image_data = buffer.getvalue()
            quality -= 5
        
        return base64.b64encode(image_data).decode('utf-8')
    
    except Exception as e:
        logger.warning(f"Erro ao comprimir imagem: {e}")
        return base64_data

# ─── Validação de dados OCR ────────────────────────────────────────────────────
def validar_ocr_dados(dados: Dict[str, Any]) -> bool:
    required = ["numero_nf", "valor_numerico", "mes_referencia"]
    for field in required:
        if not dados.get(field) or len(str(dados[field]).strip()) < 2:
            return False
    
    valor = str(dados["valor_numerico"]).strip()
    pattern = r'^\d{1,3}(\.\d{3})*(,\d{2})?$|^\d+(,\d{2})?$'
    return bool(re.match(pattern, valor))

# ─── Corrige "zero centavos" no valor por extenso ────────────────────────────
def corrigir_extenso(extenso: str) -> str:
    if not extenso:
        return extenso
    return (extenso
            .replace("e zero centavos", "")
            .replace("zero centavos", "")
            .replace("00 centavos", "")
            .strip())

# ─── Formata valor numérico ────────────────────────────────────────────────────
def formatar_valor(valor) -> str:
    if not valor:
        return str(valor)
    
    valor_str = str(valor).replace('.', '').replace(',', '.')
    try:
        numero = float(valor_str)
        return f"{numero:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
    except ValueError:
        return str(valor)

# ─── ASSINATURA PADRÃO ─────────────────────────────────────────────────────────
ASSINATURA_PADRAO = """Atenciosamente,

Pedro Vares Raposo Ferreira
Assessor – ASSTIN
ID.: 5157510-8

Renan Gabriel Pereira Baptista
Estagiario – ASSTIN
MAT.: 866"""

# ─── Geração de documentos com Gemini ─────────────────────────────────────────
def gerar_documentos_gemini(
    gemini_key: str,
    dados_nf: Dict[str, Any],
    contract_data: Dict[str, Any],
    mes: str,
    is_ntsec: bool = False,
    on_model_change: Optional[callable] = None,
    assinaturas: list = None
) -> Dict[str, str]:
    
    mes_upper = mes.upper()
    mes_lower = mes.lower()
    mes_nome_upper = mes.split("/")[0].upper()
    
    # ─── ASSINATURA ────────────────────────────────────────────────────────────
    if assinaturas and len(assinaturas) > 0:
        assinaturas_texto = "Atenciosamente,\n\n"
        for a in assinaturas:
            assinaturas_texto += f"{a.get('nome', '')}\n"
            assinaturas_texto += f"{a.get('cargo', '')}\n"
            if a.get('matricula'):
                assinaturas_texto += f"ID.: {a.get('matricula', '')}\n"
            assinaturas_texto += "\n"
    else:
        assinaturas_texto = ASSINATURA_PADRAO
    
    # ─── EXTRAIR DADOS ────────────────────────────────────────────────────────
    if is_ntsec:
        nf1 = dados_nf.get('nf1', {})
        nf2 = dados_nf.get('nf2', {})
        nf1_valor = formatar_valor(nf1.get('valor', ''))
        nf2_valor = formatar_valor(nf2.get('valor', ''))
        nf1_extenso = corrigir_extenso(nf1.get('valorExtenso', ''))
        nf2_extenso = corrigir_extenso(nf2.get('valorExtenso', ''))
        servico1 = contract_data.get('servico1', '')
        servico2 = contract_data.get('servico2', '')
        nome_desp = contract_data.get('nome_desp', '')
        favorecido = contract_data.get('favorecido', '')
    else:
        valor_formatado = formatar_valor(dados_nf.get('valor_numerico', ''))
        extenso_corrigido = corrigir_extenso(dados_nf.get('valor_por_extenso', ''))
        numero_nf = dados_nf.get('numero_nf', '')
        servico = contract_data.get('servico1', '')
        nome_desp = contract_data.get('nome_desp', '')
        favorecido = contract_data.get('favorecido', '')
    
    clausula = contract_data.get('clausula', '')
    numero_contrato = contract_data.get('numero_contrato', '')
    
    # ─── GERAR DESPACHO ────────────────────────────────────────────────────────
    if is_ntsec:
        despacho = f"""À DIVISÃO FINANCEIRA – CONTAS A PAGAR DA ASSESSORIA DE TECNOLOGIA DA INFORMAÇÃO

ASSUNTO: FATURAMENTO REFERENTE AO MÊS DE {mes_upper}
FAVORECIDO: {favorecido}

Em atendimento às disposições contratuais vigentes e para fins de instrução processual, encaminhamos à Divisão Financeira – Contas a Pagar da Assessoria de Tecnologia da Informação a documentação referente ao faturamento do período de {mes_upper}, relativo à execução dos serviços contratados pela empresa {nome_desp}.

Para subsidiar a análise e o regular prosseguimento do processo de liquidação da despesa, seguem anexados ao presente processo os documentos fiscais e demais comprovantes pertinentes, destacando-se:

Nota Fiscal nº {nf1.get('numero', '')}, emitida pela empresa {nome_desp}, no valor total de R$ {nf1_valor} ({nf1_extenso if nf1_extenso else 'valor por extenso'}), correspondente à prestação dos serviços de {servico1}, referentes ao período de {mes_upper}, conforme previsto no instrumento contratual vigente.

Nota Fiscal nº {nf2.get('numero', '')}, emitida pela empresa {nome_desp}, no valor total de R$ {nf2_valor} ({nf2_extenso if nf2_extenso else 'valor por extenso'}), correspondente à prestação dos serviços de {servico2}, referentes ao período de {mes_upper}, conforme previsto no instrumento contratual vigente.

Após análise da documentação apresentada e acompanhamento da execução contratual por esta Assessoria, certificamos que os serviços objeto do faturamento foram efetivamente prestados e executados em conformidade com as especificações técnicas, cláusulas contratuais e demais obrigações estabelecidas no respectivo instrumento, não havendo, até o presente momento, qualquer ocorrência que impeça o regular prosseguimento do pagamento.

Dessa forma, submetemos o presente processo para conferência dos documentos fiscais e demais verificações pertinentes por essa Divisão Financeira, solicitando, após a devida análise, a adoção das providências administrativas necessárias ao processamento da liquidação da despesa e à realização do pagamento das respectivas Notas Fiscais, observadas as normas legais e os procedimentos internos aplicáveis.

Permanecemos à disposição para prestar quaisquer esclarecimentos adicionais que se façam necessários.

{assinaturas_texto}"""
    
    else:
        despacho = f"""À DIVISÃO FINANCEIRA – CONTAS A PAGAR DA ASSESSORIA DE TECNOLOGIA DA INFORMAÇÃO

ASSUNTO: FATURAMENTO REFERENTE AO MÊS DE {mes_upper}
FAVORECIDO: {favorecido}

Em atendimento às disposições contratuais vigentes e para fins de instrução processual, encaminhamos à Divisão Financeira – Contas a Pagar da Assessoria de Tecnologia da Informação a documentação referente ao faturamento do período de {mes_upper}, relativo à execução dos serviços contratados pela empresa {nome_desp}.

Para subsidiar a análise e o regular prosseguimento do processo de liquidação da despesa, seguem anexados ao presente processo os documentos fiscais e demais comprovantes pertinentes, destacando-se:

Nota Fiscal nº {numero_nf}, emitida pela empresa {nome_desp}, no valor total de R$ {valor_formatado} ({extenso_corrigido if extenso_corrigido else 'valor por extenso'}), correspondente à prestação dos serviços de {servico}, referentes ao período de {mes_upper}, conforme previsto no instrumento contratual vigente.

Após análise da documentação apresentada e acompanhamento da execução contratual por esta Assessoria, certificamos que os serviços objeto do faturamento foram efetivamente prestados e executados em conformidade com as especificações técnicas, cláusulas contratuais e demais obrigações estabelecidas no respectivo instrumento, não havendo, até o presente momento, qualquer ocorrência que impeça o regular prosseguimento do pagamento.

Dessa forma, submetemos o presente processo para conferência dos documentos fiscais e demais verificações pertinentes por essa Divisão Financeira, solicitando, após a devida análise, a adoção das providências administrativas necessárias ao processamento da liquidação da despesa e à realização do pagamento da respectiva Nota Fiscal, observadas as normas legais e os procedimentos internos aplicáveis.

Permanecemos à disposição para prestar quaisquer esclarecimentos adicionais que se façam necessários.

{assinaturas_texto}"""
    
    # ─── GERAR PARECER ──────────────────────────────────────────────────────────
    parecer = f"""PARECER

Em atendimento ao disposto na Cláusula {clausula} do Contrato nº {numero_contrato}, informamos que foi realizado o faturamento referente ao mês de {mes}, relativo à empresa {nome_desp}.

A presente análise refere-se à verificação preliminar da execução contratual no período mencionado, conforme documentação anexada, ressaltando seu caráter provisório para fins de instrução processual.

Verificada a regularidade formal da documentação apresentada, sugere-se o prosseguimento do trâmite administrativo para pagamento.

{assinaturas_texto}"""
    
    return {"parecer": parecer, "despacho": despacho}