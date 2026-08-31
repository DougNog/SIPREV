@extends('layouts.app')

@php($activeMenu = 'dashboard')

@section('title', 'Dashboard')

@section('content')
<main class="content">
    <div class="page-header">
        <div>
            <h1 class="page-title">Visão Geral da Operação</h1>
            <p class="page-subtitle">Monitoramento em tempo real e manutenção preditiva</p>
        </div>
        <span class="live-indicator"><span class="live-dot"></span> Dados ao vivo</span>
    </div>

    <section class="stat-grid" id="stat-grid">
        <div class="stat-card">
            <div class="stat-card-head">
                <span class="stat-label">Máquinas operando</span>
                <span class="stat-icon blue"><i class="fa-solid fa-gear"></i></span>
            </div>
            <span class="stat-value" data-field="machines_running">—</span>
            <span class="stat-delta positive" data-field="machines_running_delta">—</span>
        </div>

        <div class="stat-card">
            <div class="stat-card-head">
                <span class="stat-label">Parada crítica</span>
                <span class="stat-icon red"><i class="fa-solid fa-triangle-exclamation"></i></span>
            </div>
            <span class="stat-value" data-field="critical_stopped">—</span>
            <span class="stat-delta negative">Ação imediata</span>
        </div>

        <div class="stat-card">
            <div class="stat-card-head">
                <span class="stat-label">Preventiva</span>
                <span class="stat-icon orange"><i class="fa-solid fa-screwdriver-wrench"></i></span>
            </div>
            <span class="stat-value" data-field="preventive_upcoming">—</span>
            <span class="stat-delta neutral">Próximos 7 dias</span>
        </div>

        <div class="stat-card">
            <div class="stat-card-head">
                <span class="stat-label">Risco predito</span>
                <span class="stat-icon orange"><i class="fa-solid fa-chart-line"></i></span>
            </div>
            <span class="stat-value" data-field="predicted_risk">—</span>
            <span class="stat-delta neutral">ML &gt; 70%</span>
        </div>
    </section>

    <section class="dashboard-grid">
        <div class="card">
            <h2 class="card-title">Performance operacional</h2>
            <p class="card-subtitle">Disponibilidade média — últimos 7 dias</p>
            <div class="availability-figure">
                <span class="availability-value" id="availability-value">—</span>
                <span class="availability-label">disponibilidade média</span>
            </div>
            <div class="chart-wrap">
                <canvas id="chart-performance"></canvas>
            </div>
        </div>

        <div class="card">
            <h2 class="card-title">Alertas preditivos</h2>
            <p class="card-subtitle">Maiores probabilidades de falha (modelo de ML)</p>
            <ul class="alert-list" id="alert-list">
                <li class="alert-item"><span class="alert-info"><span class="alert-machine">Carregando...</span></span></li>
            </ul>
        </div>
    </section>

    <section class="dashboard-grid-secondary">
        <div class="card">
            <h2 class="card-title">Status do maquinário</h2>
            <p class="status-summary-total"><strong id="status-total">—</strong> equipamentos monitorados</p>

            <div class="status-row">
                <span class="status-row-label"><span class="status-dot green"></span> Saudáveis</span>
                <span class="status-row-value" id="status-healthy">—</span>
            </div>
            <div class="status-row">
                <span class="status-row-label"><span class="status-dot orange"></span> Atenção</span>
                <span class="status-row-value" id="status-attention">—</span>
            </div>
            <div class="status-row">
                <span class="status-row-label"><span class="status-dot red"></span> Alto risco</span>
                <span class="status-row-value" id="status-high-risk">—</span>
            </div>

            <div class="availability-strip">
                <span>Disponibilidade</span>
                <strong id="status-availability">—</strong>
            </div>
        </div>

        <div class="card">
            <h2 class="card-title">Prioridades de hoje</h2>
            <p class="card-subtitle">Ações recomendadas com base no ML e nas ordens abertas</p>
            <div class="priority-list" id="priority-list"></div>
        </div>
    </section>
</main>
@endsection

@push('scripts')
    <script src="{{ asset('assets/js/dashboard.js') }}" data-api-url="{{ route('api.dashboard-data') }}"></script>
@endpush
