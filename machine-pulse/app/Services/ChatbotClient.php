<?php

namespace App\Services;

use App\Models\AvailabilityDaily;
use App\Models\Machine;
use App\Models\MaintenanceOrder;
use App\Models\Prediction;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use Illuminate\Support\Str;

/**
 * Camada de comunicação com o futuro modelo de linguagem (LLM).
 *
 * Igual em espírito ao App\Services\MlApiClient: o resto do sistema só
 * chama ChatbotClient::ask() e recebe sempre o mesmo formato de resposta,
 * independente de config('chatbot_api.enabled'). Enquanto o LLM real não
 * existe, as perguntas são respondidas por regras simples consultando o
 * MySQL diretamente.
 */
class ChatbotClient
{
    /**
     * @param  array<int, array{role: string, content: string}>  $history
     * @return array{reply: string, source: string}
     */
    public static function ask(string $message, array $history = []): array
    {
        if (config('chatbot_api.enabled')) {
            return self::callRealApi($message, $history);
        }

        return [
            'reply' => self::mockReply($message),
            'source' => 'mock',
        ];
    }

    private static function callRealApi(string $message, array $history): array
    {
        try {
            $response = Http::timeout(config('chatbot_api.timeout'))
                ->post(rtrim(config('chatbot_api.url'), '/') . '/chat', [
                    'message' => $message,
                    'history' => $history,
                ]);

            if (! $response->successful()) {
                Log::warning('ChatbotClient: resposta não bem-sucedida da API de IA', ['status' => $response->status()]);

                return ['reply' => 'O assistente de IA está indisponível no momento. Tente novamente em instantes.', 'source' => 'error'];
            }

            return ['reply' => $response->json('reply', ''), 'source' => 'api'];
        } catch (\Throwable $e) {
            Log::error('ChatbotClient: falha ao consultar API de IA', ['message' => $e->getMessage()]);

            return ['reply' => 'O assistente de IA está indisponível no momento. Tente novamente em instantes.', 'source' => 'error'];
        }
    }

    /**
     * Assistente de demonstração: interpreta palavras-chave da pergunta e
     * responde com dados reais do MySQL, sem nenhum modelo de IA envolvido.
     */
    private static function mockReply(string $message): string
    {
        $text = Str::lower(Str::ascii($message));

        if (preg_match('/\b(oi|ola|bom dia|boa tarde|boa noite|eae)\b/', $text)) {
            return 'Olá! Sou o assistente do Machine Pulse (modo demonstração). Posso falar sobre máquinas críticas, risco de falha, disponibilidade e chamados abertos. O que você gostaria de saber?';
        }

        if (preg_match('/\b(ajuda|o que voce faz|como funciona|comandos)\b/', $text)) {
            return "Posso responder sobre:\n"
                . "• máquinas críticas ou paradas\n"
                . "• risco de falha predito pelo modelo de ML\n"
                . "• disponibilidade média da planta\n"
                . "• chamados abertos, planejados ou concluídos\n"
                . "• uma máquina específica, pelo nome ou tag (ex.: \"Compressor 02\")";
        }

        foreach (Machine::orderByRaw('LENGTH(name) DESC')->get(['id', 'name', 'tag']) as $machine) {
            $needle = Str::lower(Str::ascii($machine->name));
            $tagNeedle = Str::lower(Str::ascii($machine->tag));

            if (Str::contains($text, $needle) || ($tagNeedle !== '' && Str::contains($text, $tagNeedle))) {
                return self::machineSummary($machine->id);
            }
        }

        if (preg_match('/\b(critic|parada|paradas)\b/', $text)) {
            $machines = Machine::where('status', 'critico')->pluck('name');

            if ($machines->isEmpty()) {
                return 'Nenhuma máquina está em estado crítico no momento.';
            }

            return "Há {$machines->count()} máquina(s) em estado crítico agora: " . $machines->implode(', ') . '.';
        }

        if (preg_match('/\b(risco|falha|preditiv)\b/', $text)) {
            $latestIds = DB::table('predictions')->select(DB::raw('MAX(id) as id'))->groupBy('machine_id');

            $highRisk = Prediction::whereIn('predictions.id', $latestIds)
                ->join('machines', 'machines.id', '=', 'predictions.machine_id')
                ->where('risk_level', 'alto')
                ->orderByDesc('failure_probability')
                ->get(['machines.name as machine', 'predictions.failure_probability']);

            if ($highRisk->isEmpty()) {
                return 'Nenhuma máquina está classificada em risco alto pelo modelo de ML no momento.';
            }

            $lines = $highRisk->map(fn ($p) => "- {$p->machine}: " . round($p->failure_probability * 100) . '% de probabilidade de falha');

            return "Máquinas em risco alto (modelo de ML):\n" . $lines->implode("\n");
        }

        if (preg_match('/\b(disponibilidade|uptime|performance)\b/', $text)) {
            $rows = AvailabilityDaily::orderBy('day_order')->get();
            $avg = $rows->isNotEmpty() ? round($rows->avg('availability_pct'), 1) : 0;

            return "A disponibilidade média da planta nos últimos 7 dias é de {$avg}%.";
        }

        if (preg_match('/\b(chamado|chamados|ordem|ordens|os)\b/', $text)) {
            $counts = MaintenanceOrder::select('status', DB::raw('count(*) as total'))
                ->groupBy('status')
                ->pluck('total', 'status');

            if ($counts->isEmpty()) {
                return 'Não há chamados registrados.';
            }

            $lines = $counts->map(fn ($total, $status) => "- {$status}: {$total}");

            return "Situação atual dos chamados:\n" . $lines->implode("\n");
        }

        return 'Ainda estou em modo demonstração (sem um modelo de IA conectado), mas já consigo consultar os dados reais do sistema. '
            . 'Pergunte, por exemplo: "quais máquinas estão em risco alto?", "qual a disponibilidade da planta?" ou "quantos chamados estão abertos?".';
    }

    private static function machineSummary(int $machineId): string
    {
        $prediction = MlApiClient::predict($machineId);
        $machine = Machine::find($machineId);

        if (! $machine) {
            return 'Não encontrei essa máquina no sistema.';
        }

        $status = match ($machine->status) {
            'operando' => 'operando normalmente',
            'atencao' => 'em atenção',
            'critico' => 'em estado crítico',
            default => $machine->status,
        };

        $summary = "{$machine->name} ({$machine->tag}) está {$status}, com saúde de {$machine->health_score}%.";

        if ($prediction) {
            $pct = round($prediction['failure_probability'] * 100);
            $summary .= " O modelo de ML estima {$pct}% de probabilidade de falha (risco {$prediction['risk_level']})";
            $summary .= $prediction['predicted_days_min'] !== null
                ? ", com falha provável em {$prediction['predicted_days_min']}-{$prediction['predicted_days_max']} dias."
                : '.';
        }

        return $summary;
    }
}
