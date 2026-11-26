# Parâmetros: onde mudar e o que esperar

Edite JSON com o jogo/treino encerrado e inicie nova execução. Use `true`, `false` e `null` em minúsculas; JSON não aceita comentários. Mude uma variável por vez.

## treino_config.json

| Parâmetro | Padrão distribuído | Significado |
|---|---|---|
| `population_size` | `100` | Indivíduos por geração; mais indivíduos aumentam diversidade e custo. |
| `generations` | `30` | Gerações solicitadas; --generations substitui só nesta execução. |
| `trials_per_map` | `3` | Tentativas de cada indivíduo em cada mapa. |
| `seed` | `42` | Semente da evolução e base das sementes das ações. |
| `environment.mode` | `"fixed"` | fixed: um mapa; suite: todos os mapas da lista; generated: novo mapa por geração. |
| `environment.fixed_map` | `"maps/treino_u_longo.txt"` | Mapa do modo fixed. |
| `environment.maps` | `["maps/treino_intro.txt", "maps/treino_curvas.txt"]` | Mapas do modo suite; a lista também é validada ao carregar. |
| `environment.generated.width` | `11` | Largura ímpar, 5–51, no modo generated. |
| `environment.generated.height` | `9` | Altura ímpar, 5–51, no modo generated. |
| `environment.generated.cheeses` | `2` | Queijos do mapa gerado. |
| `environment.generated.loops` | `0.2` | Probabilidade de abrir paredes elegíveis; 0–1. |
| `policy.action_selection` | `"probabilistic"` | probabilistic sorteia por softmax; argmax escolhe a maior saída disponível. |
| `policy.temperature` | `1.0` | Positiva; menor concentra probabilidades e maior as distribui. |
| `termination.mode` | `"step_limit"` | step_limit ou step_limit_and_stagnation. |
| `termination.steps_per_walkable_cell` | `4` | Multiplicador do limite de ações pelo total de casas transitáveis. |
| `termination.stagnation_steps` | `50` | Ações sem queijo nem casa nova para encerrar; só no modo com estagnação. |
| `fitness.cheese` | `100.0` | Pontos por queijo; deve superar a soma dos bônus máximos. |
| `fitness.exploration_max` | `20.0` | Bônus proporcional às casas distintas visitadas. |
| `fitness.efficiency_max` | `10.0` | Bônus proporcional às ações economizadas, somente na vitória. |
| `evolution.weight_mutate_rate` | `0.8` | Probabilidade de mutar um peso. |
| `evolution.weight_mutate_power` | `0.5` | Escala da perturbação de peso. |
| `evolution.bias_mutate_rate` | `0.7` | Probabilidade de mutar um viés. |
| `evolution.node_add_prob` | `0.2` | Probabilidade de adicionar neurônio. |
| `evolution.conn_add_prob` | `0.3` | Probabilidade de adicionar conexão. |
| `display.steps_per_frame` | `2` | Velocidade inicial: passos simulados por quadro. |
| `display.show_ids` | `false` | Exibir IDs dos indivíduos. |
| `display.replay_fps` | `8` | Frequência base de reprodução do replay. |
| `display.low_cost` | `false` | Iniciar desenho simplificado. |
| `display.low_cost_fps` | `8` | Frequência de desenho simplificado; máximo 30. |
| `display.maximum_speed` | `false` | Iniciar sem limite de velocidade de animação. |
| `output_dir` | `"resultados"` | Diretório das execuções, relativo à configuração. |
| `rules_file` | `"regras.json"` | Arquivo de regras compartilhadas. |
| `saved_top_individuals` | `5` | Quantidade de melhores indivíduos com trajetórias salvas. |
| `mastery_check.enabled` | `true` | Ativar testes extras do campeão. |
| `mastery_check.trials_per_map` | `10` | Testes novos por mapa e por geração. |
| `mastery_check.required_streak` | `3` | Gerações consecutivas com todos os testes vencidos. |
| `mastery_check.seed` | `1000000` | Base das sementes de validação; o programa deriva sementes por geração. |

## regras.json

| Parâmetro | Padrão distribuído | Significado |
|---|---|---|
| `action_seconds` | `0.5` | Segundos simulados por ação aceita; não é a duração da animação. |
| `move_energy_cost` | `1.0` | Custo de tentar mover, inclusive colisão. |
| `regen_points` | `1.0` | Energia recuperada a cada intervalo. |
| `regen_interval_seconds` | `5.0` | Intervalo de recuperação no relógio simulado. |
| `vision_range` | `3` | Alcance normal em casas; oclusão por paredes. |
| `sniff_range_multiplier` | `2` | Multiplica alcance durante fungada; produto com visão no máximo 12. |
| `sniff_energy_cost` | `20.0` | Custo da fungada; exige energia estritamente maior. |
| `sniff_duration_actions` | `3` | Duração nas ações seguintes. |
| `initial_direction` | `"up"` | Orientação inicial: up/down/left/right. |

## config.json

| Parâmetro | Padrão distribuído | Significado |
|---|---|---|
| `title` | `"Ratos em evolução"` | Título da janela humana. |
| `map_file` | `"maps/primeiro.txt"` | Mapa humano; null usa gerador. |
| `width` | `19` | Largura gerada ímpar entre 5 e 51. |
| `height` | `13` | Altura gerada ímpar entre 5 e 51. |
| `cheeses` | `4` | Quantidade de queijos gerados. |
| `seed` | `42` | Semente da evolução e base das sementes das ações. |
| `loops` | `0.12` | Probabilidade de abrir atalhos elegíveis. |
| `step_seconds` | `0.16` | Duração da animação humana, 0,05–1 segundo. |
| `single_step` | `true` | Um movimento por toque se true. |
| `show_grid` | `false` | Exibir linhas da grade. |
| `countdown_seconds` | `3` | Preparação inicial, zero desativa; visão permanece limitada. |
| `rules_file` | `"regras.json"` | Arquivo de regras compartilhadas. |

## Valores fixos e arquivo NEAT

Energia inicial/máxima 100 e reposição para 100 ao coletar queijo estão implementadas no ambiente; não são chaves do JSON. O marco de aprovação não para o treino automaticamente.

`neat_config.ini` contém detalhes avançados de reprodução, especiação, pesos, ativações e topologia. O treinador substitui `pop_size`, o número de entradas e as chaves de `evolution` pelos valores efetivos da execução. Assim, o `pop_size=50` no INI não significa que o padrão atual seja 50: o JSON define 100.

A rede começa sem neurônios internos, com conexões diretas, cinco saídas e 682 entradas nas regras atuais. `feed_forward=True`, `no_fitness_termination=True`; o limiar de fitness no INI não encerra automaticamente o treino. Elitismo padrão 2 e fração de sobrevivência 0,2. Alterar alcance muda a dimensão da entrada e exige redes compatíveis.

Configurações de execução salvas incluem uma cópia de `rules`; ela tem precedência sobre o arquivo `rules_file`. Não use diretamente o JSON de uma pasta de resultados como configuração portátil sem ajustar os caminhos relativos. Para experimentos, copie `treino_config.json` na raiz e use `python treino.py --config experimento.json`.
