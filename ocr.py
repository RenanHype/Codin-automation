import re
import json
from pathlib import Path
import requests
import base64
from utils import chamar_gemini_com_fallback, validar_ocr_dados

def build_ocr_prompt(mes):
    return f"""Você está analisando uma NOTA FISCAL brasileira (NF-e, NFS-e, DANFE, fatura ou boleto).

MÊS: "{mes}"

EXTRAIA:
1. "numero_nf": número curto da nota (ex: 4912, 123456789)
2. "valor_numerico": valor no formato brasileiro (ex: 1.234,56)
3. "valor_por_extenso": valor por extenso

REGRAS:
- Não confunda com chave de acesso (44 dígitos)
- Se valor terminar em ,00 -> não escreva centavos

RESPONDA APENAS COM JSON:
{{
  "numero_nf": "...",
  "valor_numerico": "...",
  "valor_por_extenso": "...",
  "mes_referencia": "{mes}"
}}"""

def extrair_dados_nota(api_key, caminho_arquivo, mes, on_model_change=None):
    """Extrai dados da nota fiscal usando Gemini com fallback"""
    caminho = Path(caminho_arquivo)
    if not caminho.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {caminho_arquivo}")
    
    with open(caminho_arquivo, "rb") as f:
        arquivo_bytes = f.read()
    
    if caminho.suffix.lower() == '.pdf':
        mime_type = "application/pdf"
    elif caminho.suffix.lower() in ['.jpg', '.jpeg']:
        mime_type = "image/jpeg"
    elif caminho.suffix.lower() == '.png':
        mime_type = "image/png"
    else:
        mime_type = "image/jpeg"
    
    # Preparar o corpo da requisição
    body = {
        "contents": [{
            "parts": [
                {"text": build_ocr_prompt(mes)},
                {"inline_data": {"mime_type": mime_type, "data": base64.b64encode(arquivo_bytes).decode('utf-8')}}
            ]
        }]
    }
    
    # Chamar Gemini com fallback
    data, model = chamar_gemini_com_fallback(api_key, body, on_model_change)
    
    # Extrair texto da resposta
    texto = data.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
    
    # Tentar extrair JSON
    json_match = re.search(r'\{.*\}', texto, re.DOTALL)
    if not json_match:
        raise ValueError("Não foi possível extrair dados da nota fiscal")
    
    try:
        dados = json.loads(json_match.group())
    except json.JSONDecodeError:
        texto_limpo = re.sub(r'```json\s*|\s*```', '', texto)
        json_match = re.search(r'\{.*\}', texto_limpo, re.DOTALL)
        if json_match:
            dados = json.loads(json_match.group())
        else:
            raise ValueError("Formato de resposta inválido")
    
    # Validar dados
    if not validar_ocr_dados(dados):
        raise ValueError("Dados OCR inválidos")
    
    return dados

def extrair_dados_manual(numero, valor):
    """Processa entrada manual de dados da nota"""
    return {
        "numero_nf": numero,
        "valor_numerico": valor,
        "valor_por_extenso": "",
        "mes_referencia": ""
    }