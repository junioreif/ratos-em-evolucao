# Instalação com Anaconda, sem sudo

Procedimento baseado nos comandos que funcionaram no ambiente do professor. Execute no terminal. Os pacotes ficam em uma pasta do seu usuário, sem alterar o Python do sistema.

## 1. Ativar Conda

Em Linux com Anaconda3 no local padrão:

```bash
source "$HOME/anaconda3/etc/profile.d/conda.sh"
conda --version
```

Se o Anaconda estiver em outro local, ajuste o caminho. Em um terminal onde `conda` já funciona, pule o `source`.

## 2. Criar o ambiente

```bash
conda create --prefix "$HOME/conda-envs/ratos-workshop" --override-channels -c conda-forge python=3.12 pip -y
conda activate "$HOME/conda-envs/ratos-workshop"
python --version
python -m pip --version
```

O caminho informado pelo pip deve pertencer a `conda-envs/ratos-workshop`.

## 3. Obter o projeto

```bash
git clone https://github.com/junioreif/ratos-em-evolucao.git
cd ratos-em-evolucao
```

Sem Git instalado, use **Code → Download ZIP** no repositório, extraia e abra o terminal dentro da pasta extraída.

## 4. Instalar os requisitos

```bash
python -m pip install --upgrade pip
python -m pip install --only-binary=:all: pygame==2.6.1
python -m pip install --only-binary=:all: -r requirements-treino.txt
python -c "import pygame, neat, matplotlib; print('Importações OK')"
```

Esses comandos não usam sudo. O ambiente deve estar em uma pasta gravável pelo seu usuário. `--only-binary=:all:` evita compilar bibliotecas nativas; se não existir um pacote binário compatível, a instalação falha em vez de pedir uma compilação. Não tente corrigir com sudo; confira ambiente, Python e arquitetura.

## 5. Jogar e treinar

```bash
python game.py
python treino.py
```

Execute um de cada vez para a primeira verificação. O jogo e o replay precisam de sessão gráfica local.

## 6. Notebooks opcionais

```bash
python -m pip install jupyterlab ipykernel
python -m jupyterlab
```

Abra `editar_jogo.ipynb` ou `analisar_treino.ipynb` na raiz do projeto. Nas próximas sessões basta ativar o mesmo ambiente e entrar na pasta do projeto.
