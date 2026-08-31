@php
    $menuItems = [
        'dashboard' => ['label' => 'Dashboard', 'icon' => 'fa-gauge-high', 'route' => 'dashboard'],
        'chatbot' => ['label' => 'Chatbot IA', 'icon' => 'fa-comment-dots', 'route' => 'chatbot.index'],
        'ml' => ['label' => 'Machine Learning', 'icon' => 'fa-brain', 'route' => 'ml.index'],
        'chamados' => ['label' => 'Chamados', 'icon' => 'fa-clipboard-list', 'route' => 'chamados.index'],
    ];
@endphp
<aside class="sidebar">
    <div class="sidebar-brand">
        <div class="brand-mark"><i class="fa-solid fa-wave-square"></i></div>
        <div class="brand-text">
            <span class="brand-name">MACHINE<br>PULSE</span>
            <span class="brand-subtitle">Industrial Intelligence</span>
        </div>
    </div>

    <nav class="sidebar-nav">
        @foreach ($menuItems as $key => $item)
            <a href="{{ route($item['route']) }}" class="nav-item {{ $activeMenu === $key ? 'active' : '' }}">
                <i class="fa-solid {{ $item['icon'] }}"></i>
                <span>{{ $item['label'] }}</span>
            </a>
        @endforeach
    </nav>

    <div class="sidebar-footer">
        <div class="user-badge">
            <div class="user-avatar"><i class="fa-solid fa-user"></i></div>
            <div class="user-info">
                <span class="user-name">Equipe de Manutenção</span>
                <span class="user-role">Painel operacional</span>
            </div>
        </div>
    </div>
</aside>
