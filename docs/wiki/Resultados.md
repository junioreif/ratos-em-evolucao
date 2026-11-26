# Como saber se o rato ficou bom?

Veja [exemplos de gráficos e como analisar os resultados](https://github.com/junioreif/ratos-em-evolucao/wiki/Exemplos-de-graficos), com dados reais comentados.

Separe três perguntas: **ele encontra o queijo?**, **faz isso com consistência?** e **usa poucas ações?** A pontuação sozinha não responde às três.

## Pontuação atual

Para uma tentativa:

```text
pontuação = 100 × queijos coletados
          + 20 × casas distintas visitadas / casas transitáveis
          + bônus de eficiência
bônus de eficiência = 10 × (1 − ações / limite), somente se venceu
```

A posição inicial conta como visitada. O limite padrão é quatro vezes o total de casas transitáveis. No U longo: 168 ações; energia pode encerrar antes. A fitness é a média das tentativas. Não há penalidade direta de energia na fórmula: energia limita sobrevivência e fungadas.

A exploração recompensa descobrir casas, então o campeão de maior fitness pode não seguir o caminho mais curto. Ao mudar pesos, a escala da pontuação muda; compare sucesso e ações nas vitórias, em vez de comparar fitness bruta entre objetivos diferentes.

## Métricas nos gráficos

- **Melhor pontuação:** maior média individual da geração.
- **Pontuação média:** média das médias individuais da população.
- **Sucesso (%):** fração das partidas da população em que todos os queijos foram coletados.
- **Acerto em novos testes (%):** sucesso do campeão nos testes adicionais.
- **Energia do campeão:** energia após cada ação; triângulos indicam fungadas.
- **Top 3 / Top 5:** melhores posições do ranking; uma curva de posição não significa o mesmo rato em todas as gerações. Confira os IDs.

Compare tentativas de sucesso entre si. Uma morte após duas ações não é uma solução mais eficiente. No U longo, 20 movimentos é a referência mínima; no U curto, seis.

## Marco de aprendizagem combinado

Ao final de cada geração, o campeão faz dez testes com novas sementes de ações por mapa. Todos precisam terminar em vitória. Três gerações consecutivas aprovadas registram o marco. Uma falha zera a sequência atual. O primeiro marco atingido continua registrado e não interrompe automaticamente o treinamento.

O campeão pode mudar de uma geração para outra. Portanto, isso não prova que uma única rede venceu 30 testes. Novas sementes mudam o sorteio de ações no modo probabilístico, não criam novos mapas. No modo argmax, sementes diferentes podem produzir trajetórias idênticas. O marco é uma evidência prática no cenário avaliado, não prova de convergência ou generalização.

## Avaliar uma rede congelada

```bash
python avaliar_campeao.py --run "resultados/NOME_DA_PASTA" --champion campeao_010.json --trials 50 --seed 900000000 --output "resultados/avaliacao.json"
```

Escolha um campeão existente e uma base de sementes que não tenha usado nas avaliações anteriores. O avaliador mantém rede e regras fixas e informa sucesso, motivos de término e ações médias nas vitórias. Sem `--champion`, usa o último campeão.

Para mudar o mapa sem evoluir a rede:

```bash
python avaliar_campeao.py --run "resultados/NOME_DA_PASTA" --champion campeao_010.json --map maps/treino_curvas.txt --trials 50 --seed 900000000
```

Só chame o mapa de inédito se ele não participou do treinamento. A rede pode ser aplicada a outro mapa com os mesmos sensores e ações, mas sua competência não se transfere automaticamente. Faça várias execuções de treinamento com sementes diferentes e reserve mapas para avaliação final.
