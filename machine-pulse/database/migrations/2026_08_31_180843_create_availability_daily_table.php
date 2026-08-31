<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    /**
     * Tabela auxiliar (fora do escopo original) para não fixar os
     * números do gráfico "Performance operacional" direto no front-end.
     */
    public function up(): void
    {
        Schema::create('availability_daily', function (Blueprint $table) {
            $table->id();
            $table->string('day_label', 10);
            $table->unsignedTinyInteger('day_order');
            $table->decimal('availability_pct', 5, 2);
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('availability_daily');
    }
};
