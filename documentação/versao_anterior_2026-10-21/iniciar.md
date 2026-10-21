# Como iniciar o projeto

Guia rápido para rodar o Maintenance AI do zero nesta máquina.

---

## Primeira vez

Abra uma janela **nova** do PowerShell. Isso é importante: janelas antigas
podem ter sobras de um ambiente virtual anterior, o que faz o Python
procurar a biblioteca padrão dentro da pasta do projeto e falhar com
`ModuleNotFoundError: No module named 'encodings'`.

### 1. Ir para a pasta e ver quais versões de Python existem

```powershell
cd C:\Users\douglas_nogueira\Desktop\reps\ML-Industrial\maintenance-ai
py -0
```

### 2. Criar o ambiente virtual

Se a lista mostrar 3.12 ou 3.13, prefira uma delas — o 3.14 é muito novo e
algumas bibliotecas ainda podem falhar na instalação:

```powershell
py -3.12 -m venv .venv
```

Se só houver o 3.14:

```powershell
python -m venv .venv
```

### 3. Ativar o ambiente

```powershell
.venv\Scripts\Activate.ps1
```

O prompt passa a começar com `(.venv)`.

> Se der erro de permissão de script, rode uma vez:
> `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`

### 4. Instalar as bibliotecas

Demora alguns minutos.

```powershell
pip install -r requirements.txt
```

### 5. Rodar o pipeline

```powershell
python main.py
```

Gera os dados, treina o modelo, calcula as previsões e os alertas e cria o
banco. No fim aparece `PIPELINE CONCLUÍDO COM SUCESSO`.

### 6. Abrir o painel

```powershell
streamlit run src/dashboard/app.py
```

Abre em http://localhost:8501. Para parar, `Ctrl+C` no terminal.

---

## Nas próximas vezes

O banco e o modelo já existem, então basta:

```powershell
cd C:\Users\douglas_nogueira\Desktop\reps\ML-Industrial\maintenance-ai
.venv\Scripts\Activate.ps1
streamlit run src/dashboard/app.py
```

---

## Comandos úteis

| Comando | O que faz |
|---|---|
| `python main.py` | Roda o pipeline completo |
| `python main.py --retrain` | Força um novo treino do modelo |
| `python main.py --skip-generate` | Não gera dados de teste (use com dados reais em `data\raw\manutencao.csv`) |
| `pytest` | Roda os testes automáticos |
| `deactivate` | Sai do ambiente virtual |

---

## Assistente com IA (opcional)

O assistente funciona offline por padrão. Para ligar o modo IA, a chave da
Groq precisa estar em `maintenance-ai\.streamlit\secrets.toml`:

```toml
GROQ_API_KEY = "gsk_..."
```

Esse arquivo está no `.gitignore` e não vai para o GitHub. A chave é criada
em https://console.groq.com/keys e aparece só uma vez, no momento da criação.

Com a chave no lugar, abra a página **Assistente** do painel e ligue
**Usar IA (Groq)**. Dá para escolher o modelo ao lado.

---

## Se der errado

| Mensagem | O que fazer |
|---|---|
| `ModuleNotFoundError: No module named 'encodings'` | Abra um terminal novo. Se persistir, apague `pyvenv.cfg`, `Lib` e `Scripts` soltos na pasta do projeto (restos de um `python -m venv .` sem o `.venv`) |
| `Fatal error in launcher: Unable to create process` | A pasta `.venv` foi copiada ou movida de outro lugar. Rode `deactivate`, apague com `Remove-Item -Recurse -Force .venv` e refaça o passo 2 |
| `Banco de dados não encontrado` no painel | O pipeline ainda não rodou. Rode `python main.py` |
| `InconsistentVersionWarning` do scikit-learn | O modelo foi salvo com outra versão da biblioteca. Rode `python main.py --retrain` |
| `streamlit` não é reconhecido | Use `python -m streamlit run src/dashboard/app.py` |
