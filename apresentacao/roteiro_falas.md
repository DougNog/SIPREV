# Roteiro de falas: apresentação do SIPREV

Divisão:
- **Douglas** apresenta o problema, a solução e como o modelo funciona (slides 1 a 6).
- **Arthur** mostra se funciona, o sistema e os próximos passos (slides 7 a 13).
- Os dois fecham juntos (slide 14).

Tempo estimado: cerca de 1 minuto por slide, uns 15 minutos no total. Os slides 9 e 11 são prints em tela cheia: deixe a turma olhar por 2 ou 3 segundos antes de começar a falar.

---

## Slide 1: Capa
**Douglas:**
Boa tarde. Eu sou o Douglas, e este é o Arthur. Nosso trabalho é o SIPREV, o Sistema Inteligente de Previsão de Falhas.
A ideia é usar Machine Learning sobre o histórico de manutenção para descobrir quais máquinas têm mais chance de quebrar, e em que ordem agir, antes da quebra.
Aqui do lado tem um exemplo do que o sistema entrega: o motor M-201 está com índice 88, na faixa Crítico, e a ação já vem escrita: intervenção imediata.

## Slide 2: O problema
**Douglas:**
Hoje, em muitas fábricas, a manutenção só age depois que a máquina quebra. Isso traz três problemas.
Primeiro, a parada é inesperada: a produção para sem aviso e a equipe trabalha com o material disponível no momento.
Segundo, a manutenção corretiva sai cara: reparo urgente, peça comprada às pressas e máquina parada.
Terceiro, a prioridade é no feeling: sem um critério único, cada pessoa decide do seu jeito o que olhar primeiro.
Então a pergunta do nosso projeto foi: dá para usar o histórico de manutenção para saber quem vai falhar antes da falha?

## Slide 3: A solução
**Douglas:**
O SIPREV entrega seis coisas, todas ligadas à mesma fila de prioridade.
A principal é o **índice de risco**: uma nota de 0 a 100 que diz o quanto cada máquina está perto de dar problema.
Funciona parecido com um check-up médico. O médico olha alguns sinais, como pressão, idade e histórico de doenças, e diz se você precisa voltar logo ou não.
Aqui é igual. O sistema olha cinco sinais da máquina: se ela está vibrando mais que o normal, se está mais quente que o normal, quanto tempo já trabalhou, há quanto tempo está sem manutenção e quantas vezes já quebrou.
Depois ele procura no histórico máquinas que estavam numa situação parecida e vê quantas delas quebraram. Se quase todas quebraram, a nota é alta. Se quase nenhuma quebrou, a nota é baixa.
Quanto maior a nota, mais cedo a equipe deve olhar. E o sistema também diz o porquê: por exemplo, "vibração alta e muitas falhas no histórico".
As outras entregas são:
- uma prioridade única, que soma o risco com a criticidade da máquina;
- um plano com prazos: Crítico é imediato, Alto risco 7 dias, Atenção 21 e Normal 60;
- indicadores de manutenção, como MTBF, MTTR, disponibilidade e custos;
- um painel web com 7 telas e filtros;
- e um assistente que responde em português, sem inventar números.

## Slide 4: Como funciona
**Douglas:**
Este é o caminho que os dados fazem dentro do sistema, em seis etapas, da esquerda para a direita. Funciona como uma linha de produção: entra o histórico de um lado e sai a decisão do outro.

**1. Histórico.** É a matéria-prima. Uma planilha com cada registro de manutenção: qual máquina, em que dia, as leituras dos sensores (temperatura, vibração, corrente e pressão), quanto tempo ficou parada, quanto custou e se falhou ou não.

**2. Limpeza.** Antes de usar, a gente confere se os dados estão certos. Tira os registros repetidos e os que têm informação importante faltando, data inválida ou valor impossível, como uma pressão negativa. E tudo o que sai fica anotado num relatório, para ninguém perder dado sem saber. É como lavar os ingredientes antes de cozinhar: dado sujo gera resultado errado.

**3. Variáveis.** Aqui a gente prepara os sinais que o modelo vai olhar: a vibração e a temperatura comparadas com o normal daquele tipo de máquina, as horas de trabalho, os dias sem manutenção e as falhas anteriores. A regra é usar só o que se sabe antes da falha. O custo do reparo, por exemplo, só existe depois que a máquina quebrou. Se o modelo usasse isso, seria como "colar" a resposta da prova.

**4. Modelo de ML.** É o cérebro do sistema. Testamos três modelos, o baseline, a Random Forest e o XGBoost, e ficamos com o que acertou mais. Vamos explicar cada um no próximo slide.

