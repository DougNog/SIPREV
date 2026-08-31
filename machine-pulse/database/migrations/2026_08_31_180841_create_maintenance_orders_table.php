<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('maintenance_orders', function (Blueprint $table) {
            $table->id();
            $table->string('os_number', 20)->unique();
            $table->foreignId('machine_id')->constrained('machines')->cascadeOnDelete();
            $table->string('type', 30);
            $table->enum('priority', ['Crítica', 'Alta', 'Média', 'Baixa']);
            $table->text('description')->nullable();
            $table->string('responsible', 100)->nullable();
            $table->enum('status', ['Aberto', 'Planejado', 'Em execução', 'Aguardando', 'Concluído'])->default('Aberto');
            $table->string('root_cause', 255)->nullable();
            $table->string('failure_type', 100)->nullable();
            $table->text('action_taken')->nullable();
            $table->timestamp('created_at')->useCurrent();
            $table->dateTime('completed_at')->nullable();

            $table->index('status');
            $table->index('priority');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('maintenance_orders');
    }
};
