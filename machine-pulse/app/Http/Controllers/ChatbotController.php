<?php

namespace App\Http\Controllers;

use App\Services\ChatbotClient;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\View\View;

class ChatbotController extends Controller
{
    public function index(): View
    {
        return view('chatbot');
    }

    public function ask(Request $request): JsonResponse
    {
        $data = $request->validate([
            'message' => ['required', 'string', 'max:500'],
            'history' => ['sometimes', 'array', 'max:20'],
            'history.*.role' => ['required_with:history', 'string', 'in:user,assistant'],
            'history.*.content' => ['required_with:history', 'string', 'max:1000'],
        ]);

        $result = ChatbotClient::ask($data['message'], $data['history'] ?? []);

        return response()->json($result, 200, [], JSON_UNESCAPED_UNICODE);
    }
}
