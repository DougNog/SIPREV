/**
 * Machine Learning — busca predições em /api/ml-data e preenche a tabela.
 */

document.addEventListener('DOMContentLoaded', () => {
    loadMlData();
});

async function loadMlData() {
    try {
        const apiUrl = document.querySelector('script[data-api-url]')?.dataset.apiUrl || '/api/ml-data';
        const response = await fetch(apiUrl);
        if (!response.ok) throw new Error('Falha na resposta da API');
        const data = await response.json();

        renderModelBadge(data.model);
        renderSummary(data.summary);
        renderTable(data.machines);
    } catch (err) {
        console.error('Erro ao carregar dados de ML:', err);
        document.getElementById('ml-table-body').innerHTML =
            '<tr><td colspan="7" class="table-empty">Não foi possível carregar os dados do modelo.</td></tr>';
    }
}

function renderModelBadge(model) {
    const badge = document.getElementById('model-badge');
    if (model.enabled) {
        badge.innerHTML = '<span class="live-dot"></span> Modelo de IA conectado';
    } else {
        badge.innerHTML = '<span class="live-dot" style="background:#f59e0b"></span> Modo demonstração (dados simulados)';
    }
}

function renderSummary(summary) {
    document.querySelector('[data-field="total"]').textContent = summary.total;
    document.querySelector('[data-field="high_risk"]').textContent = summary.high_risk;
    document.querySelector('[data-field="moderate_risk"]').textContent = summary.moderate_risk;
    document.querySelector('[data-field="avg_health"]').textContent = summary.avg_health + '%';
}

function riskClass(riskLevel) {
    return riskLevel === 'alto' ? 'alto' : (riskLevel === 'moderado' ? 'moderado' : 'baixo');
}

function statusLabel(status) {
    return { operando: 'Operando', atencao: 'Atenção', critico: 'Crítico' }[status] || status;
}

function renderTable(machines) {
    const body = document.getElementById('ml-table-body');
    body.innerHTML = '';

    if (!machines || machines.length === 0) {
        body.innerHTML = '<tr><td colspan="7" class="table-empty">Nenhuma máquina cadastrada.</td></tr>';
        return;
    }

    machines.forEach((m) => {
        const tr = document.createElement('tr');
        const prediction = m.prediction;
        const sensors = m.sensors;

        const probabilityCell = prediction
            ? `<span class="risk-badge ${riskClass(prediction.risk_level)}">${prediction.failure_probability_pct}%</span>`
            : '<span class="card-subtitle">Sem predição</span>';

        const windowCell = prediction && prediction.predicted_days_min !== null
            ? `${prediction.predicted_days_min}-${prediction.predicted_days_max} dias`
            : '—';

        const sensorsCell = sensors
            ? `<span class="sensor-mini">Vibração ${sensors.vibration} mm/s · Temp ${sensors.temperature}°C · Corrente ${sensors.motor_current}A</span>
               <span class="sensor-mini-date">${sensors.reading_date}</span>`
            : '<span class="card-subtitle">Sem leitura</span>';

        tr.innerHTML = `
            <td>
                <strong>${m.name}</strong>
                <span class="table-subtext">${m.tag} · ${m.type}</span>
            </td>
            <td><span class="status-pill ${m.status}">${statusLabel(m.status)}</span></td>
            <td>${m.health_score}%</td>
            <td>${prediction?.predicted_failure ?? '—'}</td>
            <td>${probabilityCell}</td>
            <td>${windowCell}</td>
            <td>${sensorsCell}</td>
        `;
        body.appendChild(tr);
    });
}
