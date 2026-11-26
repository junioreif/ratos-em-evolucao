"""python treino.py | python treino.py --headless | python treino.py --replay ARQUIVO"""
import argparse
import json
import time
from pathlib import Path
from training import Trainer, StopTraining, load_settings

ROOT=Path(__file__).resolve().parent


def positive_integer(value):
    number=int(value)
    if number<1:raise argparse.ArgumentTypeError('Use um inteiro maior que zero.')
    return number


def replay_file(path):
    """Uma pasta abre o campeão de maior pontuação média; empate favorece o primeiro."""
    path=Path(path).resolve()
    if path.is_dir():
        history=json.loads((path/'historico.json').read_text())
        available=[r for r in history if (path/f'campeao_{r["generation"]:03d}.json').exists()]
        if not available:raise ValueError('Esta pasta ainda não tem campeão salvo.')
        best=max(available,key=lambda row:row['best'])
        return path/f'campeao_{best["generation"]:03d}.json'
    return path


def main():
    parser=argparse.ArgumentParser(description='NEAT com visão limitada, energia e memória temporária da fungada.')
    parser.add_argument('--config',default=str(ROOT/'treino_config.json'))
    parser.add_argument('--headless',action='store_true',help='Treinar sem janela, mais rápido.')
    parser.add_argument('--generations',type=positive_integer,help='Número de gerações desta execução; não altera o arquivo de configuração.')
    parser.add_argument('--replay',type=Path,help='JSON de campeão ou pasta de resultados (abre o melhor por pontuação média).')
    args=parser.parse_args()
    settings,base=load_settings(args.config)
    if args.headless and args.replay:parser.error('--replay precisa da janela.')
    if args.generations and args.replay:parser.error('--generations só se aplica a novos treinos.')
    if args.generations:settings['generations']=args.generations
    view=None
    try:
        if not args.headless:
            from training_ui import TrainingView
            view=TrainingView(settings,base)
            if args.replay:
                path=replay_file(args.replay)
                record=json.loads(path.read_text());view.generation=record['generation']
                view.run_dir=path.parent;view.standalone=True
                print(f'Replay: {path}',flush=True)
                view.replay(record);return
            if not view.menu():return
        started=time.monotonic()
        def progress(row,validation):
            extra=f'; testes novos={validation["successes"]}/{validation["attempts"]}; sequência={validation["streak"]}/{validation["required_streak"]}' if validation else ''
            print(f'Geração {row["generation"]}/{settings["generations"]} salva: melhor={row["best"]:.2f}; sucesso da população={row["population_success_rate"]:.1%}{extra}; tempo={time.monotonic()-started:.0f}s',flush=True)
        trainer=Trainer(settings,base,view.observer if view else None,progress=progress if args.headless else None)
        if view:view.attach(trainer)
        print(f'Resultados: {trainer.run_dir}',flush=True)
        trainer.run()
        if trainer.history:
            last=trainer.history[-1]
            print(f'Geração {last["generation"]}: melhor={last["best"]:.2f}; média={last["mean"]:.2f}')
            print(f'Para ver o melhor campeão salvo:\npython treino.py --replay "{trainer.run_dir}"',flush=True)
        if view and not view.closed:view.finish(trainer)
    except StopTraining:pass
    finally:
        if view:view.pg.quit()


if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,TypeError,OSError) as exc:raise SystemExit(f'Erro de configuração/arquivo: {exc}')
