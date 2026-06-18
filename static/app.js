// ─── State ───────────────────────────────────────────────────────
let contratos = [];
let assinaturas = [];
let isProcessing = false;
let modoEntrada = 'auto';
let progressInterval = null;

// ─── DOM Elements ──────────────────────────────────────────────────
const contratoSelect = document.getElementById('contrato');
const mesInput = document.getElementById('mes');
const observacaoInput = document.getElementById('observacao');
const btnGerar = document.getElementById('btn-gerar');
const progressWrap = document.getElementById('progress-wrap');
const progressFill = document.getElementById('progress-fill');
const progressLabel = document.getElementById('progress-label');
const resultsDiv = document.getElementById('results');
const parecerText = document.getElementById('parecer-text');
const despachoText = document.getElementById('despacho-text');
const errorMsg = document.getElementById('error-msg');
const configPanel = document.getElementById('config-panel');
const geminiKeyInput = document.getElementById('gemini-key');
const btnSaveConfig = document.getElementById('btn-save-config');
const btnConfig = document.getElementById('btn-config');
const ntsecSection = document.getElementById('ntsec-section');
const btnBuscarNota = document.getElementById('btn-buscar-nota');
const btnEntradaManual = document.getElementById('btn-entrada-manual');
const autoStatus = document.getElementById('auto-status');

// ─── Init ───────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', async () => {
    await carregarContratos();
    await carregarAssinaturas();
    await carregarConfig();
    
    // ─── CONFIGURAR ESTADO INICIAL (modo automático) ─────────────
    document.getElementById('manual-section').style.display = 'none';
    btnBuscarNota.style.background = 'var(--accent)';
    btnEntradaManual.style.background = 'var(--bg-hover)';
    autoStatus.textContent = '🔍 Modo automático - a nota será buscada na pasta de rede';
    autoStatus.style.color = 'var(--success)';
    
    // ─── EVENTOS ──────────────────────────────────────────────────
    contratoSelect.addEventListener('change', onContratoChange);
    btnGerar.addEventListener('click', gerarDocumentos);
    btnConfig.addEventListener('click', toggleConfig);
    btnSaveConfig.addEventListener('click', salvarConfig);
    
    btnBuscarNota.addEventListener('click', function() {
        modoEntrada = 'auto';
        document.getElementById('manual-section').style.display = 'none';
        btnBuscarNota.style.background = 'var(--accent)';
        btnEntradaManual.style.background = 'var(--bg-hover)';
        autoStatus.textContent = '🔍 Modo automático - a nota será buscada na pasta de rede';
        autoStatus.style.color = 'var(--success)';
        hideError();
    });
    
    btnEntradaManual.addEventListener('click', function() {
        modoEntrada = 'manual';
        document.getElementById('manual-section').style.display = 'block';
        btnEntradaManual.style.background = 'var(--accent)';
        btnBuscarNota.style.background = 'var(--bg-hover)';
        autoStatus.textContent = '✏️ Modo manual - preencha os dados da nota';
        autoStatus.style.color = 'var(--text-secondary)';
        hideError();
    });
    
    document.getElementById('btn-editar-contrato').addEventListener('click', editarContrato);
    document.getElementById('btn-remover-contrato').addEventListener('click', removerContrato);
    document.getElementById('btn-novo-contrato').addEventListener('click', novoContrato);
    document.getElementById('btn-add-assinatura').addEventListener('click', adicionarAssinatura);
    
    document.getElementById('btn-clear-log').addEventListener('click', function() {
        document.getElementById('log-container').innerHTML = '';
        document.getElementById('log-area').classList.add('hidden');
    });
    
    document.querySelectorAll('.btn-copy').forEach(btn => {
        btn.addEventListener('click', () => {
            const targetId = btn.id.replace('copy-', '') + '-text';
            const textarea = document.getElementById(targetId);
            if (textarea) {
                navigator.clipboard.writeText(textarea.value);
                btn.textContent = '✓ Copiado!';
                btn.classList.add('copied');
                setTimeout(() => {
                    btn.textContent = 'Copiar';
                    btn.classList.remove('copied');
                }, 2000);
            }
        });
    });
});

// ─── API Calls ──────────────────────────────────────────────────────
async function carregarContratos() {
    const res = await fetch('/api/contratos');
    contratos = await res.json();
    preencherSelect(contratos);
}

async function carregarAssinaturas() {
    const res = await fetch('/api/assinaturas');
    assinaturas = await res.json();
    renderAssinaturas();
}

