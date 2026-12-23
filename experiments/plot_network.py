"""Run from repository root: python -m experiments.plot_network."""
from pathlib import Path
import matplotlib.pyplot as plt
from src.network import load_network

def main():
    n=load_network(); fig,ax=plt.subplots(figsize=(15,5))
    for s in n.segments:
        for lane in range(s.lanes):
            ax.plot([s.start_m/1000,s.end_m/1000],[lane,lane],color='slategray',lw=2)
    for i,r in enumerate(n.entrances):
        x=r.x_m/1000
        ax.annotate('',xy=(x,0),xytext=(x-.6,-1.2),arrowprops=dict(arrowstyle='->',color='seagreen',lw=r.lanes+1))
        ax.text(x,-1.5,r.node.replace('_',' '),rotation=35,ha='right',va='top',fontsize=9)
    for r in n.exits:
        x=r.x_m/1000
        ax.annotate('',xy=(x+.6,-.9),xytext=(x,0),arrowprops=dict(arrowstyle='->',color='darkorange',lw=r.lanes+1))
    ax.text(31.5,-1.5,'Sharif exit',rotation=35,ha='right',va='top',fontsize=9)
    ax.set(xlim=(-1,33),ylim=(-3,4),xlabel='Model distance (km)',yticks=[],title='Karaj–Tehran eastbound: baseline schematic (not a geographic map)')
    ax.text(0,3.5,'4 main lanes',fontsize=10); ax.text(29,2.5,'3 lanes',fontsize=10)
    ax.plot([],[],color='seagreen',label='Entrance'); ax.plot([],[],color='darkorange',label='Exit'); ax.legend(loc='upper center',ncol=2)
    fig.tight_layout(); out=Path('docs/network.png'); fig.savefig(out,dpi=160); plt.close(fig)
if __name__=='__main__': main()
