"""Leitura e gráficos de resultados. Janela independente; nunca altera o treino."""
import argparse
import json
from datetime import datetime
from pathlib import Path

METRICS = ('Pontuação média', 'Melhor pontuação', 'Sucesso (%)', 'Acerto em novos testes (%)', 'Energia do campeão')
COLORS = ('#267e72', '#d29420', '#7859a6', '#c65552', '#3978ad')
RAT_METRICS = ('Pontuação dos ratos', 'Sucesso dos ratos (%)', 'Energia dos ratos', 'Evolução do ranking')


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def run_label(path, config):
    path=Path(path)
    metadata=path/'nome.json'
    if metadata.exists():
        try:
            name=read_json(metadata).get('name','').strip()
            if name:return name
        except (OSError,ValueError,AttributeError):pass
    e=config.get('environment',{})
    if e.get('mode')=='fixed':
        stem=Path(e.get('fixed_map','mapa')).stem
        name={'treino_u_longo':'U longo (2 × 10)','treino_u':'U curto','treino_intro':'Introdutório','treino_curvas':'Curvas'}.get(stem,stem.replace('_',' ').capitalize())
    else:name={'suite':'Conjunto de mapas','generated':'Mapas gerados'}.get(e.get('mode'),'Treino')
    try:stamp=datetime.strptime(path.name,'%Y%m%d-%H%M%S-%f').strftime('%d/%m/%Y %H:%M:%S')
    except ValueError:stamp=path.name
    return f'{name} · {stamp}'


def rename_run(path, name):
    name=name.strip()
    if not name or len(name)>80:raise ValueError('Use um nome de 1 a 80 caracteres.')
    (Path(path)/'nome.json').write_text(json.dumps({'name':name},ensure_ascii=False,indent=2))


def load_leaders(run, generation):
    path=run['path']/f'melhores_{generation:03d}.json'
    if path.exists():return read_json(path)['individuals'],False
    path=run['path']/f'campeao_{generation:03d}.json'
    if not path.exists():return [],True
    c=read_json(path);episodes=c.get('episodes',[])
    return [{'rank':1,'id':c['id'],'fitness':c['fitness'],
             'success_rate':sum(bool(ep.get('won')) for ep in episodes)/len(episodes) if episodes else 0,
             'episodes':episodes}],True


def plot_individuals(fig,run,metric,count,generation,trial=0):
    fig.clear();ax=fig.add_subplot(111);messages=[]
    if run is None:
        ax.text(.5,.5,'Selecione uma execução',ha='center',transform=ax.transAxes);return messages
    if metric=='Evolução do ranking':
        path=run['path']/'ranking.json'
        if path.exists():rows=read_json(path)
        else:
            rows=[{'generation':r['generation'],'individuals':[{'rank':1,'fitness':r['best']}]} for r in run['history']]
            messages.append('Registro antigo: somente o campeão está disponível; não há top 3/5 salvo.')
        for rank in range(1,count+1):
            points=[(r['generation'],individual['fitness']) for r in rows for individual in r['individuals'] if individual['rank']==rank]
            if points:ax.plot([p[0] for p in points],[p[1] for p in points],label=f'{rank}º colocado',color=COLORS[rank-1],marker='.' if len(points)<3 else None)
        ax.set(xlabel='Geração concluída',ylabel='Média da pontuação individual',title='Ranking por geração — os indivíduos podem mudar')
    else:
        leaders,legacy=load_leaders(run,generation);leaders=leaders[:count]
        if len(leaders)<count:messages.append(f'Disponíveis {len(leaders)} de {count} ratos solicitados nesta geração.'+(' O registro antigo só guardou o campeão.' if legacy else ''))
        labels=[f"{r['rank']}º · Rato #{r['id']}" for r in leaders]
        if metric=='Energia dos ratos':
            for i,rat in enumerate(leaders):
                episodes=rat.get('episodes',[])
                if trial>=len(episodes):messages.append(f"Rato #{rat['id']}: tentativa indisponível.");continue
                trace=episodes[trial].get('trace',[])
                if not trace or any('energy' not in t for t in trace):messages.append(f"Rato #{rat['id']}: sem energia registrada.");continue
                ax.plot([t['steps'] for t in trace],[t['energy'] for t in trace],label=labels[i],color=COLORS[i])
                sniff=[t for t in trace if t.get('action')=='sniff']
                ax.scatter([t['steps'] for t in sniff],[t['energy'] for t in sniff],color=COLORS[i],marker='v',s=22)
            ax.set(xlabel=f'Ação · mesma tentativa {trial+1} para cada rato',ylabel='Energia',ylim=(0,105))
        else:
            values=[r['fitness'] if metric=='Pontuação dos ratos' else 100*r['success_rate'] for r in leaders]
            bars=ax.bar(labels,values,color=COLORS[:len(values)])
            ax.bar_label(bars,fmt='%.1f',padding=3)
            ax.set_ylabel('Pontuação média nas tentativas' if metric=='Pontuação dos ratos' else 'Tentativas com coleta completa (%)')
            if metric=='Sucesso dos ratos (%)':ax.set_ylim(0,110)
            ax.tick_params(axis='x',labelsize=9)
        ax.set_title(f'{metric} · geração {generation}\n{run["name"]}',fontsize=10)
    if ax.lines:ax.legend(fontsize=8)
    elif not ax.patches:ax.text(.5,.5,'Sem dados disponíveis para esta seleção',ha='center',transform=ax.transAxes)
    ax.grid(axis='y',alpha=.2);fig.tight_layout()
    return messages


