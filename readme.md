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