async function carregarConfig() {
    const res = await fetch('/api/config');
    const config = await res.json();
    if (config.gemini_api_key) {
        geminiKeyInput.value = config.gemini_api_key;
    }
}

// ─── UI Functions ───────────────────────────────────────────────────
function preencherSelect(contratos) {
    const current = contratoSelect.value;
    contratoSelect.innerHTML = '<option value="">Selecione o contrato...</option>';
    contratos.forEach(c => {
        const opt = document.createElement('option');
        opt.value = c.id;
        opt.textContent = `${c.label} — ${c.numero_contrato}`;
        contratoSelect.appendChild(opt);
    });
    if (current) contratoSelect.value = current;
}

function onContratoChange() {
    const val = contratoSelect.value;
    const contrato = contratos.find(c => c.id === val);
    if (contrato && contrato.tipo === 'ntsec') {
        ntsecSection.classList.remove('hidden');
        document.getElementById('manual-section').style.display = 'none';
    } else {
        ntsecSection.classList.add('hidden');
        if (modoEntrada === 'manual') {
            document.getElementById('manual-section').style.display = 'block';
        }
    }
}

function toggleConfig() {
    configPanel.classList.toggle('hidden');
}

function renderAssinaturas() {
    const container = document.getElementById('assinaturas-list');
    if (!container) return;
    
    container.innerHTML = '';
    assinaturas.forEach(a => {
        const div = document.createElement('div');
        div.className = 'assinatura-item';
        div.innerHTML = `
            <span class="info">${a.nome} - ${a.cargo} (${a.matricula || 'SEM MAT'})</span>
            <button class="remove" data-id="${a.id}">✕</button>
        `;
        container.appendChild(div);
    });
    
    document.querySelectorAll('.assinatura-item .remove').forEach(btn => {
        btn.addEventListener('click', function() {
            const id = this.dataset.id;
            if (!confirm('Remover esta assinatura?')) return;
            fetch('/api/assinatura/' + id, {
                method: 'DELETE'
            }).then(() => {
                showToast('Assinatura removida!');
                carregarAssinaturas();
            }).catch(err => showError('Erro ao remover: ' + err.message));
        });
    });
}

function setProgress(show, label = '', pct = null) {
    progressWrap.classList.toggle('hidden', !show);
    if (label) progressLabel.textContent = label;
    if (pct !== null) progressFill.style.width = pct + '%';
}

function showError(msg) {
    errorMsg.textContent = msg;
    errorMsg.classList.remove('hidden');
}

function hideError() {
    errorMsg.classList.add('hidden');
}

function showToast(message, duration = 3000) {
    const toast = document.createElement('div');
    toast.className = 'toast show';
    toast.textContent = message;
    document.body.appendChild(toast);
    setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => toast.remove(), 300);
    }, duration);
}

// ─── Polling de progresso ──────────────────────────────────────────
function iniciarPolling() {
    if (progressInterval) return;
    progressInterval = setInterval(async () => {
        try {
            const res = await fetch('/api/progress');
            const data = await res.json();
            
            if (data.show) {
                document.getElementById('progress-wrap').classList.remove('hidden');
                document.getElementById('progress-label').textContent = data.label;
                document.getElementById('progress-fill').style.width = data.pct + '%';
                
                if (data.detalhes && data.detalhes.length > 0) {
                    const logContainer = document.getElementById('log-container');
                    const logArea = document.getElementById('log-area');
                    logArea.classList.remove('hidden');
                    
                    const ultimoLog = data.detalhes[data.detalhes.length - 1];
                    if (!logContainer.dataset.ultimo || logContainer.dataset.ultimo !== ultimoLog.tempo) {
                        const item = document.createElement('div');
                        item.className = 'log-item';
                        item.innerHTML = `<span class="tempo">[${ultimoLog.tempo}]</span><span class="msg info">${ultimoLog.msg}</span>`;
                        logContainer.appendChild(item);
                        logContainer.scrollTop = logContainer.scrollHeight;
                        logContainer.dataset.ultimo = ultimoLog.tempo;
                    }
                }
                
                if (data.dados_nf && Object.keys(data.dados_nf).length > 0) {
                    const dadosDiv = document.getElementById('dados-extraidos');
                    const grid = document.getElementById('dados-grid');
                    dadosDiv.classList.remove('hidden');
                    
                    if (data.dados_nf.nf1 && data.dados_nf.nf2) {
                        grid.innerHTML = `
                            <div class="dado-item"><strong>Nota 1 - Nº:</strong> ${data.dados_nf.nf1.numero || 'N/A'}</div>
                            <div class="dado-item"><strong>Nota 1 - Valor:</strong> R$ ${data.dados_nf.nf1.valor || 'N/A'}</div>
                            <div class="dado-item"><strong>Nota 2 - Nº:</strong> ${data.dados_nf.nf2.numero || 'N/A'}</div>
                            <div class="dado-item"><strong>Nota 2 - Valor:</strong> R$ ${data.dados_nf.nf2.valor || 'N/A'}</div>
                        `;
                    } else {
                        grid.innerHTML = `
                            <div class="dado-item"><strong>Nº da Nota:</strong> ${data.dados_nf.numero_nf || 'N/A'}</div>
                            <div class="dado-item"><strong>Valor:</strong> R$ ${data.dados_nf.valor_numerico || 'N/A'}</div>
                            <div class="dado-item"><strong>Mês:</strong> ${data.dados_nf.mes_referencia || 'N/A'}</div>
                            <div class="dado-item"><strong>Extenso:</strong> ${data.dados_nf.valor_por_extenso || 'N/A'}</div>
                        `;
                    }
                }
            } else {
                document.getElementById('progress-wrap').classList.add('hidden');
                if (data.pct === 100) {
                    setTimeout(() => {
                        document.getElementById('log-area').classList.add('hidden');
                        document.getElementById('dados-extraidos').classList.add('hidden');
                    }, 5000);
                    clearInterval(progressInterval);
                    progressInterval = null;
                }
            }
        } catch (e) {
            console.log('Polling error:', e);
        }
    }, 500);
}

