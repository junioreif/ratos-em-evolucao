# Exemplos de gráficos e como analisar

Os gráficos abaixo usam **dados reais de uma execução no U curto**, com 100 ratos, 30 gerações e três tentativas por indivíduo. A cada geração, o campeão também fez dez testes com novas sementes. O padrão atual do jogo de treino é o U longo; não misture os resultados dos dois mapas.

Os [dados usados nestes gráficos](https://github.com/junioreif/ratos-em-evolucao/blob/main/docs/examples/u-curto-graficos.json) estão disponíveis para consulta. São exemplos de uma única execução, não uma estimativa de desempenho médio entre vários treinos.

## 1. Pontuação e sucesso contam histórias diferentes

![Pontuação da população e sucesso no treinamento e em novos testes ao longo de 30 gerações](https://raw.githubusercontent.com/junioreif/ratos-em-evolucao/main/docs/images/graficos-pontuacao-sucesso.png)

**À esquerda:** o eixo horizontal conta gerações; o vertical mostra pontos. Compare a melhor média individual com a média da população. Se apenas a melhor curva sobe, isso não significa que a população inteira resolveu o problema. Explorar casas também rende pontos, mesmo sem vitória.

**À direita:** o eixo vertical mostra porcentagens de partidas vencidas. As três curvas têm denominadores diferentes:

| Medida na geração 30 | Resultado | Como interpretar |
|---|---|---|
| Campeão no treino | 3 de 3 vitórias (100%) | Venceu todas as tentativas usadas para sua avaliação de treino |
| População no treino | 8 de 300 vitórias (2,7%) | A maior parte das partidas ainda terminou sem sucesso |
| Campeão em novos testes | 4 de 10 vitórias (40%) | A solução ainda não foi consistente com novas sementes |

O campeão pode ser diferente a cada geração. Uma curva de campeões não acompanha obrigatoriamente a mesma rede durante todo o treinamento. Oscilações também podem refletir amostras pequenas: cada vitória entre dez testes altera a taxa em dez pontos percentuais.

**Conclusão deste exemplo:** houve uma rede capaz de vencer as três tentativas de treino, mas isso não bastou para garantir consistência. Na geração 30, a sequência de aprovação era zero. O critério de dez vitórias em três gerações consecutivas não foi atingido nessa execução.

## 2. Comparar ratos e entender a energia

![Top 5 por pontuação na geração 30 e energia do campeão em suas três tentativas](https://raw.githubusercontent.com/junioreif/ratos-em-evolucao/main/docs/images/graficos-top5-energia.png)

**À esquerda:** cada barra é um indivíduo diferente da geração 30. O rótulo mostra posição no ranking e ID do rato. Alturas próximas indicam fitness parecida, não caminhos idênticos. Para comparar gerações, confira os IDs: o terceiro colocado de hoje pode não ser o terceiro de amanhã.

**À direita:** cada curva é uma tentativa do mesmo campeão. O eixo horizontal conta ações, não gerações nem segundos reais. Movimentos e colisões gastam energia; fungadas causam um gasto maior e são marcadas por triângulos quando presentes. Coletar queijo restaura a energia para 100. A regeneração pode suavizar algumas quedas. Curvas iguais podem ficar sobrepostas.

Um pico de energia não significa que o rato aprendeu naquele instante: confira se ele coletou queijo. Uma tentativa que acaba cedo por fome também não é uma solução eficiente. Compare o número de ações apenas entre partidas bem-sucedidas.

## 3. Um jeito simples de analisar qualquer treino

1. **Confira o cenário:** mapa, quantidade de queijos, regras, pesos da pontuação e número de avaliações.
2. **Procure vitórias:** aumento de fitness sozinho pode representar apenas exploração.
3. **Teste consistência:** use novas sementes com a rede congelada. No modo argmax, sementes diferentes podem não mudar a trajetória.
4. **Avalie eficiência:** compare ações, colisões e fungadas nas vitórias. O mínimo no U curto é seis movimentos; no U longo, vinte.
5. **Teste outro mapa:** sucesso no mesmo cenário não demonstra generalização.

Não compare pontos brutos entre treinos com pesos diferentes. Para uma conclusão mais sólida, repita o treino com várias sementes e observe a variação dos resultados.

## Como abrir seus próprios gráficos

No painel de treinamento ou de replay, clique em **Gráficos**. Selecione a execução e a métrica. Use **População**, **Top 3** ou **Top 5** para escolher o grupo; para dados individuais, confira a geração e a tentativa selecionadas.

O notebook `analisar_treino.ipynb` permite investigar os resultados com Python. Veja também [as definições das métricas e a avaliação da rede congelada](https://github.com/junioreif/ratos-em-evolucao/wiki/Resultados).
