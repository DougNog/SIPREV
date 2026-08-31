<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use App\Models\AvailabilityDaily;
use App\Models\Machine;
use App\Models\MaintenanceOrder;
use App\Models\Prediction;
use Illuminate\Http\JsonResponse;
use Illuminate\Support\Facades\DB;

/**
 * Retorna, em JSON, todos os números exibidos na tela "Visão Geral da
 * Operação". Todos os valores vêm do MySQL — nada é fixado aqui.
 */
class DashboardDataController extends Controller
{
    public function index(): JsonResponse
    {
        // Subconsulta reutilizada: a predição mais recente de cada máquina.
        $latestPredictionIds = DB::table('predictions')
            ->select(DB::raw('MAX(id) as id'))
            ->groupBy('machine_id');

        // -----------------------------------------------------------------
        // Cards superiores
        // -----------------------------------------------------------------
        $totalMachines = Machine::count();
        $machinesRunning = Machine::where('status', 'operando')->count();
        $machinesRunningToday = Machine::where('status', 'operando')
            ->whereDate('created_at', now()->toDateString())
            ->count();
        $criticalStopped = Machine::where('status', 'critico')->count();
        $preventiveUpcoming = MaintenanceOrder::where('type', 'Preventiva')
            ->whereIn('status', ['Aberto', 'Planejado'])
            ->count();
        $predictedRisk = Prediction::whereIn('id', $latestPredictionIds)
            ->where('risk_level', 'alto')
            ->count();

        // -----------------------------------------------------------------
        // Performance operacional (disponibilidade média — últimos 7 dias)
        // -----------------------------------------------------------------
        $availabilityRows = AvailabilityDaily::orderBy('day_order')->get();
        $availabilityAvg = $availabilityRows->isNotEmpty()
            ? round($availabilityRows->avg('availability_pct'), 1)
            : 0;

        // -----------------------------------------------------------------
        // Alertas preditivos (top 3 maiores probabilidades de falha)
        // -----------------------------------------------------------------
        $alerts = Prediction::whereIn('predictions.id', $latestPredictionIds)
            ->join('machines', 'machines.id', '=', 'predictions.machine_id')
            ->orderByDesc('failure_probability')
            ->limit(3)
            ->get(['machines.name as machine', 'predictions.predicted_failure as issue', 'predictions.failure_probability'])
            ->map(fn ($row) => [
                'machine' => $row->machine,
                'issue' => $row->issue,
                'probability_pct' => (int) round($row->failure_probability * 100),
            ]);

        // -----------------------------------------------------------------
        // Status do maquinário (saudáveis / atenção / alto risco)
        // -----------------------------------------------------------------
        $riskCounts = Prediction::whereIn('id', $latestPredictionIds)
            ->select('risk_level', DB::raw('COUNT(*) as total'))
            ->groupBy('risk_level')
            ->pluck('total', 'risk_level');

        $statusSummary = [
            'total' => $totalMachines,
            'healthy' => (int) ($riskCounts['baixo'] ?? 0),
            'attention' => (int) ($riskCounts['moderado'] ?? 0),
            'high_risk' => (int) ($riskCounts['alto'] ?? 0),
            'availability_avg' => $availabilityAvg,
        ];

        // -----------------------------------------------------------------
        // Prioridades de hoje: 1 crítica, 1 preventiva e 1 de atenção,
        // sem repetir máquina entre os 3 cartões.
        // -----------------------------------------------------------------
        $priorities = [];
        $usedIds = [];

        $critical = Machine::where('machines.status', 'critico')
            ->join('predictions', function ($join) use ($latestPredictionIds) {
                $join->on('predictions.machine_id', '=', 'machines.id')
                    ->whereIn('predictions.id', $latestPredictionIds);
            })
            ->orderByDesc('predictions.failure_probability')
            ->orderBy('machines.id')
            ->first(['machines.id', 'machines.name', 'machines.health_score', 'predictions.predicted_days_min', 'predictions.predicted_days_max']);

        if ($critical) {
            $usedIds[] = $critical->id;
            $priorities[] = [
                'tag' => 'critico',
                'tag_label' => 'Crítico',
                'machine' => $critical->name,
                'health_score' => (int) $critical->health_score,
                'meta' => $critical->predicted_days_min !== null
                    ? "Falha provável: {$critical->predicted_days_min}-{$critical->predicted_days_max} dias"
                    : 'Falha provável em breve',
                'action_label' => 'Abrir chamado',
                'action_type' => 'open_ticket',
                'machine_id' => (int) $critical->id,
            ];
        }

        $preventive = Machine::whereNotIn('machines.id', $usedIds ?: [0])
            ->join('maintenance_orders', 'maintenance_orders.machine_id', '=', 'machines.id')
            ->where('maintenance_orders.type', 'Preventiva')
            ->where('maintenance_orders.status', 'Planejado')
            ->orderBy('maintenance_orders.id')
            ->first(['machines.id', 'machines.name', 'machines.health_score']);

        if ($preventive) {
            $usedIds[] = $preventive->id;
            $priorities[] = [
                'tag' => 'preventiva',
                'tag_label' => 'Preventiva',
                'machine' => $preventive->name,
                'health_score' => (int) $preventive->health_score,
                'meta' => 'Janela sugerida: Hoje',
                'action_label' => 'Planejar',
                'action_type' => 'plan',
                'machine_id' => (int) $preventive->id,
            ];
        }

        $attention = Machine::where('machines.status', 'atencao')
            ->whereNotIn('machines.id', $usedIds ?: [0])
            ->join('predictions', function ($join) use ($latestPredictionIds) {
                $join->on('predictions.machine_id', '=', 'machines.id')
                    ->whereIn('predictions.id', $latestPredictionIds);
            })
            ->where('predictions.risk_level', 'alto')
            ->orderBy('machines.id')
            ->first(['machines.id', 'machines.name', 'machines.health_score']);

        if ($attention) {
            $priorities[] = [
                'tag' => 'atencao',
                'tag_label' => 'Atenção ML',
                'machine' => $attention->name,
                'health_score' => (int) $attention->health_score,
                'meta' => 'Próxima ação: Inspecionar',
                'action_label' => 'Analisar no ML',
                'action_type' => 'analyze_ml',
                'machine_id' => (int) $attention->id,
            ];
        }

        return response()->json([
            'stats' => [
                'machines_running' => $machinesRunning,
                'machines_running_delta' => $machinesRunningToday,
                'critical_stopped' => $criticalStopped,
                'preventive_upcoming' => $preventiveUpcoming,
                'predicted_risk' => $predictedRisk,
            ],
            'performance' => [
                'availability_avg' => $availabilityAvg,
                'days' => $availabilityRows->pluck('day_label'),
                'values' => $availabilityRows->pluck('availability_pct')->map(fn ($v) => (float) $v),
            ],
            'alerts' => $alerts,
            'status_summary' => $statusSummary,
            'priorities' => $priorities,
        ], 200, [], JSON_UNESCAPED_UNICODE);
    }
}
