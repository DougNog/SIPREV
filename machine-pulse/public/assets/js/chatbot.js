/**
 * Chatbot IA — envia perguntas para /api/chatbot e exibe as respostas.
 * O backend decide (config('chatbot_api.enabled')) se responde com regras
 * simples sobre o MySQL ou com uma futura API de IA real.
 */

const history = [];

document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('chat-form');
    const input = document.getElementById('chat-input');

    form.addEventListener('submit', (e) => {
        e.preventDefault();
        const message = input.value.trim();
        if (!message) return;
        input.value = '';
        sendMessage(message);
    });

    document.querySelectorAll('.chat-chip').forEach((chip) => {
        chip.addEventListener('click', () => sendMessage(chip.textContent.trim()));
    });
});

function appendBubble(role, text) {
    const window_ = document.getElementById('chat-window');
    const bubble = document.createElement('div');
    bubble.className = `chat-bubble ${role}`;
    bubble.textContent = text;
    window_.appendChild(bubble);
    window_.scrollTop = window_.scrollHeight;
    return bubble;
}

async function sendMessage(message) {
    appendBubble('user', message);
    const pending = appendBubble('assistant pending', 'Digitando...');

    try {
        const apiUrl = document.querySelector('script[data-api-url]')?.dataset.apiUrl || '/api/chatbot';
        const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content;

        const response = await fetch(apiUrl, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRF-TOKEN': csrfToken,
                Accept: 'application/json',
            },
            body: JSON.stringify({ message, history: history.slice(-10) }),
        });

        if (!response.ok) throw new Error('Falha na resposta da API');
        const data = await response.json();

        pending.classList.remove('pending');
        pending.textContent = data.reply;

        history.push({ role: 'user', content: message });
        history.push({ role: 'assistant', content: data.reply });
    } catch (err) {
        console.error('Erro ao consultar o chatbot:', err);
        pending.classList.remove('pending');
        pending.textContent = 'Não consegui responder agora. Tente novamente em instantes.';
    }
}
