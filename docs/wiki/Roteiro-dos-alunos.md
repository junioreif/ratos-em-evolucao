# Roteiro do workshop — 3 horas

## Objetivos

Ao final, cada dupla deve conseguir editar um mapa, explicar ação/tentativa/geração, executar um treino e avaliar seu resultado sem confundir pontuação com sucesso ou generalização.

Pré-requisito operacional: ambiente instalado antes da aula. O professor deve preparar replays de tentativas bem-sucedidas e malsucedidas; não depender de um treino convergir durante o encontro. Se ainda não houver campeão vencedor, use o fracasso como dado e uma trajetória humana como referência, identificando sua origem.

| Tempo | Atividade | Entrega observável |
|---|---|---|
| 0–15 min | Motivação: como decidir com visão limitada e energia finita? Jogar uma rodada | Hipótese sobre uma boa estratégia |
| 15–40 min | Abrir `editar_jogo.ipynb`; entender lista de linhas, dicionário de configuração e `Maze.step` | Mapa válido e uma alteração explicada |
| 40–60 min | Comparar U curto e mapa modificado; registrar movimentos, colisões e fungadas | Referência humana e previsão sobre dificuldade |
| 60–75 min | Explicar rede, população, fitness e geração; observar primeiras decisões | Distinguir os três conceitos com exemplos |
| 75–85 min | Intervalo | — |
| 85–115 min | Executar treino curto; pausar, selecionar ratos, inspecionar rede e replay | Uma decisão comentada e identificação da execução |
| 115–140 min | Abrir gráficos e comparar top 3/5; decompor pontuação | Explicação de um resultado sem usar apenas fitness |
| 140–165 min | Experimento em duplas alterando uma variável; usar headless ou dados preparados | Hipótese, controle, resultado e limitação |
| 165–180 min | Teste com novas sementes/mapa; apresentações rápidas | Conclusão: o que a evidência permite afirmar? |

## Exercício 1 — construir o ambiente

Crie um mapa retangular com um R e um Q acessível. Antes de jogar, conte o menor caminho. Abra um atalho e preveja seu efeito. Teste uma colisão com `Maze.step` e verifique energia e número de ações.

**Trilha básica:** editar apenas o mapa e uma opção por vez. **Desafio:** escrever uma função que percorra uma lista de ações e conte colisões.

## Exercício 2 — do humano ao controlador

Observe uma situação em que o queijo está escondido. Quais informações estão disponíveis ao rato? O professor enxergar o mapa completo significa que a rede também enxerga? Pause o treino, abra a rede e avance uma ação para conferir.

Explique para a dupla: “uma ação é..., uma tentativa é..., uma geração é...”. Calcule quantas partidas cabem em cinco gerações com 100 indivíduos e três tentativas em um mapa. Resposta para discussão: 1.500 partidas de treino, sem contar os testes extras.

## Exercício 3 — medir aprendizagem

Abra duas gerações no replay. Compare sucesso, ações, colisões e fungadas. Abra os gráficos da população e top 3/5. Verifique se os IDs são os mesmos antes de atribuir uma mudança a um indivíduo.

Uma curva de fitness crescente prova que o rato aprendeu a encontrar queijo? Procure um caso de pontuação por exploração sem vitória. No notebook de análise, decomponha a pontuação.

## Exercício 4 — um experimento controlado

Escolha somente uma variável: temperatura, bônus de exploração ou mapa. Mantenha as demais fixas e use orçamento comparável. Cada comando inicia treino novo; a atividade não faz continuação de uma população.

**Trilha básica:** comparar replays e resultados já preparados. **Trilha intermediária:** repetir duas condições com a mesma semente. **Desafio:** repetir com sementes 42, 43 e 44, manter mapas finais reservados e discutir variabilidade.

Registre: hipótese; configuração; semente; gerações concluídas; número de partidas; sucesso; ações médias nas vitórias; limite da conclusão. Não compare pontuação bruta se alterou os pesos da função objetivo.

## Fechamento

Escolha uma rede congelada e avalie em sementes novas. Depois teste em outro mapa. Relate separadamente desempenho no treino, consistência no mesmo mapa e generalização. “Ainda não resolveu” também é um resultado válido, desde que acompanhado das condições do experimento.
