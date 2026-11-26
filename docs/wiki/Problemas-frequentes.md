# Problemas frequentes

**Pip pede permissão ou tenta instalar no sistema:** confirme `python -m pip --version` e `python -c "import sys; print(sys.executable)"`. Ative o ambiente gravável do seu usuário. Não use sudo.

**Não existe pacote binário compatível:** use o Python 3.12 do ambiente descrito em [Instalação](https://github.com/junioreif/ratos-em-evolucao/wiki/Instalacao). Registre sistema, arquitetura e mensagem completa antes de mudar dependências.

**Não abre janela:** Pygame precisa de sessão gráfica local. Para somente treinar, use `--headless`. Google Colab padrão não exibe a janela local.

**A janela demora entre gerações:** reprodução/mutação pode ser custosa, especialmente com muitas conexões. A interface informa a etapa; sem janela ainda existe custo de evolução. Confira `desempenho.json` e não confunda FPS com velocidade do algoritmo.

**Nenhum rato vence:** confira caminho acessível, energia, orçamento de ações e exploração. Comece pelo U curto. Inspecione decisões e colisões. Mais gerações não corrigem automaticamente uma função objetivo inadequada.

**Treino melhorou, mas outro mapa falhou:** isso indica uma limitação de generalização. Avalie mapas reservados e mantenha rede/regras congeladas durante o teste.

**Gráficos não abrem:** a interface gráfica usa Tk e Matplotlib. Verifique `python -c "import tkinter, matplotlib"` no mesmo ambiente. Se Tk estiver ausente no ambiente Conda, instale nele com `conda install --override-channels -c conda-forge tk`. Alternativamente, use o notebook de análise.

**Notebook não encontrou resultados:** execute pelo menos uma geração completa e abra o notebook na raiz do projeto. Resultados não são distribuídos no Git.

**Mudar visão quebrou uma rede salva:** o número de entradas depende do alcance. Não use uma rede com dimensões de sensores incompatíveis; replays gravados preservam o contexto original.

**O queijo aparece atrás da parede durante a fungada:** isso é o canal de cheiro temporário. Não revela o terreno atrás da parede nem dá visão permanente.
