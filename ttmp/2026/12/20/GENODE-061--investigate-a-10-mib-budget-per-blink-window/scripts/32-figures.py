#!/usr/bin/env python3
"""Figures for the guide and the vault, generated from the checked GENODE-061 data."""
from pathlib import Path
import json
import statistics
import subprocess
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / 'sources' / 'startup'
OUT = ROOT / 'figures'
MIB = 1 << 20
INK, QUIET, ACCENT = '#192d34', '#596e75', '#17655b'
PALE, GRID = '#bec9cf', '#dce3e4'


def data(check, *names):
    # The Tap emitters also perform the consistency checks. No network required.
    raw = subprocess.check_output([sys.executable,'-B',HERE/'29-assess.py',
                                   '--tap','offline',check,*names],text=True)
    return [json.loads(s)['data'] for s in raw.splitlines()]


def axes(ax):
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.set_axisbelow(True)
    ax.tick_params(colors=QUIET, labelsize=10, length=0, pad=7)


def label(fig, x, y, text, color=INK, size=11, weight='normal', align='left'):
    fig.text(x, y, text, color=color, fontsize=size, fontweight=weight,
             va='center', ha=align)


def save(fig, name):
    OUT.mkdir(exist_ok=True)
    filename = OUT / ('genode-061-' + name + '.png')
    fig.savefig(filename,dpi=150,facecolor='white')
    plt.close(fig)
    print(filename.name)


def budget():
    stock, changed = (row for row in data('balance','traceapp','youngone') if row['doc']=='A1')
    assert stock['doc'] == changed['doc'] == 'A1'
    groups = [('anon','Managed pages'),('entry','At entry'),('PA','PartitionAlloc'),
              ('heap','Malloc backing'),('stacks','Thread stacks'),('pixels','Private raster'),
              ('code','V8 code'),('other','Remainder')]
    for item in (stock, changed):
        assert sum(item[key] for key,_ in groups) == item['PD']
    fig = plt.figure(figsize=(10,6.3))
    label(fig,.04,.935,'What changed in one Tasks window?',size=19,weight='bold')
    label(fig,.04,.872,'One displayed edit in two diagnostic builds   /   private UI charge in MiB',QUIET)
    ax = fig.add_axes([.265,.155,.475,.61])
    axes(ax)
    ax.xaxis.grid(color=GRID)
    ax.xaxis.set_major_locator(MaxNLocator(nbins=5,integer=True))
    ax.set_yticks([])
    ax.set_ylim(-.5,len(groups)-.5)
    ax.set_xlim(0,max(item[key] for item in (stock,changed) for key,_ in groups)/MIB*1.03)
    for j,(key,name) in enumerate(groups):
        y = len(groups)-1-j
        a,b = stock[key]/MIB, changed[key]/MIB
        ax.barh(y+.15,a,height=.25,color=PALE)
        ax.barh(y-.15,b,height=.25,color=ACCENT)
        fy = .155 + .61*(y+.5)/len(groups)
        label(fig,.04,fy,name)
        label(fig,.836,fy,f'{a:.2f}',QUIET,align='right')
        label(fig,.954,fy,f'{b:.2f}',ACCENT,weight='bold',align='right')
    for x,who,item,col in ((.836,'STOCK',stock,QUIET),(.954,'REDUCED',changed,ACCENT)):
        label(fig,x,.812,who,col,10,'bold','right')
        label(fig,x,.059,f'{item["PD"]/MIB:.2f}',col,13,'bold','right')
    label(fig,.04,.059,'Total charged to the UI process, excluding the worker and Atlas',size=10,weight='bold')
    save(fig,'account')


def capacity():
    table = data('young','fonttasks','youngtwo','youngone')
    stages = ('before','after','zoom','restore')
    fig = plt.figure(figsize=(10,4.9))
    label(fig,.04,.918,'V8 can grow beyond its initial setting',size=19,weight='bold')
    label(fig,.04,.837,'New-space capacity in KiB   /   same Tasks package and read-only fonts',QUIET)
    ax = fig.add_axes([.122,.181,.82,.51])
    axes(ax)
    ax.set_ylim(0,2300)
    ax.set_yticks([0,512,1024,1536,2048])
    ax.yaxis.grid(color=GRID)
    ax.set_xticks(range(4),['Before edit','After edit','Zoom','Restore'])
    for i,(name,color) in enumerate([('fonttasks',PALE),('youngtwo',QUIET),('youngone',ACCENT)]):
        cells = {r['stage']:r for r in table if r['build']==name}
        sizes = [cells[k]['capacity']/1024 for k in stages]
        initial = cells['after']['initial']//1024
        ax.bar([j+(i-1)*.245 for j in range(4)],sizes,width=.215,color=color,
               label=f'{initial:,} KiB at startup')
    ax.legend(loc='lower left',bbox_to_anchor=(0,1.015),borderaxespad=0,ncol=3,frameon=False,fontsize=10)
    label(fig,.04,.056,'The setting applies to one semispace. Each bar is a later reading from the isolate.',QUIET,10)
    save(fig,'capacity')


