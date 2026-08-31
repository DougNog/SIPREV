<?php

namespace Database\Seeders;

use Illuminate\Database\Seeder;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Hash;
use Illuminate\Support\Str;

/**
 * Popula o banco com dados fictícios suficientes para demonstrar todo o
 * sistema (dashboard, chatbot, ML e chamados), mantendo os totais
 * combinados com o briefing do projeto (42 operando / 3 críticas / 7
 * preventivas / 5 em alto risco / 94,8% de disponibilidade / 12 chamados
 * abertos / 3 críticos / 6 em execução / 41 resolvidos no mês).
 */
class MachinePulseSeeder extends Seeder
{
    private array $typeCounters = [];

    private array $shortNames = [
        'Bomba Centrífuga' => 'Bomba', 'Compressor de Ar' => 'Compressor', 'Motor Elétrico' => 'Motor',
        'Redutor de Velocidade' => 'Redutor', 'Centrífuga Industrial' => 'Centrífuga', 'Válvula de Controle' => 'Válvula',
        'Ventilador Industrial' => 'Ventilador', 'Prensa Hidráulica' => 'Prensa', 'Torno CNC' => 'Torno',
        'Esteira Transportadora' => 'Esteira', 'Gerador Diesel' => 'Gerador', 'Transformador' => 'Transformador',
    ];

