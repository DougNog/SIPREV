@extends('layouts.app')

@php($activeMenu = 'chatbot')

@section('title', 'Chatbot IA')

@section('content')
<main class="content">
    <div class="page-header">
        <div>
            <h1 class="page-title">Chatbot IA</h1>
            <p class="page-subtitle">Pergunte sobre máquinas, risco de falha, disponibilidade e chamados</p>
        </div>
        <span class="live-indicator"><span class="live-dot" style="background:#f59e0b"></span> Modo demonstração</span>
    </div>

    <section class="card chat-card">
        <div class="chat-window" id="chat-window">
            <div class="chat-bubble assistant">
                Olá! Sou o assistente do Machine Pulse (modo demonstração, sem IA conectada ainda). Posso responder com dados reais do sistema — pergunte sobre máquinas críticas, risco de falha, disponibilidade ou chamados.
            </div>
        </div>

        <div class="chat-suggestions">
            <button type="button" class="chat-chip">Quais máquinas estão em risco alto?</button>
            <button type="button" class="chat-chip">Qual a disponibilidade da planta?</button>
            <button type="button" class="chat-chip">Quantos chamados estão abertos?</button>
        </div>

        <form id="chat-form" class="chat-input-bar">
            <input type="text" id="chat-input" class="form-input" placeholder="Digite sua pergunta..." maxlength="500" autocomplete="off" required>
            <button type="submit" class="btn btn-primary"><i class="fa-solid fa-paper-plane"></i></button>
        </form>
    </section>
</main>
@endsection

@push('scripts')
    <script src="{{ asset('assets/js/chatbot.js') }}" data-api-url="{{ route('api.chatbot.ask') }}"></script>
@endpush