def default_budget():
    measured = data('visual','romref','romref2','normal','normal2')
    filled = data('filled','romref','normal')
    def cost(name, point):
        return next(row[point] for row in measured if row['build']==name)/MIB
    def tasks(name, count):
        return next(row['PD'] for row in filled if row['build']==name and row['items']==count)/MIB
    labels = ('First edit','After resize','10 tasks','100 tasks')
    fig = plt.figure(figsize=(10,4.5))
    label(fig,.045,.912,'Where the new default saves memory',size=19,weight='bold')
    label(fig,.045,.824,'One 952 × 1023 window in each build, with the upstream Chromium thread stacks',QUIET,10)
    ax = fig.add_axes([.104,.245,.86,.46])
    axes(ax)
    ax.yaxis.grid(color=GRID)
    ax.set_xticks(range(len(labels)),labels)
    ax.set_ylabel('MiB',rotation=0,ha='right',va='bottom',color=QUIET,labelpad=1)
    ax.yaxis.set_label_coords(-.032,1.02)
    high = 0
    for i,(name,color,title) in enumerate([('romref',QUIET,'Stock'),('normal',ACCENT,'Default')]):
        values = [cost(name,'after'), cost(name,'restore'), tasks(name,10), tasks(name,100)]
        high = max(high,*values)
        bars = ax.bar([j+(i-.5)*.366 for j in range(len(values))],values,width=.326,color=color)
        for bar,value in zip(bars,values):
            ax.annotate(f'{value:.2f}',(bar.get_x()+bar.get_width()/2,value),xytext=(0,5),
                        textcoords='offset points',ha='center',color=color,fontsize=10)
        label(fig,.045+i*.145,.075,'●  '+title,color,10,'bold')
    ax.set_ylim(0,high*1.19)
    label(fig,.96,.075,'Private UI charge only. Both lists were filled in the running guest.',QUIET,9,align='right')
    save(fig,'default')


def scale():
    pairs = [('romref','romref2'), ('reduced','reduced2')]
    lists = [data('filled',*names) for names in pairs]
    counts = [1,10,100]
    cells = [[statistics.mean([r['PD']/MIB for r in series if r['items']==n]) for n in counts]
             for series in lists]
    growth = data('growth','realstock6','romsix')
    fig = plt.figure(figsize=(10,5.1))
    label(fig,.04,.92,'Adding tasks and adding windows',size=19,weight='bold')
    label(fig,.04,.845,'Only the UI clients are counted here. Atlas and JavaScript workers have their own accounts.',QUIET,10)
    for x,label_text in [(.09,'One window, growing list'),(.58,'Independent clients at launch')]:
        label(fig,x,.727,label_text,weight='bold',size=12)
    a, b = [fig.add_axes([x,.218,.36,.425]) for x in [.09,.58]]
    for ax, xs in ((a,counts),(b,[0,1,2,4,6])):
        axes(ax)
        ax.yaxis.grid(color=GRID)
        if ax is a:
            ax.set_xticks(range(len(xs)),xs)
        else:
            ax.set_xticks(xs)
        ax.set_ylim(bottom=0)
        ax.set_xlabel('Tasks in the list' if ax is a else 'Number of clients',color=QUIET,labelpad=6)
        ax.text(-.15,1.055,'MiB',transform=ax.transAxes,color=QUIET,fontsize=9)
    for i,(name,color,kind) in enumerate([('realstock6',QUIET,'Stock'),('romsix',ACCENT,'Reduced')]):
        bars = a.bar([j+(i-.5)*.36 for j in range(3)],cells[i],width=.31,color=color)
        for bar,value in zip(bars,cells[i]):
            a.annotate(f'{value:.1f}', (bar.get_x()+bar.get_width()/2,value),
                       xytext=(0,4),textcoords='offset points',ha='center',fontsize=9,color=color)
        pts = sorted((r['n'],r['windows']/MIB) for r in growth if r['build']==name and 'n' in r)
        assert [p[0] for p in pts]==[0,1,2,4,6]
        b.plot([p[0] for p in pts],[p[1] for p in pts],color=color,marker='o',linewidth=2,markersize=5,label=kind)
        b.annotate(f'{pts[-1][1]:.1f}',pts[-1],xytext=(8,0),textcoords='offset points',
                   ha='left',va='center',fontsize=9,color=color)
        label(fig,.04+i*.145,.057,'●  '+kind,color,10,'bold')
    a.set_ylim(0,max(map(max,cells))*1.18)
    b.set_ylim(0,max(x['windows'] for x in growth)/MIB*1.12)
    b.set_xlim(-.1,7.1)
    label(fig,.965,.057,'List values average two launches. Each line follows one boot.',QUIET,9,align='right')
    save(fig,'scale')


if __name__ == '__main__':
    budget()
    capacity()
    scale()
    default_budget()