**5. Risco.** O modelo devolve, para cada máquina, a nota de 0 a 100, o motivo da nota, a posição na fila de prioridade e, se a nota passar de 60, um alerta.

**6. Entrega.** Tudo é guardado num banco de dados, e de lá vai para onde as pessoas usam: o painel web, o assistente e o Power BI.

E embaixo estão os cuidados para o modelo não se enganar: ele aprende com os dados antigos e é testado com os mais recentes, como se a gente voltasse no tempo e conferisse se ele teria acertado o que aconteceu depois. Ele não usa nenhuma informação do futuro e só é aceito se for melhor que um palpite.

## Slide 5: Modelos de Machine Learning
**Douglas:**
Testamos três modelos, e a regra era uma só: vencer o chute.

O **baseline** é o chute. Ele nem olha a máquina. Sabe só que, no histórico, mais ou menos 1 em cada 7 registros teve falha, e sai chutando "vai falhar" nessa mesma proporção. É como um aluno que responde a prova sem ler as perguntas. Ele serve de régua: se um modelo não ganhar dele, não aprendeu nada. O chute acertou só 8 de cada 100 falhas.

A **Random Forest** funciona como ouvir a opinião de 300 técnicos. Cada técnico olha a máquina e faz suas perguntas: "está vibrando muito?", "já quebrou muitas vezes?", "está há muito tempo sem manutenção?". Cada um aprendeu com uma parte diferente do histórico, então cada um pensa um pouco diferente. No fim, eles votam, e a opinião da maioria vira a nota. Um técnico sozinho pode errar, mas 300 juntos erram bem menos. Ela acertou 83 de cada 100 falhas.

O **XGBoost** funciona como uma correção em fila. O primeiro técnico dá a opinião. O segundo olha só onde o primeiro errou e tenta corrigir. O terceiro corrige o que ainda ficou errado, e assim por diante. É como um texto revisado por várias pessoas, uma depois da outra. Ele acertou 58 de cada 100 falhas.

Para escolher, primeiro eliminamos quem fosse pior que o chute. Os dois passaram. Depois ficamos com o que melhor separou as máquinas que quebram das que não quebram, e em caso de empate, com o mais simples. A Random Forest ganhou e é a que o sistema usa.

**Resumo para memorizar:**

| Modelo | Imagem | Acertou |
|---|---|---|
| Baseline | aluno que chuta sem ler a prova | 8 de 100 |
| Random Forest | 300 técnicos votando juntos | **83 de 100** |
| XGBoost | revisão em fila, um corrige o outro | 58 de 100 |

*Se a banca perguntar por que o XGBoost, que costuma ser forte, perdeu aqui:*
"Corrigindo erro atrás de erro, ele acaba se ajustando demais aos dados de treino. Com dados que variam muito, como os nossos, a votação de várias árvores independentes generaliza melhor."

## Slide 6: Como ler o índice de risco
**Douglas:**
O modelo lê os sensores e o histórico de cada máquina e dá uma nota de 0 a 100. Quanto maior a nota, mais cedo a equipe deve olhar.
A nota cai em uma de quatro faixas:
- Normal, até 29: revisar em 60 dias;
- Atenção, de 30 a 59: em 21 dias;
- Alto risco, de 60 a 79: em 7 dias;
- Crítico, de 80 para cima: intervenção imediata.
Um exemplo: o motor M-201 tem nota 88, então está em Crítico. O motivo: vibração e temperatura acima do normal dos motores e 111 falhas no histórico.
E a fila final soma a criticidade da máquina. O AG-401 tem nota 90, maior que a do M-201. Só que o M-201 tem criticidade alta, que soma 30, e o AG-401 média, que soma 15. Resultado: 118 contra 105, e o M-201 vem primeiro.

*(Douglas passa a palavra: "Agora o Arthur vai mostrar se esse índice funciona de verdade.")*

## Slide 7: O índice funciona?
**Arthur:**
Para saber se o índice funciona, testamos com dados que o modelo nunca viu.
O gráfico mostra quantas máquinas de cada faixa realmente falharam. A taxa de falha sobe a cada faixa: quem estava em Crítico falhou cerca de **10 vezes mais** que quem estava em Normal. Ou seja, o índice separa bem quem precisa de atenção.
Um cuidado importante: o índice não é uma porcentagem. Nota 80 não quer dizer 80% de chance de falhar. Ele serve para ordenar quem olhar primeiro.