    public function run(): void
    {
        $today = now();
        $daysAgo = fn (int $d) => now()->subDays($d);

        // ---------------------------------------------------------
        // Usuários
        // ---------------------------------------------------------
        DB::table('users')->insert([
            ['name' => 'Douglas Penido', 'email' => 'douglasnpenido@yahoo.com.br', 'password' => Hash::make('machinepulse2026'), 'role' => 'admin', 'created_at' => $today, 'updated_at' => $today],
            ['name' => 'Mariana Santos', 'email' => 'm.santos@machinepulse.local', 'password' => Hash::make('senha123'), 'role' => 'tecnico', 'created_at' => $today, 'updated_at' => $today],
            ['name' => 'Rafael Lima', 'email' => 'r.lima@machinepulse.local', 'password' => Hash::make('senha123'), 'role' => 'tecnico', 'created_at' => $today, 'updated_at' => $today],
        ]);

        // ---------------------------------------------------------
        // Máquinas nomeadas explicitamente no briefing
        // ---------------------------------------------------------
        $machines = [];
        $machines[] = $this->machine(1, 'Bomba de Processo 07', 'BMB-07', 'Bomba Centrífuga', 'Área de Processo', 'critico', 41, $daysAgo(410));
        $machines[] = $this->machine(2, 'Compressor 02', 'CMP-02', 'Compressor de Ar', 'Casa de Máquinas', 'atencao', 68, $daysAgo(520));
        $machines[] = $this->machine(3, 'Centrífuga 04', 'CTF-04', 'Centrífuga Industrial', 'Área de Processo', 'atencao', 72, $daysAgo(300));
        $machines[] = $this->machine(4, 'Motor Linha 01', 'MOT-01', 'Motor Elétrico', 'Linha de Produção 1', 'operando', 88, $daysAgo(600));
        $machines[] = $this->machine(5, 'Redutor 03', 'RED-03', 'Redutor de Velocidade', 'Linha de Produção 2', 'atencao', 60, $daysAgo(275));
        $machines[] = $this->machine(6, 'Bomba Utilidades 05', 'BMB-05', 'Bomba Centrífuga', 'Utilidades', 'operando', 93, $daysAgo(700));

        // 2 máquinas de alto risco geradas (fp entre 0.70 e 0.72, abaixo da Centrífuga 04)
        $machines[] = $this->machine(7, 'Bomba de Processo 12', 'BMB-12', 'Bomba Centrífuga', 'Área de Processo', 'critico', 46, $daysAgo(150));
        $machines[] = $this->machine(8, 'Prensa Hidráulica 02', 'PRH-02', 'Prensa Hidráulica', 'Linha de Produção 3', 'critico', 50, $daysAgo(90));

        $types = array_keys($this->shortNames);
        $locations = ['Área de Processo', 'Casa de Máquinas', 'Linha de Produção 1', 'Linha de Produção 2', 'Linha de Produção 3', 'Utilidades', 'Subestação', 'Pátio Industrial'];

        $predictions = [];
        $predictions[] = $this->prediction(1, 0.10, 'baixo', null, null, null, $daysAgo(8));
        $predictions[] = $this->prediction(1, 0.12, 'baixo', null, null, null, $daysAgo(7));
        $predictions[] = $this->prediction(1, 0.14, 'baixo', null, null, null, $daysAgo(6));
        $predictions[] = $this->prediction(1, 0.16, 'baixo', null, null, null, $daysAgo(5));
        $predictions[] = $this->prediction(1, 0.20, 'baixo', null, null, null, $daysAgo(4));
        $predictions[] = $this->prediction(1, 0.24, 'baixo', null, null, null, $daysAgo(3));
        $predictions[] = $this->prediction(1, 0.30, 'moderado', 'Vibração crescente', null, null, $daysAgo(2));
        $predictions[] = $this->prediction(1, 0.40, 'moderado', 'Vibração crescente', 14, 20, $daysAgo(1));
        $predictions[] = $this->prediction(1, 0.87, 'alto', 'Vibração crescente', 6, 10, $today);

        $predictions[] = $this->prediction(2, 0.78, 'alto', 'Temperatura anormal', 10, 16, $today);
        $predictions[] = $this->prediction(3, 0.72, 'alto', 'Desgaste provável', 14, 21, $today);
        $predictions[] = $this->prediction(4, 0.15, 'baixo', null, null, null, $today);
        $predictions[] = $this->prediction(5, 0.45, 'moderado', 'Aquecimento leve do redutor', 25, 35, $today);
        $predictions[] = $this->prediction(6, 0.08, 'baixo', null, null, null, $today);
        $predictions[] = $this->prediction(7, 0.71, 'alto', 'Desalinhamento de eixo', 12, 18, $today);
        $predictions[] = $this->prediction(8, 0.705, 'alto', 'Fadiga estrutural', 15, 22, $today);

        $nextId = 9;

        // 4 moderadas em atenção (0.40-0.70)
        foreach ([['fp' => 0.65, 'health' => 55], ['fp' => 0.58, 'health' => 60], ['fp' => 0.52, 'health' => 63], ['fp' => 0.48, 'health' => 65]] as $m) {
            $type = $types[array_rand($types)];
            $name = $this->nextName($type);
            $machines[] = $this->machine($nextId, $name, $this->tagFor($name, $nextId), $type, $locations[array_rand($locations)], 'atencao', $m['health'], $daysAgo(rand(60, 500)));
            $predictions[] = $this->prediction($nextId, $m['fp'], $this->riskLevelFor($m['fp']), 'Tendência de desgaste', 20, 30, $today);
            $nextId++;
        }

        // 4 moderadas operando (0.40-0.70)
        foreach ([['fp' => 0.44, 'health' => 68], ['fp' => 0.42, 'health' => 70], ['fp' => 0.55, 'health' => 62], ['fp' => 0.60, 'health' => 59]] as $m) {
            $type = $types[array_rand($types)];
            $name = $this->nextName($type);
            $machines[] = $this->machine($nextId, $name, $this->tagFor($name, $nextId), $type, $locations[array_rand($locations)], 'operando', $m['health'], $daysAgo(rand(60, 500)));
            $predictions[] = $this->prediction($nextId, $m['fp'], $this->riskLevelFor($m['fp']), null, null, null, $today);
            $nextId++;
        }

        // 36 máquinas saudáveis (operando), 2 delas criadas "hoje"
        for ($i = 0; $i < 36; $i++) {
            $type = $types[array_rand($types)];
            $name = $this->nextName($type);
            $fp = round(rand(2, 39) / 100, 2);
            $health = rand(75, 99);
            $createdAt = $i < 2 ? $today : $daysAgo(rand(30, 800));
            $machines[] = $this->machine($nextId, $name, $this->tagFor($name, $nextId), $type, $locations[array_rand($locations)], 'operando', $health, $createdAt);
            $predictions[] = $this->prediction($nextId, $fp, 'baixo', null, null, null, $today);
            $nextId++;
        }

        DB::table('machines')->insert($machines);
        DB::table('predictions')->insert($predictions);

        // ---------------------------------------------------------
        // sensor_readings: 1 leitura recente por máquina
        // ---------------------------------------------------------
        $sensorReadings = [];
        foreach ($machines as $m) {
            $baseVibration = $m['status'] === 'critico' ? 8.5 : ($m['status'] === 'atencao' ? 5.5 : 2.5);
            $baseTemp = $m['status'] === 'critico' ? 82 : ($m['status'] === 'atencao' ? 68 : 55);
            $sensorReadings[] = [
                'machine_id' => $m['id'],
                'vibration' => round($baseVibration + rand(-10, 10) / 10, 2),
                'temperature' => round($baseTemp + rand(-30, 30) / 10, 2),
                'motor_current' => round(14 + rand(-20, 40) / 10, 2),
                'pressure' => round(6 + rand(-10, 10) / 10, 2),
                'reading_date' => $today,
            ];
        }
        DB::table('sensor_readings')->insert($sensorReadings);

        // ---------------------------------------------------------
        // maintenance_orders
        // ---------------------------------------------------------
        $orders = [];
        $osCounter = 2500;
        $nextOs = function () use (&$osCounter) {
            return (string) ($osCounter--);
        };

        $orders[] = $this->order('1842', 1, 'Corretiva', 'Crítica', 'Vibração elevada e ruído anormal no mancal.', 'M. Santos', 'Aberto', $daysAgo(1));
        $orders[] = $this->order('1841', 2, 'Preventiva', 'Alta', 'Programar parada assistida para inspeção térmica.', 'R. Lima', 'Planejado', $daysAgo(2));
        $orders[] = $this->order('1839', 3, 'Inspeção ML', 'Média', 'Inspecionar conjunto rotativo por desgaste provável.', 'J. Alves', 'Em execução', $daysAgo(3));
        $orders[] = $this->order('1836', 4, 'Preventiva', 'Baixa', 'Lubrificação e verificação geral programada.', 'P. Costa', 'Aguardando', $daysAgo(4));
        $orders[] = $this->order('1834', 5, 'Corretiva', 'Alta', 'Ruído incomum e aquecimento no redutor.', 'L. Souza', 'Em execução', $daysAgo(5));

        $responsibles = ['M. Santos', 'R. Lima', 'J. Alves', 'P. Costa', 'L. Souza', 'A. Ferreira', 'C. Ramos', 'T. Nunes'];
        $rootCauses = ['Desgaste de rolamento', 'Desalinhamento de eixo', 'Falha de lubrificação', 'Sobrecarga térmica', 'Contaminação do óleo'];
        $actions = ['Substituição de rolamento', 'Realinhamento do eixo', 'Troca de lubrificante', 'Ajuste de carga operacional', 'Limpeza e filtragem do óleo'];
        $failureTypes = ['Falha mecânica', 'Falha elétrica', 'Falha térmica', 'Desgaste natural'];
        $machineIds = array_column($machines, 'id');

        // mais 11 "Aberto" (total 12, incluindo a OS #1842)
        for ($i = 0; $i < 11; $i++) {
            $orders[] = $this->order($nextOs(), $machineIds[array_rand($machineIds)], 'Corretiva', $i < 2 ? 'Crítica' : 'Alta', 'Ocorrência reportada pela operação.', $responsibles[array_rand($responsibles)], 'Aberto', $daysAgo(rand(1, 6)));
        }
        // mais 6 "Planejado" (total 7, incluindo a OS #1841)
        for ($i = 0; $i < 6; $i++) {
            $orders[] = $this->order($nextOs(), $machineIds[array_rand($machineIds)], 'Preventiva', 'Média', 'Manutenção preventiva programada.', $responsibles[array_rand($responsibles)], 'Planejado', $daysAgo(rand(1, 10)));
        }
        // mais 4 "Em execução" (total 6)
        for ($i = 0; $i < 4; $i++) {
            $orders[] = $this->order($nextOs(), $machineIds[array_rand($machineIds)], 'Corretiva', 'Alta', 'Intervenção técnica em andamento.', $responsibles[array_rand($responsibles)], 'Em execução', $daysAgo(rand(1, 5)));
        }
        // mais 7 "Aguardando" (total 8)
        for ($i = 0; $i < 7; $i++) {
            $orders[] = $this->order($nextOs(), $machineIds[array_rand($machineIds)], 'Preventiva', 'Baixa', 'Aguardando peça de reposição.', $responsibles[array_rand($responsibles)], 'Aguardando', $daysAgo(rand(1, 15)));
        }
        // 41 "Concluído" neste mês
        $ordTypes = ['Corretiva', 'Preventiva', 'Inspeção ML'];
        $ordPriorities = ['Alta', 'Média', 'Baixa'];
        for ($i = 0; $i < 41; $i++) {
            $created = $daysAgo(rand(10, 28));
            $completed = $daysAgo(rand(0, 9));
            $orders[] = $this->order(
                $nextOs(), $machineIds[array_rand($machineIds)], $ordTypes[array_rand($ordTypes)], $ordPriorities[array_rand($ordPriorities)],
                'Ordem concluída.', $responsibles[array_rand($responsibles)], 'Concluído', $created, $completed,
                $rootCauses[array_rand($rootCauses)], $failureTypes[array_rand($failureTypes)], $actions[array_rand($actions)]
            );
        }

        DB::table('maintenance_orders')->insert($orders);

        // ---------------------------------------------------------
        // maintenance_history: feedback loop de chamados concluídos
        // ---------------------------------------------------------
        $history = [];
        foreach ($orders as $o) {
            if ($o['status'] === 'Concluído') {
                $history[] = [
                    'machine_id' => $o['machine_id'],
                    'maintenance_type' => $o['type'],
                    'description' => $o['description'],
                    'root_cause' => $o['root_cause'],
                    'action_taken' => $o['action_taken'],
                    'maintenance_date' => $o['completed_at'],
                ];
            }
        }
        DB::table('maintenance_history')->insert($history);

        // ---------------------------------------------------------
        // Disponibilidade semanal (gráfico de performance operacional)
        // ---------------------------------------------------------
        DB::table('availability_daily')->insert([
            ['day_label' => 'Seg', 'day_order' => 1, 'availability_pct' => 96.10],
            ['day_label' => 'Ter', 'day_order' => 2, 'availability_pct' => 95.40],
            ['day_label' => 'Qua', 'day_order' => 3, 'availability_pct' => 93.80],
            ['day_label' => 'Qui', 'day_order' => 4, 'availability_pct' => 92.90],
            ['day_label' => 'Sex', 'day_order' => 5, 'availability_pct' => 95.20],
            ['day_label' => 'Sáb', 'day_order' => 6, 'availability_pct' => 96.50],
            ['day_label' => 'Dom', 'day_order' => 7, 'availability_pct' => 93.70],
        ]);
    }

