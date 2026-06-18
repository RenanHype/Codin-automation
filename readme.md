# CODIN - Gerador de Documentos

Sistema para automatizar a geração de pareceres e despachos para a CODIN, utilizando IA (Gemini) para ler notas fiscais e preencher documentos automaticamente.

---

## O que o sistema faz

- Lê notas fiscais de uma pasta de rede ou via upload manual
- Extrai automaticamente: número da nota, valor e mês de referência
- Gera dois documentos prontos:
  - **Parecer** (resumo da análise)
  - **Despacho** (documento completo para envio à Divisão Financeira)
- Permite editar contratos e assinaturas direto pela interface
- Busca automática de notas com fallback para entrada manual

---

## Como usar

1. Selecione o contrato
2. Informe o mês de referência (ex: Junho/2026)
3. Escolha o modo de entrada da nota:
   - **Automático**: busca a nota na pasta de rede
   - **Manual**: preencha número e valor da nota
4. Clique em "Gerar Documentos"
5. Copie o parecer e o despacho gerados

---

## Tecnologias usadas

- Python 3.12
- Flask (backend)
- SQLite (banco de dados)
- Gemini API (leitura de notas e geração de documentos)
- HTML + CSS + JavaScript (frontend)
- Docker (opcional)

---

## Estrutura do projeto
codin-automacao/
├── app.py # Servidor Flask
├── database.py # Banco SQLite
├── buscar_notas.py # Busca de notas na rede
├── ocr.py # Leitura de notas com Gemini
├── utils.py # Fallback de modelos e geração de docs
├── templates/
│ └── index.html # Interface
├── static/
│ ├── app.js # Lógica do frontend
│ └── style.css # Estilos
└── requirements.txt # Dependências Python

text

---

## Requisitos

- Python 3.12+
- Chave de API do Gemini (gratuita no Google AI Studio)
- Acesso à pasta de rede onde as notas fiscais estão armazenadas (opcional)

---

## Como rodar

1. Clone o repositório

2. Crie um ambiente virtual:
   ```bash
   python -m venv venv
   source venv/bin/activate  # Linux/Mac
   venv\Scripts\activate     # Windows

3. Instale as dependências:
    pip install -r requirements.txt


4. Rode o servidor:

    python app.py
    Acesse no navegador: http://localhost:5000

5. Configure sua chave Gemini no painel de configurações (⚙️)

Contratos configurados
Atualmente o sistema já vem com 8 contratos pré-configurados:

Contrato	Empresa	Contrato
DADY_ILHA	Dady Ilha	018/2022
ZIMBRA	PRODERJ	009/2022
CLARO	Claro S/A	002/2022
VIVO	Telefônica Brasil	006/2024
SIMPRESS	Simpress	001/2024
DATACORPORE	Data Corpore	014/2022
GIGALINK	Gigalink	010/2025
NTSEC	NTSEC	011/2022