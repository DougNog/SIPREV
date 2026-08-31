<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use App\Models\Machine;
use App\Models\SensorReading;
use App\Services\MlApiClient;
use Illuminate\Http\JsonResponse;

/**
 * Retorna, em JSON, os dados da tela "Machine Learning": predição por
 * máquina (via MlApiClient — mock ou API real, dependendo de
 * config('ml_api.enabled')) e a última leitura de sensores de cada uma.
 */
class MlDataController extends Controller
{
    public function index(): JsonResponse
    {
        $machines = Machine::orderBy('name')->get();

        $rows = $machines->map(function (Machine $machine) {
            $prediction = MlApiClient::predict($machine->id);
            $reading = SensorReading::where('machine_id', $machine->id)
                ->orderByDesc('reading_date')
                ->first();

            return [
                'id' => $machine->id,
                'name' => $machine->name,
                'tag' => $machine->tag,
                'type' => $machine->type,
                'location' => $machine->location,
                'status' => $machine->status,
                'health_score' => (int) $machine->health_score,
                'prediction' => $prediction ? [
                    'failure_probability_pct' => (int) round($prediction['failure_probability'] * 100),
                    'risk_level' => $prediction['risk_level'],
                    'predicted_failure' => $prediction['predicted_failure'],
                    'predicted_days_min' => $prediction['predicted_days_min'],
                    'predicted_days_max' => $prediction['predicted_days_max'],
                ] : null,
                'sensors' => $reading ? [
                    'vibration' => (float) $reading->vibration,
                    'temperature' => (float) $reading->temperature,
                    'motor_current' => (float) $reading->motor_current,
                    'pressure' => (float) $reading->pressure,
                    'reading_date' => $reading->reading_date->format('d/m/Y H:i'),
                ] : null,
            ];
        })->sortByDesc(fn ($row) => $row['prediction']['failure_probability_pct'] ?? -1)->values();

        return response()->json([
            'model' => [
                'enabled' => (bool) config('ml_api.enabled'),
                'source' => config('ml_api.enabled') ? 'api' : 'mock',
                'url' => config('ml_api.url'),
            ],
            'summary' => [
                'total' => $machines->count(),
                'high_risk' => $rows->filter(fn ($r) => ($r['prediction']['risk_level'] ?? null) === 'alto')->count(),
                'moderate_risk' => $rows->filter(fn ($r) => ($r['prediction']['risk_level'] ?? null) === 'moderado')->count(),
                'avg_health' => $machines->isNotEmpty() ? round($machines->avg('health_score'), 1) : 0,
            ],
            'machines' => $rows,
        ], 200, [], JSON_UNESCAPED_UNICODE);
    }
}
