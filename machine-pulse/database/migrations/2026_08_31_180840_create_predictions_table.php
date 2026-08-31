<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('predictions', function (Blueprint $table) {
            $table->id();
            $table->foreignId('machine_id')->constrained('machines')->cascadeOnDelete();
            $table->decimal('failure_probability', 4, 2);
            $table->string('predicted_failure', 150)->nullable();
            $table->unsignedSmallInteger('predicted_days_min')->nullable();
            $table->unsignedSmallInteger('predicted_days_max')->nullable();
            $table->enum('risk_level', ['baixo', 'moderado', 'alto']);
            $table->string('model_version', 20)->default('mock-v1');
            $table->dateTime('prediction_date');

            $table->index(['machine_id', 'prediction_date']);
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('predictions');
    }
};
