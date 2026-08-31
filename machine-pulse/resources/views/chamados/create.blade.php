@extends('layouts.app')

@php($activeMenu = 'chamados')

@section('title', 'Novo chamado')

@section('content')
<main class="content">
    <div class="page-header">
        <div>
            <h1 class="page-title">Novo chamado</h1>
            <p class="page-subtitle">Abrir uma nova ordem de serviço de manutenção</p>
        </div>
        <a href="{{ route('chamados.index') }}" class="btn btn-outline"><i class="fa-solid fa-arrow-left"></i> Voltar</a>
    </div>

    <section class="card form-card">
        @if ($errors->any())
            <div class="alert-banner danger">
                <ul>
                    @foreach ($errors->all() as $error)
                        <li>{{ $error }}</li>
                    @endforeach
                </ul>
            </div>
        @endif

        <form method="POST" action="{{ route('chamados.store') }}">
            @csrf

            <div class="form-row">
                <label class="form-label" for="machine_id">Máquina</label>
                <select name="machine_id" id="machine_id" class="form-select" required>
                    <option value="">Selecione...</option>
                    @foreach ($machines as $machine)
                        <option value="{{ $machine->id }}" @selected(old('machine_id') == $machine->id)>{{ $machine->name }} ({{ $machine->tag }})</option>
                    @endforeach
                </select>
            </div>

            <div class="form-row form-row-split">
                <div>
                    <label class="form-label" for="type">Tipo</label>
                    <select name="type" id="type" class="form-select" required>
                        @foreach ($types as $type)
                            <option value="{{ $type }}" @selected(old('type') === $type)>{{ $type }}</option>
                        @endforeach
                    </select>
                </div>
                <div>
                    <label class="form-label" for="priority">Prioridade</label>
                    <select name="priority" id="priority" class="form-select" required>
                        @foreach ($priorities as $priority)
                            <option value="{{ $priority }}" @selected(old('priority') === $priority)>{{ $priority }}</option>
                        @endforeach
                    </select>
                </div>
            </div>

            <div class="form-row">
                <label class="form-label" for="responsible">Responsável</label>
                <input type="text" name="responsible" id="responsible" class="form-input" value="{{ old('responsible') }}" placeholder="Nome do técnico responsável">
            </div>

            <div class="form-row">
                <label class="form-label" for="description">Descrição</label>
                <textarea name="description" id="description" class="form-textarea" rows="4" placeholder="Descreva o problema ou a atividade a ser realizada">{{ old('description') }}</textarea>
            </div>

            <div class="form-actions">
                <button type="submit" class="btn btn-primary"><i class="fa-solid fa-check"></i> Abrir chamado</button>
                <a href="{{ route('chamados.index') }}" class="btn btn-outline">Cancelar</a>
            </div>
        </form>
    </section>
</main>
@endsection
