<?php

/**
 * Configuração da futura API de Machine Learning.
 *
 * O modelo preditivo está sendo desenvolvido separadamente (Python /
 * Flask ou FastAPI) e ainda não existe. Enquanto "enabled" for false,
 * todo o sistema usa dados simulados/armazenados no MySQL via
 * App\Services\MlApiClient.
 *
 * Quando o modelo estiver pronto:
 *   1. Suba a API em ML_API_URL (.env);
 *   2. Defina ML_API_ENABLED=true (.env).
 * Nenhuma outra parte do sistema precisa mudar.
 *
 * Contrato esperado da API:
 *
 * POST {url}/predict
 * Body: {"machine_id":7,"vibration":8.4,"temperature":82,"motor_current":16.2,"days_since_maintenance":46}
 * Resposta: {"failure_probability":0.87,"risk_level":"critical","predicted_failure":"bearing_failure",
 *            "predicted_days_min":6,"predicted_days_max":10,"health_score":41}
 */

return [
    'enabled' => env('ML_API_ENABLED', false),
    'url' => env('ML_API_URL', 'http://127.0.0.1:5000'),
    'timeout' => env('ML_API_TIMEOUT', 5),
];
