# Roteiro de falas: apresentação do SIPREV

Divisão: **Douglas** abre e explica o problema, a solução e como o modelo funciona (slides 1 a 6). **Arthur** mostra os resultados, o sistema e os próximos passos (slides 7 a 13). Os dois fecham juntos (slide 14).

Tempo estimado: cerca de 1 minuto por slide, uns 15 minutos no total.

---

## Slide 1: Capa
**Douglas:**
Boa tarde. Eu sou o Douglas, e este é o Arthur. Nosso trabalho é o SIPREV, o Sistema Inteligente de Previsão de Falhas.
A ideia é simples: usar o histórico de manutenção para descobrir quais máquinas têm mais chance de quebrar e cuidar delas antes que isso aconteça.
Aqui do lado tem um exemplo: o motor M-201 está com índice 88, que é crítico, e o sistema já diz o que fazer: intervenção imediata.

## Slide 2: O problema
**Douglas:**
Hoje, em muitas fábricas, a manutenção só age depois que a máquina quebra. Isso traz três problemas.
Primeiro, a parada é inesperada: a produção para sem aviso.
Segundo, o conserto de urgência sai caro: peça comprada às pressas e máquina parada.
Terceiro, não existe um critério único para decidir o que olhar primeiro. Cada pessoa decide do seu jeito.
Então a nossa pergunta foi: dá para usar o histórico para saber quem vai falhar antes da falha?

## Slide 3: A solução
**Douglas:**
O SIPREV entrega seis coisas:
- um índice de risco de 0 a 100 para cada equipamento, explicando o motivo;
- uma fila única de prioridade, a mesma em todo o sistema;
- um plano com prazos para cada nível de risco;
- indicadores de manutenção, como MTBF e MTTR;
- um painel web para acompanhar tudo;
- e um assistente que responde perguntas em português.

## Slide 4: Como funciona
**Douglas:**
Este é o caminho dos dados, da esquerda para a direita.
Começa no histórico de manutenção. Depois fazemos a limpeza: tiramos registros repetidos, valores vazios e valores impossíveis.
Em seguida montamos as variáveis, usando só o que se sabe antes da falha. Isso é importante: não vale usar uma informação que só aparece depois que a máquina quebrou.
Aí entra o modelo de Machine Learning, que gera o índice de risco. No fim, tudo vai para o painel, para o assistente e para o Power BI.

## Slide 5: Modelos de Machine Learning
**Douglas:**
Testamos três modelos.
O primeiro é o **baseline**, que é só um palpite: ele nem olha os sensores e "chuta" falha na mesma proporção do histórico. Ele é a régua mínima.
O segundo é a **Random Forest**: várias árvores de decisão, cada uma fazendo perguntas como "a vibração está acima do normal?". No fim, elas votam.
O terceiro é o **XGBoost**, que também usa árvores, só que uma depois da outra: cada árvore nova corrige os erros da anterior.
A regra é: **o modelo precisa vencer o baseline**. Se ele não acerta mais que um palpite, não serve. A Random Forest venceu, com 83% das falhas detectadas, e é a que usamos.

## Slide 6: Como ler o índice de risco
**Douglas:**
O modelo dá uma nota de 0 a 100 para cada máquina. Quanto maior a nota, mais cedo a equipe deve olhar.
A nota cai em uma de quatro faixas:
- Normal, até 29: revisar em 60 dias;
- Atenção, de 30 a 59: revisar em 21 dias;
- Alto risco, de 60 a 79: revisar em 7 dias;
- Crítico, de 80 para cima: intervenção imediata.
Um exemplo: o motor M-201 tem nota 88, então está em Crítico. O motivo: vibração e temperatura acima do normal e muitas falhas no histórico.
E a fila final também considera a importância da máquina. O AG-401 tem nota 90, maior que a do M-201, mas o M-201 é mais crítico para a fábrica, então ele vem primeiro.

*(Douglas passa a palavra: "Agora o Arthur vai mostrar se esse índice funciona.")*

