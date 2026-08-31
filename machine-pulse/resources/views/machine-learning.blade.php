@extends('layouts.app')

@php($activeMenu = 'ml')

@section('title', 'Machine Learning')

@section('content')
<main class="content">
    <div class="page-header">
        <div>
            <h1 class="page-title">Machine Learning</h1>
            <p class="page-subtitle">Predições de falha por máquina, geradas pelo modelo de manutenção preditiva</p>
        </div>
        <span class="live-indicator" id="model-badge"><span class="live-dot"></span> Carregando modelo...</span>
    </div>

    <section class="stat-grid" id="ml-stat-grid">
        <div class="stat-card">
            <div class="stat-card-head">
                <span class="stat-label">Máquinas monitoradas</span>
                <span class="stat-icon blue"><i class="fa-solid fa-microchip"></i></span>
            </div>
            <span class="stat-value" data-field="total">—</span>
        </div>
        <div class="stat-card">
            <div class="stat-card-head">
                <span class="stat-label">Risco alto</span>
                <span class="stat-icon red"><i class="fa-solid fa-triangle-exclamation"></i></span>
            </div>
            <span class="stat-value" data-field="high_risk">—</span>
        </div>
        <div class="stat-card">
            <div class="stat-card-head">
                <span class="stat-label">Risco moderado</span>
                <span class="stat-icon orange"><i class="fa-solid fa-chart-line"></i></span>
            </div>
            <span class="stat-value" data-field="moderate_risk">—</span>
        </div>
        <div class="stat-card">
            <div class="stat-card-head">
                <span class="stat-label">Saúde média</span>
                <span class="stat-icon green"><i class="fa-solid fa-heart-pulse"></i></span>
            </div>
            <span class="stat-value" data-field="avg_health">—</span>
        </div>
    </section>

    <section class="card">
        <h2 class="card-title">Predições por máquina</h2>
        <p class="card-subtitle">Ordenado pela maior probabilidade de falha</p>

        <div class="table-wrap">
            <table class="data-table" id="ml-table">
                <thead>
                    <tr>
                        <th>Máquina</th>
                        <th>Status</th>
                        <th>Saúde</th>
                        <th>Falha prevista</th>
                        <th>Probabilidade</th>
                        <th>Janela estimada</th>
                        <th>Sensores (última leitura)</th>
                    </tr>
                </thead>
                <tbody id="ml-table-body">
                    <tr><td colspan="7" class="table-empty">Carregando dados do modelo...</td></tr>
                </tbody>
            </table>
        </div>
    </section>
</main>
@endsection

@push('scripts')
    <script src="{{ asset('assets/js/machine-learning.js') }}" data-api-url="{{ route('api.ml-data') }}"></script>
@endpush
