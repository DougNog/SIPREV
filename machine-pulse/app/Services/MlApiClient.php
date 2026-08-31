<?php

namespace App\Services;

use App\Models\Prediction;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;

/**
 * Camada de comunicação com o modelo de Machine Learning.
 *
 * Esta é a ÚNICA classe que deve saber se os dados vêm do mock/MySQL ou
 * de uma API real. O restante do sistema (dashboard, chatbot, telas de
 * ML) sempre chama MlApiClient::predict() e recebe o mesmo formato de
 * resposta, independente de config('ml_api.enabled').
 */
class MlApiClient
{
    /**
     * Solicita uma predição de falha para uma máquina.
     *
     * @param  array  $sensorData  ['vibration','temperature','motor_current','days_since_maintenance']
     * @return array|null failure_probability, risk_level, predicted_failure,
     *                     predicted_days_min/max, health_score
     */
    public static function predict(int $machineId, array $sensorData = []): ?array
    {
        if (config('ml_api.enabled')) {
            return self::callRealApi($machineId, $sensorData);
        }

        return self::mockFromDatabase($machineId);
    }

    /**
     * Chamada real à API Python (Flask/FastAPI) do modelo de ML.
     * Só é usada quando ml_api.enabled = true.
     */
    private static function callRealApi(int $machineId, array $sensorData): ?array
    {
        $payload = array_merge(['machine_id' => $machineId], $sensorData);

        try {
            $response = Http::timeout(config('ml_api.timeout'))
                ->post(rtrim(config('ml_api.url'), '/') . '/predict', $payload);

            if (! $response->successful()) {
                Log::warning('MlApiClient: resposta não bem-sucedida da API de ML', ['status' => $response->status()]);

                return null;
            }

            return $response->json();
        } catch (\Throwable $e) {
            Log::error('MlApiClient: falha ao consultar API de ML', ['message' => $e->getMessage()]);

            return null;
        }
    }

    /**
     * Enquanto o modelo real não existe, busca a predição mais recente
     * já armazenada em `predictions` para simular a resposta da API.
     */
    private static function mockFromDatabase(int $machineId): ?array
    {
        $prediction = Prediction::where('machine_id', $machineId)
            ->orderByDesc('prediction_date')
            ->with('machine')
            ->first();

        if (! $prediction) {
            return null;
        }

        return [
            'failure_probability' => (float) $prediction->failure_probability,
            'risk_level' => $prediction->risk_level,
            'predicted_failure' => $prediction->predicted_failure,
            'predicted_days_min' => $prediction->predicted_days_min,
            'predicted_days_max' => $prediction->predicted_days_max,
            'health_score' => $prediction->machine->health_score,
        ];
    }
}