def discover_runs(folder, current=None):
    paths = set()
    folder = Path(folder)
    if folder.exists():
        paths.update(p for p in folder.iterdir() if p.is_dir() and (p/'treino_config.json').exists())
    if current and Path(current).is_dir(): paths.add(Path(current))
    return sorted(paths, key=lambda p:p.name, reverse=True)


def load_run(path):
    path = Path(path)
    config = read_json(path/'treino_config.json')
    history = read_json(path/'historico.json') if (path/'historico.json').exists() else []
    if not isinstance(history, list) or not all(isinstance(r, dict) for r in history):
        raise ValueError('Histórico inválido.')
    return {'path':path, 'name':run_label(path,config), 'id':path.name, 'config':config, 'history':history}


def describe_run(run):
    c = run['config']; e = c.get('environment', {}); r = c.get('rules')
    scenario = e.get('fixed_map') if e.get('mode')=='fixed' else (e.get('maps') if e.get('mode')=='suite' else e.get('generated'))
    return (f"{run['name']}\nArquivo: {run['id']}\nMapa: {e.get('mode')} · {scenario}\n"
            f"Semente: {c.get('seed')} · População: {c.get('population_size')} · Tentativas/mapa: {c.get('trials_per_map')}\n"
            f"Pontuação: {c.get('fitness')}\nPolítica: {c.get('policy')} · Limites: {c.get('termination')}\n"
            f"Regras: {r if r is not None else 'versão antiga, sem energia/fungada registrada'}\n")


def comparison_warning(runs):
    if len(runs)<2:return ''
    keys=('environment','fitness','rules','termination','trials_per_map')
    reference=runs[0]['config']
    differences=[k for k in keys if any(run['config'].get(k)!=reference.get(k) for run in runs[1:])]
    return 'Configurações diferentes: '+', '.join(differences)+'. Compare com cuidado.' if differences else ''


def plot_metric(fig, runs, metric, energy_run=None):
    """Retorna observações; dados ausentes nunca são substituídos por zeros."""
    fig.clear(); ax=fig.add_subplot(111); messages=[]; plotted=False
    if metric == 'Energia do campeão':
        if energy_run is None:energy_run=runs[0] if runs else None
        if energy_run:
            path=energy_run['path']/'ultimo_campeao.json'
            if path.exists():
                champ=read_json(path)
                for i,ep in enumerate(champ.get('episodes',[]),1):
                    trace=ep.get('trace',[])
                    if not trace or any('energy' not in s for s in trace):
                        messages.append(f'Tentativa {i}: sem dados de energia.');continue
                    line,=ax.plot([s['steps'] for s in trace],[s['energy'] for s in trace],label=f'Tentativa {i}')
                    sniff=[s for s in trace if s.get('action')=='sniff']
                    ax.scatter([s['steps'] for s in sniff],[s['energy'] for s in sniff],marker='v',s=26,color=line.get_color())
                    plotted=True
                ax.set_title(f"Energia · geração {champ.get('generation', '?')} · {energy_run['name']}",fontsize=10)
            else:messages.append('Ainda não há campeão salvo nesta execução.')
        ax.set(xlabel='Ação registrada (triângulo = fungada)',ylabel='Energia',ylim=(0,105))
    else:
        key={'Pontuação média':'mean','Melhor pontuação':'best','Sucesso (%)':'population_success_rate','Acerto em novos testes (%)':'validation_success_rate'}[metric]
        for i,run in enumerate(runs):
            valid=[r for r in run['history'] if key in r and 'generation' in r]
            if not valid:messages.append(f"{run['name']}: sem gerações/métrica disponíveis.");continue
            values=[r[key]*(100 if key in ('population_success_rate','validation_success_rate') else 1) for r in valid]
            ax.plot([r['generation'] for r in valid],values,label=run['name'],color=COLORS[i%3],marker='.' if len(valid)<3 else None)
            plotted=True
        ax.set(xlabel='Geração concluída',ylabel=metric,title=metric)
        if metric in ('Sucesso (%)','Acerto em novos testes (%)'):ax.set_ylim(0,100)
    if plotted:ax.legend(fontsize=8)
    else:ax.text(.5,.5,'Sem dados disponíveis para esta seleção',ha='center',va='center',transform=ax.transAxes)
    ax.grid(alpha=.2);fig.tight_layout()
    return messages


