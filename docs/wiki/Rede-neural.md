# Ver a rede decidir

Clique em **Rede neural** ou pressione **N** no treinamento. Pause e avance uma ação por vez. O inspetor acompanha o rato selecionado e funciona nos replays atuais.

![Inspetor com percepção, dois neurônios internos e probabilidades das ações](https://raw.githubusercontent.com/junioreif/ratos-em-evolucao/main/docs/images/rede-neural.png)

*Exemplo registrado numa execução de verificação no U curto. Os valores e IDs são dessa rede específica, não resultados esperados para todo treino.*

Leia a imagem de cima para baixo: os quatro quadros representam a percepção; a linha seguinte mostra o estado usado como entrada; depois aparecem os neurônios internos e as saídas. Nesse instante, “Baixo” tem probabilidade arredondada para 100%. Isso descreve a preferência de ação dessa rede, não sua chance de encontrar queijo.

O painel mostra quatro canais de percepção: chão conhecido, parede conhecida, queijo percebido e terreno desconhecido. Com alcance ampliado 6, a grade é 13 × 13. Quatro valores por célula, mais energia, duração da fungada e quatro indicadores de orientação: 682 entradas.

As saídas correspondem a cima, baixo, esquerda, direita e fungada. No modo probabilístico, seus valores brutos são transformados por softmax em probabilidades. Fungada é excluída se não houver energia suficiente. Essas probabilidades não são a chance de vencer a partida.

No modo argmax, o programa escolhe a maior saída disponível; as barras calculadas de softmax não representam sorteios executados nesse modo.

A rede começa com conexões diretas e nenhum neurônio interno. O NEAT pode adicionar neurônios. O inspetor mostra até oito internos de maior módulo de ativação, com ID, valor e função. Valores negativos também são atividade.

```text
ativação = função(viés + resposta × agregação(peso × entrada))
```

As saídas começam com função identidade e agregação por soma. Novos neurônios internos usam tanh conforme a configuração atual. O painel descreve a rede efetivamente selecionada.

A leitura mostra os valores antes da última ação; a energia lateral já mostra o estado depois da ação. A inspeção não ativa novamente a rede e não modifica o sorteio das decisões.

Não conclua que “neurônio 12 significa queijo” apenas porque ele ficou ativo. Compare situações controladas e veja como as saídas mudam. Redes antigas sem registro de ativações não fornecem essa informação no replay.