## Slide 7: O índice funciona?
**Arthur:**
Para saber se o índice funciona, testamos com dados que o modelo nunca viu.
O gráfico mostra quantas máquinas de cada faixa realmente falharam. Na faixa Normal, menos de 3%. Na faixa Crítico, quase 27%.
Ou seja, quem está em Crítico falhou cerca de **10 vezes mais** que quem está em Normal. O índice está separando bem quem precisa de atenção.
Um cuidado: o índice não é uma porcentagem. Nota 80 não quer dizer 80% de chance de falhar. Ele serve para ordenar quem olhar primeiro.

## Slide 8: Resultados no teste
**Arthur:**
Aqui está a comparação dos três modelos.
A Random Forest detectou **83% das falhas**. O baseline, que é o palpite, detectou só 8%. Então o modelo vence o baseline com folga.
Na tabela dá para ver também as falhas que passaram sem aviso: o baseline deixou passar 186, a Random Forest só 34.
O ponto fraco são os alarmes falsos: de cada 5 alertas, mais ou menos 1 vira falha de verdade. Para a manutenção, esse custo compensa: é melhor checar uma máquina a mais do que deixar uma quebrar.

## Slide 9: Tela Visão geral (print em tela cheia)
**Arthur:**
Esta é a tela principal do sistema, como ela aparece de verdade.
No topo ficam os indicadores da fábrica. Dois deles são importantes:
- o **MTBF**, o tempo médio entre uma falha e outra. Aqui está em 519 horas. Quanto maior, melhor, porque a máquina quebra menos. Por exemplo: se uma máquina roda 1.000 horas e falha 4 vezes, o MTBF é de 250 horas;
- o **MTTR**, o tempo médio para consertar. Aqui está em 9,2 horas. Quanto menor, melhor, porque a máquina volta mais rápido. Por exemplo: 20 horas paradas em 4 falhas dão um MTTR de 5 horas.
Logo abaixo aparece "Onde agir primeiro", com o M-201 em primeiro lugar.

## Slide 10: Painel explicado
**Arthur:**
Resumindo o que a tela mostra, em quatro pontos:
1. os cinco indicadores da fábrica no topo;
2. os três equipamentos que precisam de atenção primeiro;
3. o quadro da fábrica, com cada máquina na sua área e com a cor do seu status;
4. a cor só aparece para indicar status, e o nome do status vem sempre escrito ao lado, para ninguém depender só da cor.

## Slide 11: Tela do Assistente (print em tela cheia)
**Arthur:**
Esta é a tela do assistente. A pessoa escreve uma pergunta em português, como "qual o risco do M-201 e por quê?", e recebe a resposta.
Tem perguntas prontas para começar e um botão para baixar um relatório da conversa.

## Slide 12: Assistente
**Arthur:**
O assistente funciona de dois jeitos.
No **modo local**, que é o padrão, ele roda sem internet, sem custo, e os dados não saem do computador.
No **modo IA**, ele entende perguntas mais livres. Se a IA falhar, ele volta sozinho para o modo local.
O mais importante: nos dois modos, **nenhum número é inventado**. Toda resposta vem dos dados do sistema.

## Slide 13: Limitações e próximos passos
**Arthur:**
Precisamos ser honestos sobre uma limitação: usamos **dados sintéticos**, ou seja, dados gerados para o projeto. Os números mostram que o sistema funciona de ponta a ponta, mas não o desempenho em uma fábrica real.
Os próximos passos são:
1. usar dados reais do SAP PM e treinar o modelo de novo;
2. diminuir os alarmes falsos;
3. explicar cada alerta, máquina por máquina;
4. preparar o sistema para uso na fábrica, com login e banco de dados;
5. prever o risco para 7, 15 e 30 dias.

## Slide 14: Encerramento
**Douglas:**
Para fechar: o SIPREV transforma o histórico de manutenção em uma decisão simples: **qual máquina olhar primeiro, e até quando**.

**Arthur:**
Com um risco que dá para explicar, uma fila única de prioridade, indicadores confiáveis e um assistente que responde com dados reais.

**Douglas e Arthur:**
Obrigado! Ficamos à disposição para perguntas.