    private function machine(int $id, string $name, string $tag, string $type, string $location, string $status, int $health, $createdAt): array
    {
        return [
            'id' => $id,
            'name' => $name,
            'tag' => $tag,
            'type' => $type,
            'location' => $location,
            'status' => $status,
            'health_score' => $health,
            'created_at' => $createdAt,
        ];
    }

    private function prediction(int $machineId, float $fp, string $riskLevel, ?string $failure, ?int $daysMin, ?int $daysMax, $date): array
    {
        return [
            'machine_id' => $machineId,
            'failure_probability' => $fp,
            'predicted_failure' => $failure,
            'predicted_days_min' => $daysMin,
            'predicted_days_max' => $daysMax,
            'risk_level' => $riskLevel,
            'model_version' => 'mock-v1',
            'prediction_date' => $date,
        ];
    }

    private function order(string $osNumber, int $machineId, string $type, string $priority, string $description, string $responsible, string $status, $createdAt, $completedAt = null, ?string $rootCause = null, ?string $failureType = null, ?string $actionTaken = null): array
    {
        return [
            'os_number' => $osNumber,
            'machine_id' => $machineId,
            'type' => $type,
            'priority' => $priority,
            'description' => $description,
            'responsible' => $responsible,
            'status' => $status,
            'root_cause' => $rootCause,
            'failure_type' => $failureType,
            'action_taken' => $actionTaken,
            'created_at' => $createdAt,
            'completed_at' => $completedAt,
        ];
    }

    private function nextName(string $baseType): string
    {
        $this->typeCounters[$baseType] = ($this->typeCounters[$baseType] ?? 20) + 1;

        return $this->shortNames[$baseType] . ' ' . $this->typeCounters[$baseType];
    }

    private function tagFor(string $name, int $id): string
    {
        return Str::upper(Str::substr($name, 0, 3)) . '-' . $id;
    }

    private function riskLevelFor(float $fp): string
    {
        if ($fp > 0.70) return 'alto';
        if ($fp >= 0.40) return 'moderado';

        return 'baixo';
    }
}
