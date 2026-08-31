<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class Prediction extends Model
{
    public $timestamps = false;

    protected $fillable = [
        'machine_id', 'failure_probability', 'predicted_failure',
        'predicted_days_min', 'predicted_days_max', 'risk_level',
        'model_version', 'prediction_date',
    ];

    protected $casts = [
        'failure_probability' => 'float',
        'prediction_date' => 'datetime',
    ];

    public function machine(): BelongsTo
    {
        return $this->belongsTo(Machine::class);
    }
}