class AnalysisWindow:
    def __init__(self, folder, current=None, export_dir=None):
        import tkinter as tk
        from tkinter import ttk
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
        self.tk=tk;self.ttk=ttk;self.root=tk.Tk()
        self.root.title('Ratos em evolução · Análise do treinamento')
        self.root.geometry('1180x850');self.root.minsize(900,700)
        self.folder=Path(folder);self.current=Path(current) if current else None
        self.export_dir=Path(export_dir or folder)/'graficos';self.runs=[];self.last_selection=()
        top=ttk.Frame(self.root,padding=10);top.pack(fill='x')
        ttk.Label(top,text='Selecione até 3 execuções — Ctrl/Cmd ou Shift para selecionar várias').pack(anchor='w')
        self.paths=discover_runs(folder,current)
        listframe=ttk.Frame(top);listframe.pack(fill='x')
        self.listbox=tk.Listbox(listframe,height=4,selectmode=tk.EXTENDED,exportselection=False)
        self.listbox.pack(side='left',fill='x',expand=True)
        scroll=ttk.Scrollbar(listframe,orient='vertical',command=self.listbox.yview);scroll.pack(side='right',fill='y');self.listbox.configure(yscrollcommand=scroll.set)
        self.populate_labels()
        index=next((i for i,p in enumerate(self.paths) if self.current and p.resolve()==self.current.resolve()),0)
        if self.paths:self.listbox.selection_set(index);self.listbox.see(index)
        options=ttk.Frame(top);options.pack(fill='x',pady=8)
        ttk.Label(options,text='Métrica:').pack(side='left')
        self.metric=tk.StringVar(value=METRICS[0]);combo=ttk.Combobox(options,textvariable=self.metric,values=METRICS,state='readonly',width=23);combo.pack(side='left',padx=8);combo.bind('<<ComboboxSelected>>',self.refresh);self.metric_combo=combo
        ttk.Label(options,text='Execução detalhada:').pack(side='left')
        self.energy_name=tk.StringVar();self.energy_combo=ttk.Combobox(options,textvariable=self.energy_name,state='readonly',width=29);self.energy_combo.pack(side='left',padx=8);self.energy_combo.bind('<<ComboboxSelected>>',self.refresh)
        actions=ttk.Frame(top);actions.pack(fill='x',pady=3)
        ttk.Button(actions,text='Exportar PNG',command=self.export).pack(side='left')
        ttk.Button(actions,text='Fechar e voltar',command=self.root.destroy).pack(side='left',padx=8)
        more=ttk.Frame(top);more.pack(fill='x',pady=4)
        ttk.Label(more,text='Grupo:').pack(side='left')
        self.group=tk.StringVar(value='População')
        group=ttk.Combobox(more,textvariable=self.group,values=('População','Top 3','Top 5'),state='readonly',width=14);group.pack(side='left',padx=8);group.bind('<<ComboboxSelected>>',self.refresh)
        ttk.Label(more,text='Geração:').pack(side='left')
        self.generation=tk.StringVar();self.generation_combo=ttk.Combobox(more,textvariable=self.generation,state='readonly',width=8);self.generation_combo.pack(side='left',padx=8);self.generation_combo.bind('<<ComboboxSelected>>',self.refresh)
        ttk.Label(more,text='Tentativa:').pack(side='left')
        self.trial=tk.StringVar();self.trial_combo=ttk.Combobox(more,textvariable=self.trial,state='readonly',width=8);self.trial_combo.pack(side='left',padx=8);self.trial_combo.bind('<<ComboboxSelected>>',self.refresh)
        ttk.Button(more,text='Renomear execução detalhada',command=self.rename).pack(side='right')
        self.notice=tk.StringVar(value='');ttk.Label(top,textvariable=self.notice,wraplength=1100,foreground='#8b4b00').pack(anchor='w')
        self.figure=Figure(figsize=(10,4),dpi=100);self.canvas=FigureCanvasTkAgg(self.figure,master=self.root)
        self.canvas.get_tk_widget().pack(fill='both',expand=True)
        NavigationToolbar2Tk(self.canvas,self.root).update()
        self.details=tk.Text(self.root,height=7,wrap='word',font=('TkDefaultFont',9));self.details.pack(fill='x',padx=10,pady=6)
        self.listbox.bind('<<ListboxSelect>>',self.refresh);self.root.bind('<Escape>',lambda e:self.root.destroy())
        self.refresh()

    def populate_labels(self):
        self.listbox.delete(0,'end')
        for p in self.paths:
            try:label=load_run(p)['name']
            except (OSError,ValueError,TypeError):label=p.name+' · registro indisponível'
            self.listbox.insert('end',label+(' · atual' if self.current and p.resolve()==self.current.resolve() else ''))

    def rename(self):
        from tkinter import simpledialog, messagebox
        run=self.detail_run()
        if run is None:return
        value=simpledialog.askstring('Nome do experimento','Ex.: Mapa com curvas — pouca exploração',initialvalue=run['name'],parent=self.root)
        if value is None:return
        try:rename_run(run['path'],value)
        except (OSError,ValueError) as exc:messagebox.showerror('Nome',str(exc),parent=self.root);return
        indices=self.listbox.curselection();self.populate_labels()
        for i in indices:self.listbox.selection_set(i)
        self.refresh()

    def detail_run(self):
        index=self.energy_combo.current()
        return self.runs[index] if 0<=index<len(self.runs) else (self.runs[0] if self.runs else None)

    def refresh(self,event=None):
        selected=self.listbox.curselection()
        if len(selected)>3:
            self.listbox.selection_clear(0,'end')
            for i in self.last_selection:self.listbox.selection_set(i)
            self.notice.set('Escolha no máximo três execuções.');return
        previous=self.detail_run()
        previous_path=previous['path'] if previous else None
        self.last_selection=selected;self.runs=[];errors=[]
        for i in selected:
            try:self.runs.append(load_run(self.paths[i]))
            except (OSError,ValueError,TypeError) as exc:errors.append(f'{self.paths[i].name}: {exc}')
        names=[r['name'] for r in self.runs]
        if len(set(names))!=len(names):names=[f'{name} ({i+1})' for i,name in enumerate(names)]
        self.energy_combo.configure(values=names)
        if self.energy_name.get() not in names:
            index=next((i for i,r in enumerate(self.runs) if r['path']==previous_path),0)
            self.energy_name.set(names[index] if names else '')
        energy=self.detail_run()
        individual=self.group.get()!='População'
        metrics=RAT_METRICS if individual else METRICS
        self.metric_combo.configure(values=metrics)
        if self.metric.get() not in metrics:self.metric.set(metrics[0])
        generations=[str(r['generation']) for r in energy['history']] if energy else []
        self.generation_combo.configure(values=generations,state='readonly' if individual else 'disabled')
        if self.generation.get() not in generations:self.generation.set(generations[-1] if generations else '')
        generation=int(self.generation.get()) if self.generation.get() else 0
        attempts=[]
        try:
            if individual and energy and generation:
                leaders,_=load_leaders(energy,generation)
                attempts=[str(i+1) for i in range(len(leaders[0].get('episodes',[])))] if leaders else []
            self.trial_combo.configure(values=attempts,state='readonly' if individual and self.metric.get()=='Energia dos ratos' else 'disabled')
            if self.trial.get() not in attempts:self.trial.set(attempts[0] if attempts else '')
            if individual:errors+=plot_individuals(self.figure,energy,self.metric.get(),int(self.group.get()[-1]),generation,int(self.trial.get() or 1)-1)
            else:errors+=plot_metric(self.figure,self.runs,self.metric.get(),energy)
        except (OSError,ValueError,KeyError,TypeError) as exc:
            errors.append(f'Não foi possível ler esta métrica: {exc}')
            self.figure.clear();self.figure.add_subplot(111).text(.5,.5,'Registro indisponível',ha='center')
        warning=comparison_warning(self.runs)
        self.notice.set(' | '.join(([warning] if warning else [])+errors))
        self.details.configure(state='normal');self.details.delete('1.0','end')
        self.details.insert('end','\n'.join(describe_run(r) for r in self.runs));self.details.configure(state='disabled')
        self.canvas.draw_idle()

    def export(self):
        from tkinter import filedialog, messagebox
        self.export_dir.mkdir(parents=True,exist_ok=True)
        path=filedialog.asksaveasfilename(parent=self.root,initialdir=str(self.export_dir),initialfile='analise_treino.png',defaultextension='.png',filetypes=[('Imagem PNG','*.png')])
        if path:
            try:self.figure.savefig(path,dpi=180,bbox_inches='tight')
            except OSError as exc:messagebox.showerror('Exportação',str(exc),parent=self.root)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--results',required=True);parser.add_argument('--current');parser.add_argument('--export-dir')
    args=parser.parse_args();AnalysisWindow(args.results,args.current,args.export_dir).root.mainloop()

if __name__=='__main__':main()
