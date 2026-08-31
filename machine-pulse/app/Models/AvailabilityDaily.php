<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class AvailabilityDaily extends Model
{
    public $timestamps = false;

    protected $table = 'availability_daily';

    protected $fillable = ['day_label', 'day_order', 'availability_pct'];
}
