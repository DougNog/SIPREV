<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('maintenance_history', function (Blueprint $table) {
            $table->id();
            $table->foreignId('machine_id')->constrained('machines')->cascadeOnDelete();
            $table->string('maintenance_type', 50);
            $table->text('description')->nullable();
            $table->string('root_cause', 255)->nullable();
            $table->text('action_taken')->nullable();
            $table->dateTime('maintenance_date');

            $table->index(['machine_id', 'maintenance_date']);
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('maintenance_history');
    }
};
