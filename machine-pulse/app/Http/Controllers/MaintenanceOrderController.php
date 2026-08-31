<?php

namespace App\Http\Controllers;

use App\Models\Machine;
use App\Models\MaintenanceOrder;
use Illuminate\Http\RedirectResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;
use Illuminate\Validation\Rule;
use Illuminate\View\View;

class MaintenanceOrderController extends Controller
{
    private const TYPES = ['Corretiva', 'Preventiva', 'Inspeção ML'];

    private const PRIORITIES = ['Crítica', 'Alta', 'Média', 'Baixa'];

    private const STATUSES = ['Aberto', 'Planejado', 'Em execução', 'Aguardando', 'Concluído'];

    public function index(Request $request): View
    {
        $query = MaintenanceOrder::with('machine')->orderByDesc('created_at');

        foreach (['status', 'type', 'priority', 'machine_id'] as $filter) {
            if ($request->filled($filter)) {
                $query->where($filter, $request->string($filter));
            }
        }

        $orders = $query->paginate(15)->withQueryString();

        $counts = MaintenanceOrder::select('status', DB::raw('count(*) as total'))
            ->groupBy('status')
            ->pluck('total', 'status');

        return view('chamados.index', [
            'orders' => $orders,
            'machines' => Machine::orderBy('name')->get(),
            'counts' => $counts,
            'types' => self::TYPES,
            'priorities' => self::PRIORITIES,
            'statuses' => self::STATUSES,
            'filters' => $request->only(['status', 'type', 'priority', 'machine_id']),
        ]);
    }

    public function create(): View
    {
        return view('chamados.create', [
            'machines' => Machine::orderBy('name')->get(),
            'types' => self::TYPES,
            'priorities' => self::PRIORITIES,
        ]);
    }

    public function store(Request $request): RedirectResponse
    {
        $data = $request->validate([
            'machine_id' => ['required', 'exists:machines,id'],
            'type' => ['required', Rule::in(self::TYPES)],
            'priority' => ['required', Rule::in(self::PRIORITIES)],
            'description' => ['nullable', 'string', 'max:2000'],
            'responsible' => ['nullable', 'string', 'max:100'],
        ]);

        $data['os_number'] = $this->nextOsNumber();
        $data['status'] = 'Aberto';

        $order = MaintenanceOrder::create($data);

        return redirect()->route('chamados.show', $order)
            ->with('success', "Chamado #{$order->os_number} aberto com sucesso.");
    }

    public function show(MaintenanceOrder $chamado): View
    {
        $chamado->load('machine');

        return view('chamados.show', [
            'order' => $chamado,
            'statuses' => self::STATUSES,
        ]);
    }

    public function updateStatus(Request $request, MaintenanceOrder $chamado): RedirectResponse
    {
        $data = $request->validate([
            'status' => ['required', Rule::in(self::STATUSES)],
            'root_cause' => ['nullable', 'string', 'max:255'],
            'failure_type' => ['nullable', 'string', 'max:100'],
            'action_taken' => ['nullable', 'string', 'max:2000'],
        ]);

        $data['completed_at'] = $data['status'] === 'Concluído' ? now() : null;

        $chamado->update($data);

        return redirect()->route('chamados.show', $chamado)
            ->with('success', "Chamado #{$chamado->os_number} atualizado para \"{$chamado->status}\".");
    }

    private function nextOsNumber(): string
    {
        $max = (int) MaintenanceOrder::query()->pluck('os_number')->map(fn ($v) => (int) $v)->max();

        return (string) ($max + 1);
    }
}
