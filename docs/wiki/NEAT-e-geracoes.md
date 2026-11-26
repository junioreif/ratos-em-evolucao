# O que o NEAT está aprendendo?

> Não ensinamos o caminho ao rato. Criamos vários ratos com cérebros diferentes, observamos os resultados e usamos essa avaliação para produzir a próxima geração.

O cérebro é uma rede neural: ela transforma percepção e estado do rato em valores para escolher ações. No início, suas conexões não foram ajustadas para encontrar queijo. O NEAT modifica os pesos das conexões, os parâmetros dos neurônios e a estrutura da rede ao longo das gerações.

Uma rede pode passar a favorecer uma mudança de direção ao encontrar uma parede. Isso pode surgir porque essa forma de decidir recebe pontuação melhor. O algoritmo não recebe uma lista de movimentos corretos.

## Uma geração, passo a passo

1. A população tem 100 indivíduos, cada um com sua rede.
2. Cada indivíduo faz três tentativas no mapa, com as mesmas sementes usadas pelos demais.
3. Sua fitness é a média das pontuações dessas tentativas.
4. O NEAT favorece a reprodução de indivíduos mais bem avaliados e mantém grupos de redes semelhantes, chamados espécies, para preservar diversidade.
5. Reprodução e mutações produzem a população seguinte.

Uma geração é uma rodada de avaliação da população, não um movimento e nem uma partida. Com um mapa, 100 indivíduos e três tentativas, são 300 partidas avaliadas por geração; 30 gerações completas somam 9.000 partidas de treino. Os testes adicionais do campeão são separados. No modo conjunto, multiplique também pelo número de mapas.

Durante uma tentativa, os parâmetros da rede não mudam. O rato não aprende por backpropagation durante o jogo. A aprendizagem evolutiva acontece entre gerações. Mais gerações aumentam as oportunidades de encontrar boas soluções, mas não garantem melhoria monotônica ou sucesso.

## O que evolui e o que permanece fixo?

Evoluem pesos, vieses, conexões e neurônios conforme as probabilidades de mutação. Permanecem definidos por nós: sensores, ações disponíveis, regras do ambiente e função de pontuação.

A rede atual é feedforward, sem memória recorrente. Ela não recebe coordenadas absolutas nem o mapa inteiro. Recebe a percepção relativa, energia, efeito da fungada e orientação. A memória temporária do cheiro é uma regra do ambiente.

NEAT foi proposto por Stanley e Miikkulainen (2002). A referência original e a implementação usada estão em [Referências](https://github.com/junioreif/ratos-em-evolucao/wiki/Referencias).
