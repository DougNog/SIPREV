<?php

/**
 * Configuração do futuro serviço de Chatbot IA (LLM).
 *
 * Enquanto "enabled" for false, o assistente responde com regras simples
 * baseadas nos dados do MySQL (App\Services\ChatbotClient::mockReply).
 * Quando o modelo de linguagem estiver pronto:
 *   1. Suba a API em CHATBOT_API_URL (.env);
 *   2. Defina CHATBOT_API_ENABLED=true (.env).
 * Nenhuma outra parte do sistema precisa mudar.
 *
 * Contrato esperado da API:
 *
 * POST {url}/chat
 * Body: {"message":"quais máquinas estão em risco alto?","history":[{"role":"user","content":"..."},{"role":"assistant","content":"..."}]}
 * Resposta: {"reply":"Atualmente 2 máquinas estão em risco alto: ..."}
 */

return [
    'enabled' => env('CHATBOT_API_ENABLED', false),
    'url' => env('CHATBOT_API_URL', 'http://127.0.0.1:5001'),
    'timeout' => env('CHATBOT_API_TIMEOUT', 5),
];