// ─── CRUD Contratos ─────────────────────────────────────────────────
function novoContrato() {
    const id = prompt('Digite o ID do contrato (ex: NOVO_CONTRATO):');
    if (!id) return;
    const label = prompt('Digite o nome/label (ex: NOVA EMPRESA):');
    if (!label) return;
    const nomeDesp = prompt('Digite o nome da empresa (ex: Nova Empresa Ltda.):');
    if (!nomeDesp) return;
    const numeroContrato = prompt('Digite o número do contrato (ex: 001/2026):');
    if (!numeroContrato) return;
    const clausula = prompt('Digite a cláusula (ex: 3ª):');
    if (!clausula) return;
    const servico = prompt('Digite o serviço prestado:');
    if (!servico) return;
    const favorecido = prompt('Digite o nome do favorecido:');
    if (!favorecido) return;
    
    const contrato = {
        id: id,
        label: label,
        nome_desp: nomeDesp,
        numero_contrato: numeroContrato,
        clausula: clausula,
        servico1: servico,
        servico2: '',
        favorecido: favorecido,
        tipo: 'normal'
    };
    
    fetch('/api/contrato', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(contrato)
    }).then(() => {
        showToast('Contrato criado com sucesso!');
        carregarContratos();
    }).catch(err => showError('Erro ao criar: ' + err.message));
}

function editarContrato() {
    const contratoId = contratoSelect.value;
    if (!contratoId) {
        showError('Selecione um contrato primeiro');
        return;
    }
    
    const contrato = contratos.find(c => c.id === contratoId);
    if (!contrato) return;
    
    const label = prompt('Novo nome/label:', contrato.label);
    if (!label) return;
    const nomeDesp = prompt('Novo nome da empresa:', contrato.nome_desp);
    if (!nomeDesp) return;
    const numeroContrato = prompt('Novo número do contrato:', contrato.numero_contrato);
    if (!numeroContrato) return;
    const clausula = prompt('Nova cláusula:', contrato.clausula);
    if (!clausula) return;
    const servico = prompt('Novo serviço:', contrato.servico1);
    if (!servico) return;
    const favorecido = prompt('Novo favorecido:', contrato.favorecido);
    if (!favorecido) return;
    
    const novoContrato = {
        ...contrato,
        label: label,
        nome_desp: nomeDesp,
        numero_contrato: numeroContrato,
        clausula: clausula,
        servico1: servico,
        favorecido: favorecido
    };
    
    fetch('/api/contrato', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(novoContrato)
    }).then(() => {
        showToast('Contrato atualizado com sucesso!');
        carregarContratos();
    }).catch(err => showError('Erro ao editar: ' + err.message));
}

function removerContrato() {
    const contratoId = contratoSelect.value;
    if (!contratoId) {
        showError('Selecione um contrato primeiro');
        return;
    }
    
    if (!confirm('Tem certeza que deseja remover este contrato?')) return;
    
    fetch('/api/contrato/' + contratoId, {
        method: 'DELETE'
    }).then(() => {
        showToast('Contrato removido com sucesso!');
        carregarContratos();
    }).catch(err => showError('Erro ao remover: ' + err.message));
}

