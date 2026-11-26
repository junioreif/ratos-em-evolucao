# Treinar, acompanhar e reproduzir

Veja [exemplos de gráficos e como analisar os resultados](https://github.com/junioreif/ratos-em-evolucao/wiki/Exemplos-de-graficos), com dados reais comentados.

## Primeira execução visual

```bash
python treino.py
```

A configuração padrão tem 100 ratos, 30 gerações, três tentativas por mapa e um queijo no U longo. Para começar uma aula, pode ser mais fácil trocar `environment.fixed_map` para `maps/treino_u.txt`.

Use os botões para pausar, avançar uma ação, selecionar ratos, abrir gráficos e entrar ou sair do replay. A barra controla a velocidade. **Baixo custo** troca imagens por formas simples e reduz a frequência de desenho. A visão do professor mostra o ambiente para explicar o experimento; não fornece informações extras à rede.

## Ler o painel de treinamento

![Treinamento no U longo com controles e informações do rato selecionado](https://raw.githubusercontent.com/junioreif/ratos-em-evolucao/main/docs/images/treinamento-u-longo.png)

*Captura de demonstração da população inicial, após três decisões por indivíduo. Não representa convergência.*

1. **À esquerda:** mapa e indivíduos; o círculo marca o rato selecionado.
2. **No alto à direita:** pausar, avançar uma ação, replay e gráficos. Replay fica disponível depois que há campeão salvo.
3. **No centro:** modo de visualização, seleção de rato e barra de velocidade.
4. **Abaixo:** energia, ações, colisões, pontos e queijos restantes do indivíduo selecionado. As probabilidades correspondem à última decisão.

A visão do professor é uma ferramenta de apresentação; ela não altera os sensores dos ratos.

## Execução sem janela

```bash
python treino.py --headless --generations 300
```

O comando inicia uma população nova. O número de gerações é substituído apenas nessa execução. Não há retomada automática de uma população anterior. O terminal informa o diretório de resultados e o progresso de cada geração salva. Ctrl+C interrompe; as gerações completas já salvas ficam disponíveis.

Sem janela há menos desenho e espera, mas simulação, reprodução, mutação e gravação continuam custando tempo. Não usa GPU nem distribui indivíduos entre processos. O mapa maior pode exigir mais ações por partida. Os tempos das etapas ficam em `desempenho.json`.

## Replay depois

```bash
python treino.py --replay "resultados/NOME_DA_PASTA"
python treino.py --replay "resultados/NOME_DA_PASTA/campeao_010.json"
```

Substitua NOME_DA_PASTA pelo diretório informado no terminal. Uma pasta abre o campeão de maior pontuação média entre as gerações salvas; em empate, o primeiro. Isso não garante que seja o mais consistente nos testes novos. O seletor de geração permite comparar campeões. O replay reproduz uma trajetória gravada; não é um teste novo.

Os cinco melhores de cada geração têm trajetórias salvas para análise nos gráficos. A interface de replay navega pelos campeões das gerações, não por todos os cinco indivíduos.

## Arquivos dos resultados

| Arquivo | Conteúdo |
|---|---|
| `treino_config.json` | Configuração efetiva e regras da execução |
| `historico.json` / `.csv` | Métricas por geração |
| `campeao_NNN.json` | Rede e trajetórias do campeão daquela geração |
| `ultimo_campeao.json` | Campeão da última geração, não necessariamente o melhor de todas |
| `melhores_NNN.json` / `ranking.json` | Dados dos melhores indivíduos |
| `validacao_NNN.json` | Testes novos do campeão, sementes e resultados |
| `status.json` | Gerações completas, interrupção e marco de aprendizagem |
| `desempenho.json` | Duração das etapas instrumentadas; não é o tempo total de simulação |

Resultados pessoais não entram no Git. Copie a pasta de uma execução se precisar preservá-la ou compartilhá-la separadamente.
