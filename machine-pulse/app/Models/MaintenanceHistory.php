<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class MaintenanceHistory extends Model
{
    public $timestamps = false;

    protected $table = 'maintenance_history';

    protected $fillable = ['machine_id', 'maintenance_type', 'description', 'root_cause', 'action_taken', 'maintenance_date'];

    protected $casts = [
        'maintenance_date' => 'datetime',
    ];

    public function machine(): BelongsTo
    {
        return $this->belongsTo(Machine::class);
    }
}
