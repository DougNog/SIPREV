<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\HasMany;

class Machine extends Model
{
    public $timestamps = false;

    protected $fillable = ['name', 'tag', 'type', 'location', 'status', 'health_score'];

    protected $casts = [
        'created_at' => 'datetime',
    ];

    public function sensorReadings(): HasMany
    {
        return $this->hasMany(SensorReading::class);
    }

    public function predictions(): HasMany
    {
        return $this->hasMany(Prediction::class);
    }

    public function maintenanceOrders(): HasMany
    {
        return $this->hasMany(MaintenanceOrder::class);
    }

    public function maintenanceHistory(): HasMany
    {
        return $this->hasMany(MaintenanceHistory::class);
    }

    public function latestPrediction(): HasMany
    {
        return $this->hasMany(Prediction::class)->latest('prediction_date');
    }
}
