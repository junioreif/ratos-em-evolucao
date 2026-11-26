# Manutenção do código e da Wiki

O código principal é versionado no repositório `ratos-em-evolucao`. A Wiki tem outro repositório: `ratos-em-evolucao.wiki.git`. As fontes das páginas também ficam em `docs/wiki/` junto do código para revisão e histórico.

Para atualizar, edite as fontes em `docs/wiki`, confira os parâmetros com os JSON e publique os mesmos arquivos na Wiki. Não basta enviar uma alteração ao repositório principal: ela não muda automaticamente a aba Wiki.

```bash
git clone https://github.com/junioreif/ratos-em-evolucao.wiki.git ../ratos-em-evolucao-wiki
cp docs/wiki/*.md ../ratos-em-evolucao-wiki/
git -C ../ratos-em-evolucao-wiki add .
git -C ../ratos-em-evolucao-wiki commit -m "Atualiza documentação do workshop"
git -C ../ratos-em-evolucao-wiki push
```

A primeira página precisa existir no GitHub antes de clonar a Wiki. Use credenciais Git normais da sua conta, sem colocar tokens nos arquivos. O repositório público tem Wiki disponível conforme a [documentação do GitHub](https://docs.github.com/en/communities/documenting-your-project-with-wikis/adding-or-editing-wiki-pages).

Verificação do projeto:

```bash
python -m unittest test_training test_survival test_training_ui test_analysis_leaders test_u_learning
```

Resultados e `_arquivo_local/` são ignorados. A limpeza inicial preservou guias antigos e cópias nesse arquivo local, sem publicar caminhos pessoais e resultados particulares. Os slides históricos foram preservados no arquivo local do professor, fora da publicação; atualize-os antes de usar valores numéricos em aula.
