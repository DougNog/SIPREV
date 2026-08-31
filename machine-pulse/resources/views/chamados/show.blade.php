@extends('layouts.app')

@php($activeMenu = 'chamados')

@section('title', 'Chamado #' . $order->os_number)

@section('content')
<main class="content">
    <div class="page-header">
        <div>
            <h1 class="page-title">Chamado #{{ $order->os_number }}</h1>
            <p class="page-subtitle">{{ $order->machine->name }} ({{ $order->machine->tag }}) · {{ $order->type }}</p>
        </div>
        <a href="{{ route('chamados.index') }}" class="btn btn-outline"><i class="fa-solid fa-arrow-left"></i> Voltar</a>
    </div>

    @if (session('success'))
        <div class="alert-banner success">{{ session('success') }}</div>
    @endif

    <section class="dashboard-grid">
        <div class="card">
            <h2 class="card-title">Detalhes</h2>
            <div class="detail-grid">
                <div><span class="detail-label">Status</span><span class="status-pill status-{{ \Illuminate\Support\Str::slug($order->status) }}">{{ $order->status }}</span></div>
                <div><span class="detail-label">Prioridade</span><span class="priority-pill">{{ $order->priority }}</span></div>
                <div><span class="detail-label">Responsável</span>{{ $order->responsible ?? '—' }}</div>
                <div><span class="detail-label">Aberto em</span>{{ $order->created_at->format('d/m/Y H:i') }}</div>
                <div><span class="detail-label">Concluído em</span>{{ $order->completed_at?->format('d/m/Y H:i') ?? '—' }}</div>
            </div>

            <h3 class="detail-subtitle">Descrição</h3>
            <p class="detail-text">{{ $order->description ?? 'Sem descrição.' }}</p>

            @if ($order->root_cause || $order->failure_type || $order->action_taken)
                <h3 class="detail-subtitle">Diagnóstico</h3>
                <div class="detail-grid">
                    <div><span class="detail-label">Causa raiz</span>{{ $order->root_cause ?? '—' }}</div>
                    <div><span class="detail-label">Tipo de falha</span>{{ $order->failure_type ?? '—' }}</div>
                </div>
                @if ($order->action_taken)
                    <h3 class="detail-subtitle">Ação tomada</h3>
                    <p class="detail-text">{{ $order->action_taken }}</p>
                @endif
            @endif
        </div>

        <div class="card">
            <h2 class="card-title">Atualizar status</h2>
            <p class="card-subtitle">Ao concluir, registre a causa raiz e a ação tomada</p>

            <form method="POST" action="{{ route('chamados.status', $order) }}">
                @csrf
                @method('PATCH')

                <div class="form-row">
                    <label class="form-label" for="status">Status</label>
                    <select name="status" id="status" class="form-select" required>
                        @foreach ($statuses as $status)
                            <option value="{{ $status }}" @selected(old('status', $order->status) === $status)>{{ $status }}</option>
                        @endforeach
                    </select>
                </div>

                <div class="form-row">
                    <label class="form-label" for="failure_type">Tipo de falha</label>
                    <input type="text" name="failure_type" id="failure_type" class="form-input" value="{{ old('failure_type', $order->failure_type) }}" placeholder="Ex.: Falha de rolamento">
                </div>

                <div class="form-row">
                    <label class="form-label" for="root_cause">Causa raiz</label>
                    <input type="text" name="root_cause" id="root_cause" class="form-input" value="{{ old('root_cause', $order->root_cause) }}" placeholder="Ex.: Desgaste por falta de lubrificação">
                </div>

                <div class="form-row">
                    <label class="form-label" for="action_taken">Ação tomada</label>
                    <textarea name="action_taken" id="action_taken" class="form-textarea" rows="4" placeholder="Descreva o que foi feito">{{ old('action_taken', $order->action_taken) }}</textarea>
                </div>

                <div class="form-actions">
                    <button type="submit" class="btn btn-primary"><i class="fa-solid fa-check"></i> Salvar</button>
                </div>
            </form>
        </div>
    </section>
</main>
@endsection