// ─── CRUD Assinaturas ──────────────────────────────────────────────
function adicionarAssinatura() {
    const nome = prompt('Nome do signatário:');
    if (!nome) return;
    const cargo = prompt('Cargo:');
    if (!cargo) return;
    const matricula = prompt('Matrícula (opcional):');
    
    const assinatura = {
        nome: nome,
        cargo: cargo,
        matricula: matricula || '',
        ordem: assinaturas.length + 1,
        active: 1
    };
    
    fetch('/api/assinatura', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(assinatura)
    }).then(() => {
        showToast('Assinatura adicionada!');
        carregarAssinaturas();
    }).catch(err => showError('Erro ao adicionar: ' + err.message));
}

// ─── Gerar Documentos ──────────────────────────────────────────────
async function gerarDocumentos() {
    if (isProcessing) return;
    
    const contratoId = contratoSelect.value;
    const mes = mesInput.value.trim();
    const observacao = observacaoInput.value.trim();
    
    if (!contratoId || !mes) {
        showError('Selecione um contrato e informe o mês');
        return;
    }
    
    if (modoEntrada === 'manual') {
        const numero = document.getElementById('nf_numero').value.trim();
        const valor = document.getElementById('nf_valor').value.trim();
        if (!numero || !valor) {
            showError('Preencha o número e valor da nota fiscal');
            return;
        }
    }
    
    document.getElementById('log-container').innerHTML = '';
    document.getElementById('log-area').classList.add('hidden');
    document.getElementById('dados-extraidos').classList.add('hidden');
    
    isProcessing = true;
    btnGerar.disabled = true;
    btnGerar.textContent = '⏳ Processando...';
    hideError();
    resultsDiv.classList.add('hidden');
    setProgress(true, 'Iniciando...', 5);
    iniciarPolling();
    
    try {
        const contrato = contratos.find(c => c.id === contratoId);
        const isNtsec = contrato && contrato.tipo === 'ntsec';
        
        let body = {
            contrato_id: contratoId,
            mes: mes,
            observacao: observacao,
            entrada_manual: modoEntrada === 'manual'
        };
        
        if (isNtsec) {
            const nf1_num = document.getElementById('ntsec-nf1-num').value.trim();
            const nf1_val = document.getElementById('ntsec-nf1-val').value.trim();
            const nf2_num = document.getElementById('ntsec-nf2-num').value.trim();
            const nf2_val = document.getElementById('ntsec-nf2-val').value.trim();
            
            if (!nf1_num || !nf1_val || !nf2_num || !nf2_val) {
                throw new Error('Preencha os dados das duas notas fiscais');
            }
            
            body.nf1 = { numero: nf1_num, valor: nf1_val };
            body.nf2 = { numero: nf2_num, valor: nf2_val };
        } else if (modoEntrada === 'manual') {
            body.numero_nf = document.getElementById('nf_numero').value.trim();
            body.valor_nf = document.getElementById('nf_valor').value.trim();
        }
        
        setProgress(true, 'Gerando documentos...', 50);
        
        const res = await fetch('/api/gerar', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body)
        });
        
        const data = await res.json();
        
        if (data.error) {
            throw new Error(data.error);
        }
        
        parecerText.value = data.parecer;
        despachoText.value = data.despacho;
        resultsDiv.classList.remove('hidden');
        
        setProgress(true, '✅ Concluído!', 100);
        showToast('Documentos gerados com sucesso!');
        
    } catch (err) {
        showError('❌ ' + err.message);
        setProgress(false);
    } finally {
        isProcessing = false;
        btnGerar.disabled = false;
        btnGerar.textContent = 'Gerar Documentos ⏳';
        setTimeout(() => {
            setProgress(false);
        }, 3000);
    }
}

// ─── Config ──────────────────────────────────────────────────────────
async function salvarConfig() {
    const key = geminiKeyInput.value.trim();
    if (!key) {
        showError('Por favor, insira a chave API do Gemini');
        return;
    }
    try {
        const res = await fetch('/api/config', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ gemini_api_key: key })
        });
        if (res.ok) {
            showToast('✅ Configuração salva com sucesso!');
        } else {
            throw new Error('Erro ao salvar');
        }
    } catch (err) {
        showError('Erro ao salvar configuração: ' + err.message);
    }
}