<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class MaintenanceOrder extends Model
{
    public $timestamps = false;

    protected $fillable = [
        'os_number', 'machine_id', 'type', 'priority', 'description', 'responsible',
        'status', 'root_cause', 'failure_type', 'action_taken', 'completed_at',
    ];

    protected $casts = [
        'created_at' => 'datetime',
        'completed_at' => 'datetime',
    ];

    public function machine(): BelongsTo
    {
        return $this->belongsTo(Machine::class);
    }
}
