<?php

use App\Http\Controllers\Api\DashboardDataController;
use App\Http\Controllers\Api\MlDataController;
use App\Http\Controllers\ChatbotController;
use App\Http\Controllers\DashboardController;
use App\Http\Controllers\MachineLearningController;
use App\Http\Controllers\MaintenanceOrderController;
use Illuminate\Support\Facades\Route;

Route::redirect('/', '/dashboard');

Route::get('/dashboard', [DashboardController::class, 'index'])->name('dashboard');

Route::get('/machine-learning', [MachineLearningController::class, 'index'])->name('ml.index');

Route::get('/chamados', [MaintenanceOrderController::class, 'index'])->name('chamados.index');
Route::get('/chamados/novo', [MaintenanceOrderController::class, 'create'])->name('chamados.create');
Route::post('/chamados', [MaintenanceOrderController::class, 'store'])->name('chamados.store');
Route::get('/chamados/{chamado}', [MaintenanceOrderController::class, 'show'])->name('chamados.show');
Route::patch('/chamados/{chamado}/status', [MaintenanceOrderController::class, 'updateStatus'])->name('chamados.status');

Route::get('/chatbot', [ChatbotController::class, 'index'])->name('chatbot.index');

// API interna do próprio front-end (fetch). Fica em web.php (não em
// api.php) porque não precisa de token/stateless auth por enquanto.
Route::get('/api/dashboard-data', [DashboardDataController::class, 'index'])->name('api.dashboard-data');
Route::get('/api/ml-data', [MlDataController::class, 'index'])->name('api.ml-data');
Route::post('/api/chatbot', [ChatbotController::class, 'ask'])->name('api.chatbot.ask');
