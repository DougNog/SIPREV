<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('sensor_readings', function (Blueprint $table) {
            $table->id();
            $table->foreignId('machine_id')->constrained('machines')->cascadeOnDelete();
            $table->decimal('vibration', 6, 2);
            $table->decimal('temperature', 6, 2);
            $table->decimal('motor_current', 6, 2);
            $table->decimal('pressure', 6, 2);
            $table->dateTime('reading_date');

            $table->index(['machine_id', 'reading_date']);
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('sensor_readings');
    }
};
