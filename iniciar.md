# Como iniciar o projeto

Guia rápido para rodar o SIPREV do zero nesta máquina.

---

## Jeito mais fácil

Dê dois cliques em **`iniciar.bat`**, nesta pasta. Ele instala o Python (se
faltar), cria o `.venv`, instala as bibliotecas, roda o pipeline, pede a chave
da Groq uma vez por computador e abre o painel em http://localhost:8501.

O passo a passo abaixo é o mesmo processo feito à mão.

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

### 7. Rodar os testes (opcional)

```powershell
python -m pytest
```

Devem passar os 113 testes. Use `python -m pytest`, e não só `pytest`: assim
o teste roda com o Python do `.venv`, e não com outro Python instalado na
máquina (como o do Anaconda).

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
| `python -m pytest` | Roda os testes automáticos (com o `.venv` ativado) |
| `streamlit version` | Mostra a versão do Streamlit (o painel precisa da 1.49 ou mais nova) |
| `deactivate` | Sai do ambiente virtual |

---

## Assistente com IA (opcional)

O assistente funciona offline por padrão. Para ligar o modo IA, o jeito mais
simples é deixar o `iniciar.bat` pedir a chave da Groq: ele pede uma vez por
computador e a salva no Windows (variável `GROQ_API_KEY`). Também dá para
salvar à mão:

```powershell
setx GROQ_API_KEY "gsk_..."
```

Outra opção é o arquivo `maintenance-ai\.streamlit\secrets.toml`: tire o `#`
da linha `GROQ_API_KEY` e cole a chave. Não deixe a linha ativa com aspas
vazias, porque isso desliga a IA. Esse arquivo está no `.gitignore` e não vai
para o GitHub. A chave é criada
em https://console.groq.com/keys e aparece só uma vez, no momento da criação.

Com a chave no lugar, abra a página **Assistente** do painel. A IA já vem
ligada; o selo no topo mostra "IA ativa · openai/gpt-oss-120b". O botão
**Configurações** liga ou desliga a IA e escolhe o modelo:

| Modelo | Quando usar |
|---|---|
| `openai/gpt-oss-120b` (padrão) | Respostas mais elaboradas |
| `openai/gpt-oss-20b` | Mais rápido, para perguntas simples |

Se o selo mostrar "Modo local", veja o aviso que aparece no terminal.

---

## Se der errado

| Mensagem | O que fazer |
|---|---|
| `ModuleNotFoundError: No module named 'encodings'` | Abra um terminal novo. Se persistir, apague `pyvenv.cfg`, `Lib` e `Scripts` soltos na pasta do projeto (restos de um `python -m venv .` sem o `.venv`) |
| `Fatal error in launcher: Unable to create process` | A pasta `.venv` foi copiada ou movida de outro lugar. Rode `deactivate`, apague com `Remove-Item -Recurse -Force .venv` e refaça o passo 2 |
| `Banco de dados não encontrado` no painel | O pipeline ainda não rodou. Rode `python main.py` |
| `InconsistentVersionWarning` do scikit-learn | O comando rodou fora do `.venv` (por exemplo, no Python do Anaconda). Ative o ambiente e use `python -m pytest`. Se continuar, rode `python main.py --retrain` |
| `"theme.xxx" is not a valid config option` | O Streamlit instalado é antigo. Rode `pip install -U streamlit` |
| `model_not_found` ao usar o assistente com IA | A Groq desligou o modelo escolhido. O assistente tenta o próximo da lista sozinho; se continuar, escolha outro modelo em **Configurações** |
| `streamlit` não é reconhecido | Use `python -m streamlit run src/dashboard/app.py` |
