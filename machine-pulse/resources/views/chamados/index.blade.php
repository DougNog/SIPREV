@extends('layouts.app')

@php($activeMenu = 'chamados')

@section('title', 'Chamados')

@section('content')
<main class="content">
    <div class="page-header">
        <div>
            <h1 class="page-title">Chamados de Manutenção</h1>
            <p class="page-subtitle">Ordens de serviço abertas, planejadas e concluídas</p>
        </div>
        <a href="{{ route('chamados.create') }}" class="btn btn-primary"><i class="fa-solid fa-plus"></i> Novo chamado</a>
    </div>

    @if (session('success'))
        <div class="alert-banner success">{{ session('success') }}</div>
    @endif

    <section class="stat-grid">
        @foreach ($statuses as $status)
            <div class="stat-card">
                <div class="stat-card-head">
                    <span class="stat-label">{{ $status }}</span>
                </div>
                <span class="stat-value">{{ $counts[$status] ?? 0 }}</span>
            </div>
        @endforeach
    </section>

    <section class="card">
        <h2 class="card-title">Filtrar chamados</h2>
        <form method="GET" action="{{ route('chamados.index') }}" class="filter-bar">
            <select name="status" class="form-select">
                <option value="">Status (todos)</option>
                @foreach ($statuses as $status)
                    <option value="{{ $status }}" @selected(($filters['status'] ?? '') === $status)>{{ $status }}</option>
                @endforeach
            </select>

            <select name="type" class="form-select">
                <option value="">Tipo (todos)</option>
                @foreach ($types as $type)
                    <option value="{{ $type }}" @selected(($filters['type'] ?? '') === $type)>{{ $type }}</option>
                @endforeach
            </select>

            <select name="priority" class="form-select">
                <option value="">Prioridade (todas)</option>
                @foreach ($priorities as $priority)
                    <option value="{{ $priority }}" @selected(($filters['priority'] ?? '') === $priority)>{{ $priority }}</option>
                @endforeach
            </select>

            <select name="machine_id" class="form-select">
                <option value="">Máquina (todas)</option>
                @foreach ($machines as $machine)
                    <option value="{{ $machine->id }}" @selected((string) ($filters['machine_id'] ?? '') === (string) $machine->id)>{{ $machine->name }}</option>
                @endforeach
            </select>

            <button type="submit" class="btn btn-outline btn-sm">Filtrar</button>
            <a href="{{ route('chamados.index') }}" class="btn btn-outline btn-sm">Limpar</a>
        </form>
    </section>

    <section class="card">
        <div class="table-wrap">
            <table class="data-table">
                <thead>
                    <tr>
                        <th>OS</th>
                        <th>Máquina</th>
                        <th>Tipo</th>
                        <th>Prioridade</th>
                        <th>Status</th>
                        <th>Responsável</th>
                        <th>Aberto em</th>
                        <th></th>
                    </tr>
                </thead>
                <tbody>
                    @forelse ($orders as $order)
                        <tr>
                            <td>#{{ $order->os_number }}</td>
                            <td>{{ $order->machine->name }}</td>
                            <td>{{ $order->type }}</td>
                            <td><span class="priority-pill">{{ $order->priority }}</span></td>
                            <td><span class="status-pill status-{{ \Illuminate\Support\Str::slug($order->status) }}">{{ $order->status }}</span></td>
                            <td>{{ $order->responsible ?? '—' }}</td>
                            <td>{{ $order->created_at->format('d/m/Y') }}</td>
                            <td><a href="{{ route('chamados.show', $order) }}" class="btn btn-outline btn-sm">Ver</a></td>
                        </tr>
                    @empty
                        <tr><td colspan="8" class="table-empty">Nenhum chamado encontrado para este filtro.</td></tr>
                    @endforelse
                </tbody>
            </table>
        </div>

        <div class="pagination-wrap">
            {{ $orders->links() }}
        </div>
    </section>
</main>
@endsection
