# Ratos em evolução

Jogo em Python/Pygame e treinamento de agentes com NEAT para um workshop de Física de três horas. Alunos constroem mapas, jogam, observam redes evoluindo e analisam resultados.

**[Abrir a Wiki didática](https://github.com/junioreif/ratos-em-evolucao/wiki)** · [Instalação sem sudo](docs/wiki/Instalacao.md) · [Roteiro dos alunos](docs/wiki/Roteiro-dos-alunos.md) · [Parâmetros](docs/wiki/Parametros.md)

## Começar

Com o ambiente Conda ativado e os requisitos instalados:

```bash
python game.py
python treino.py
python treino.py --headless --generations 300
```

São alternativas de execução; comece pelo jogo humano. Cada treino inicia uma população nova. Para abrir o melhor campeão por pontuação entre as gerações salvas:

```bash
python treino.py --replay "resultados/NOME_DA_PASTA"
```

O padrão de treino tem 100 ratos, um queijo e um U com braços de largura 2 e altura útil 10. O U curto continua em `maps/treino_u.txt`. O jogo/replay usa janela local; não é uma aplicação web nem uma janela nativa do Google Colab.

## Organização

| Local | Uso |
|---|---|
| `game.py`, `config.json` | Jogo humano |
| `environment.py`, `regras.json` | Ambiente e regras compartilhadas |
| `treino.py`, `training*.py`, `neural_view.py` | Treino, interface, análise e inspeção |
| `treino_config.json`, `neat_config.ini` | Parâmetros do treinamento |
| `avaliar_campeao.py` | Avaliação da rede congelada |
| `maps/`, `assets/` | Mapas e sprites |
| `editar_jogo.ipynb`, `analisar_treino.ipynb` | Atividades locais em notebook |
| `docs/wiki/` | Fontes da documentação |
| `resultados/` | Execuções locais, ignoradas pelo Git |

## Verificação

```bash
python -m unittest test_training test_survival test_training_ui test_analysis_leaders test_u_learning
```

A simulação é didática: energia e cheiro são regras discretas, não modelos fisiológicos validados. Maior fitness não garante o menor caminho, e sucesso no treino não prova generalização. Veja [como avaliar](docs/wiki/Resultados.md).

Inspiração indicada: [NEAT Flappy Bird, Tech With Tim](https://github.com/techwithtim/NEAT-Flappy-Bird). Base científica e documentação em [Referências](docs/wiki/Referencias.md). As imagens foram geradas para o projeto; prompts em `assets/PROMPTS.txt`.