## Slide 8: Resultados no teste
**Arthur:**
Aqui está o resultado no teste, com os 1.400 registros mais recentes.
A Random Forest antecipou **83% das falhas**. O palpite antecipou só 8%. Então o modelo vence o baseline com folga, cerca de 10 vezes mais.
Na tabela dá para ver as falhas que passaram sem aviso: o palpite deixou passar 186, a Random Forest só 34.
O ROC-AUC, que mede o quanto o modelo separa quem falha de quem não falha, ficou em 0,71. O máximo possível nessa base é 0,72, então o modelo está perto do teto.
O ponto fraco são os alarmes falsos: de cada 5 alertas, mais ou menos 1 vira falha de verdade. Para a manutenção, esse custo compensa: é melhor checar uma máquina a mais do que deixar uma quebrar.

## Slide 9: Tela Visão geral (print em tela cheia)
**Arthur:**
*(Pausa de 2 ou 3 segundos para a turma olhar.)*
Esta é a tela principal do sistema, como ela aparece de verdade.
No topo ficam os indicadores da fábrica. Dois deles são importantes:
- o **MTBF**, o tempo médio entre uma falha e outra. Quanto maior, melhor. Por exemplo: uma máquina que roda 1.000 horas e falha 4 vezes tem MTBF de 250 horas. Na planta toda está em 519 horas;
- o **MTTR**, o tempo médio para consertar. Quanto menor, melhor. Por exemplo: 20 horas paradas em 4 falhas dão um MTTR de 5 horas. Na planta está em 9,2 horas.
Para comparar: o M-201 falha a cada 233 horas, mais ou menos a cada 10 dias, e fica 11,6 horas parado. Já o V-502 roda 3.192 horas entre falhas e volta em 3,8 horas.
Logo abaixo aparece "Onde agir primeiro", com o M-201 em primeiro lugar.

## Slide 10: Painel explicado
**Arthur:**
Resumindo o que essa tela mostra, em quatro pontos:
1. os cinco indicadores da fábrica no topo: MTBF, MTTR, disponibilidade, paradas e custos;
2. os três equipamentos que precisam de atenção primeiro;
3. o quadro da fábrica, com cada máquina na sua área e com a cor do seu status;
4. a cor só aparece para indicar status, e o nome do status vem sempre escrito ao lado, para ninguém depender só da cor.
Em poucos segundos dá para saber como está a planta e por onde começar.

## Slide 11: Tela do Assistente (print em tela cheia)
**Arthur:**
*(Pausa de 2 ou 3 segundos.)*
Esta é a tela do assistente, como ela é. A pessoa escreve uma pergunta em português e recebe a resposta, às vezes com gráfico e tabela.
Tem perguntas prontas para começar e um botão para baixar um relatório.

## Slide 12: Assistente
**Arthur:**
O assistente funciona de dois jeitos.
No **modo local**, que é o padrão, ele roda sem internet, sem custo, e os dados não saem do computador.
No **modo IA**, com a Groq, ele entende perguntas mais livres. Se a IA falhar, ele volta sozinho para o modo local.
Dá para perguntar, por exemplo: "Qual o risco do M-201 e por quê?", "Compare P-101 e P-102" ou "Monte o plano de manutenção".
O mais importante: nos dois modos, **nenhum número é inventado**. Toda resposta vem dos dados do sistema.

## Slide 13: Limitações e próximos passos
**Arthur:**
Precisamos ser honestos sobre as limitações.
A primeira: usamos **dados sintéticos**, ou seja, dados gerados para o projeto. Os números mostram que o sistema funciona de ponta a ponta, mas não o desempenho em uma fábrica real. Com dados reais, tudo é recalculado.
A segunda: os alarmes falsos. Cerca de 4 em cada 5 alertas ainda não viram falha.
Os próximos passos são:
1. usar dados reais do SAP PM e treinar o modelo de novo;
2. diminuir os alarmes falsos, ajustando o ponto de corte pelo custo real de cada erro;
3. explicar cada alerta, máquina por máquina;
4. preparar o sistema para uso na fábrica, com login, PostgreSQL e Power BI conectado;
5. prever o risco para 7, 15 e 30 dias.

*(Arthur devolve: "Para fechar, volto com o Douglas.")*

## Slide 14: Encerramento
**Douglas:**
Para fechar: o SIPREV usa o histórico de manutenção para prever a falha e planejar a manutenção. No fim, responde uma pergunta simples: **qual máquina olhar primeiro, e até quando**.

**Arthur:**
Com um risco que dá para explicar, uma fila única de prioridade, indicadores confiáveis e um assistente que responde com dados reais.

**Douglas e Arthur:**
Obrigado! Ficamos à disposição para perguntas.
