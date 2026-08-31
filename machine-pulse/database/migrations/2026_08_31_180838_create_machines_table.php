<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('machines', function (Blueprint $table) {
            $table->id();
            $table->string('name', 100);
            $table->string('tag', 30)->unique();
            $table->string('type', 60);
            $table->string('location', 100);
            $table->enum('status', ['operando', 'atencao', 'critico'])->default('operando');
            $table->unsignedTinyInteger('health_score')->default(100);
            $table->timestamp('created_at')->useCurrent();

            $table->index('status');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('machines');
    }
};
