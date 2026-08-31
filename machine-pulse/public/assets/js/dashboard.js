/**
 * Dashboard — busca os dados na rota /api/dashboard-data e preenche a tela.
 */

document.addEventListener('DOMContentLoaded', () => {
    loadDashboard();
});

async function loadDashboard() {
    try {
        const apiUrl = document.querySelector('script[data-api-url]')?.dataset.apiUrl || '/api/dashboard-data';
        const response = await fetch(apiUrl);
        if (!response.ok) throw new Error('Falha na resposta da API');
        const data = await response.json();

        renderStats(data.stats);
        renderPerformanceChart(data.performance);
        renderAlerts(data.alerts);
        renderStatusSummary(data.status_summary);
        renderPriorities(data.priorities);
    } catch (err) {
        console.error('Erro ao carregar dashboard:', err);
    }
}

function formatPercent(value) {
    return Number(value).toLocaleString('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + '%';
}

function renderStats(stats) {
    document.querySelector('[data-field="machines_running"]').textContent = stats.machines_running;
    document.querySelector('[data-field="machines_running_delta"]').textContent =
        stats.machines_running_delta > 0 ? `+${stats.machines_running_delta} hoje` : 'Sem novidades hoje';
    document.querySelector('[data-field="critical_stopped"]').textContent = stats.critical_stopped;
    document.querySelector('[data-field="preventive_upcoming"]').textContent = stats.preventive_upcoming;
    document.querySelector('[data-field="predicted_risk"]').textContent = stats.predicted_risk;
}

function renderPerformanceChart(performance) {
    document.getElementById('availability-value').textContent = formatPercent(performance.availability_avg);

    const ctx = document.getElementById('chart-performance');
    new Chart(ctx, {
        type: 'bar',
        data: {
            labels: performance.days,
            datasets: [{
                label: 'Disponibilidade (%)',
                data: performance.values,
                backgroundColor: '#2563eb',
                borderRadius: 6,
                maxBarThickness: 34,
            }],
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: {
                y: {
                    min: 80,
                    max: 100,
                    ticks: { callback: (v) => v + '%' },
                    grid: { color: '#eef1f6' },
                },
                x: { grid: { display: false } },
            },
        },
    });
}

function renderAlerts(alerts) {
    const list = document.getElementById('alert-list');
    list.innerHTML = '';

    if (!alerts || alerts.length === 0) {
        list.innerHTML = '<li class="alert-item"><span class="alert-info"><span class="alert-machine">Nenhum alerta no momento</span></span></li>';
        return;
    }

    alerts.forEach((alert) => {
        const riskClass = alert.probability_pct >= 70 ? 'alto' : (alert.probability_pct >= 40 ? 'moderado' : 'baixo');
        const li = document.createElement('li');
        li.className = 'alert-item';
        li.innerHTML = `
            <span class="alert-info">
                <span class="alert-machine">${alert.machine}</span>
                <span class="alert-issue">${alert.issue ?? 'Sinal fora do padrão'}</span>
            </span>
            <span class="risk-badge ${riskClass}">${alert.probability_pct}%</span>
        `;
        list.appendChild(li);
    });
}

function renderStatusSummary(summary) {
    document.getElementById('status-total').textContent = summary.total;
    document.getElementById('status-healthy').textContent = summary.healthy;
    document.getElementById('status-attention').textContent = summary.attention;
    document.getElementById('status-high-risk').textContent = summary.high_risk;
    document.getElementById('status-availability').textContent = formatPercent(summary.availability_avg);
}

function renderPriorities(priorities) {
    const container = document.getElementById('priority-list');
    container.innerHTML = '';

    if (!priorities || priorities.length === 0) {
        container.innerHTML = '<p class="card-subtitle">Nenhuma prioridade identificada hoje.</p>';
        return;
    }

    priorities.forEach((p) => {
        const card = document.createElement('div');
        card.className = `priority-card ${p.tag}`;
        card.innerHTML = `
            <div class="priority-info">
                <span class="priority-tag ${p.tag}">${p.tag_label}</span>
                <span class="priority-machine">${p.machine}</span>
                <span class="priority-meta">Saúde ML: ${p.health_score}% · ${p.meta}</span>
            </div>
            <button class="btn btn-outline btn-sm" data-action="${p.action_type}" data-machine-id="${p.machine_id}">
                ${p.action_label}
            </button>
        `;
        container.appendChild(card);
    });

    container.querySelectorAll('button[data-action]').forEach((btn) => {
        btn.addEventListener('click', () => handlePriorityAction(btn.dataset.action, btn.dataset.machineId));
    });
}

function handlePriorityAction(action, machineId) {
    // As telas de Chamados e Machine Learning ainda não existem nesta
    // reconstrução em Laravel (fora do escopo da Etapa 1).
    console.info(`Ação "${action}" solicitada para a máquina #${machineId} (tela ainda não implementada).`);
}
