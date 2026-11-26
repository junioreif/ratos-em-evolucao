# Jogo, energia e criação de mapas

Execute `python game.py`. Clique em iniciar ou pressione Enter. Colete todos os queijos. Um único queijo termina a partida na primeira coleta; com vários, é preciso coletar todos.

| Controle | Função |
|---|---|
| Setas | Mover uma casa por toque no modo padrão |
| F | Dar uma fungada |
| Espaço | Pausar ou continuar |
| M | Alternar movimento por toque e contínuo |
| G | Mostrar grade |
| R | Reiniciar o mapa atual em memória |
| N | Gerar outro mapa |
| Esc | Voltar ao menu |

Ao iniciar há três segundos de preparação, com a visão inicial limitada. A contagem não revela o mapa completo. Voltar ao menu e iniciar recarrega configurações e mapa; R apenas reinicia o mapa em memória.

## Regras compartilhadas com o treinamento

O rato começa com 100 de energia. Cada tentativa de movimento custa 1, inclusive colisões. Coletar queijo restaura a energia para 100. A partida termina se a energia permanecer em zero ao fim da ação, ou se todos os queijos forem coletados.

O relógio simulado avança 0,5 segundo por ação aceita; a cada cinco segundos simulados recupera 1 de energia. Esperar parado ou pausar a interface não recupera energia. A velocidade da animação não altera essas regras.

A visão forma um cone de casas à frente, com alcance padrão 3, bloqueado por paredes. A fungada custa 20 e exige energia estritamente maior que 20. Ela amplia o alcance para 6 por três ações seguintes. A visão do terreno continua bloqueada por paredes; o cheiro pode identificar queijo atrás delas no cone ampliado. A lembrança de queijo é temporária e não equivale a uma memória neural aprendida.

## Antes e depois de uma fungada

![Rato com visão limitada, energia 100 e queijo escondido](https://raw.githubusercontent.com/junioreif/ratos-em-evolucao/main/docs/images/jogo-visao-limitada.png)

*Antes: energia 100, nenhuma ação realizada. O rato vê apenas as casas à frente que não estão bloqueadas por paredes. O restante permanece escuro; neste exemplo o queijo ainda não é percebido.*

![Depois da fungada, energia 80 e queijo indicado em uma região escura](https://raw.githubusercontent.com/junioreif/ratos-em-evolucao/main/docs/images/jogo-fungada.png)

*Depois de uma fungada, sem mudar de posição: a energia caiu de 100 para 80, o relógio avançou 0,5 segundo e o efeito dura três ações seguintes. O queijo aparece pelo cheiro, marcado por um contorno, embora o terreno atrás da parede continue oculto. As duas imagens usam o mesmo mapa didático.*

## Mapas de texto

`#` é parede; `.` ou espaço é chão; `R` é o início; `Q` é queijo. As linhas precisam ter o mesmo comprimento, exatamente um R e ao menos um Q. Todo queijo deve ter caminho acessível.

```text
#####
#R#Q#
#.#.#
#...#
#####
```

Esse é o U curto, disponível em `maps/treino_u.txt`, com caminho mínimo de seis movimentos. O padrão atual de treinamento usa `maps/treino_u_longo.txt`: braços de duas casas de largura e dez de altura útil, base com duas casas de espessura, 42 casas transitáveis e caminho mínimo de 20 movimentos. A moldura não entra na altura útil.

O mapa humano é escolhido em `config.json`; o mapa do treino em `treino_config.json`. Alterar um não muda automaticamente o outro. Para criar mapas com Python, siga `editar_jogo.ipynb`. O gerador aceita dimensões ímpares entre 5 e 51. A semente reproduz o mapa e `loops` abre possíveis atalhos; não é uma régua linear de dificuldade.
