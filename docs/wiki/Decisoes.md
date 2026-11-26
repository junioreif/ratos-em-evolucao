# Decisões e limites do projeto

Esta página consolida o estado implementado, substituindo guias históricos de versões anteriores.

| Escolha | Motivo didático / efeito |
|---|---|
| Jogo local em Python/Pygame | Teclado, sprites e edição simples de mapas; notebooks locais como apoio |
| Regras em `environment.py`, interface separada | Humano e IA usam o mesmo ambiente; permite simular sem janela |
| Mapas de texto e JSON | Alunos iniciantes conseguem modificar dados antes de alterar algoritmos |
| Visão parcial com oclusão | Decisões dependem da percepção do agente |
| Energia de 0 a 100 | Introduz custo das ações e sobrevivência |
| Fungada com custo e duração | Troca entre informação adicional e gasto de energia |
| Tempo por ação, separado da animação | Acelerar a interface não altera a física discreta do experimento |
| Todos os queijos encerram a partida | Objetivo verificável; mapa inicial de treino tem apenas um |
| Rede feedforward | Controlador inicial simples; recorrência não foi implementada |
| Ações probabilísticas por padrão | Permite variar trajetórias; argmax é opção de comparação |
| 100 ratos | População atual; substitui o valor inicial de 50 |
| U curto disponível e U longo padrão | Permite progressão de dificuldade sem remover a versão inicial |
| Fitness com coleta, exploração e eficiência | Fornece sinal antes da primeira vitória, mas pode favorecer desvios |
| Dez testes novos e três gerações aprovadas | Marco prático de consistência; não é prova de convergência |
| Colete colorido e seleção de indivíduo | Ajuda acompanhar ratos sobrepostos |
| Baixo custo e headless | Reduzem custo de visualização sem mudar as regras |
| Replays e top 5 salvos | Permitem analisar decisões depois, sem repetir o treino |

Não implementado: treinamento contínuo a partir de checkpoints, memória recorrente aprendida, paralelização dos indivíduos e parada automática no marco de aprendizagem. Não há promessa de convergência em 30 ou 300 gerações.

Mudanças futuras devem registrar a pergunta experimental e atualizar os parâmetros, a documentação e as verificações relevantes. As artes foram geradas para o projeto; os prompts estão em `assets/PROMPTS.txt`. Os slides históricos foram preservados no arquivo local do professor; os parâmetros atuais estão nesta documentação e nos arquivos de configuração.
