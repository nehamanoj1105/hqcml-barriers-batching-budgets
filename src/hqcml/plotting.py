"""Plot helpers. Every figure is produced from a CSV in results/ and the script that made it
writes the CSV path into the figure metadata and a sidecar *.source.txt file."""
from __future__ import annotations
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

PALETTE = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17']  # validated (dataviz validator, light mode)
MARKERS = ['o', 's', '^', 'D', 'v', 'P']


def style():
    plt.rcParams.update({'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False,
                         'axes.grid': True, 'grid.alpha': 0.25, 'legend.frameon': False,
                         'figure.dpi': 150, 'savefig.bbox': 'tight'})


def _tidy(fig):
    from matplotlib.ticker import FuncFormatter, NullFormatter
    def _fmt(v, _):
        if v <= 0:
            return ''
        e = np.log10(v)
        if abs(e - round(e)) < 1e-9 and (v >= 1e4 or v <= 1e-3):
            return f'$10^{{{int(round(e))}}}$'
        return f'{v:g}'
    f = FuncFormatter(_fmt)
    for ax in fig.axes:
        for axis, sc in ((ax.xaxis, ax.get_xscale()), (ax.yaxis, ax.get_yscale())):
            if sc == 'log':
                axis.set_minor_formatter(NullFormatter())
                axis.set_major_formatter(f)
    if fig._suptitle is not None:
        fig._suptitle.set_y(1.03)


def save(fig, path, sources):
    _tidy(fig)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    # release: record sources relative to the repository root (portable; no machine-specific paths)
    _root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    rel = [os.path.relpath(os.path.abspath(s), _root).replace(os.sep, '/') for s in sources]
    fig.savefig(path, metadata={'Description': 'sources: ' + ';'.join(rel)})
    pdf = os.path.splitext(path)[0] + '.pdf'
    fig.savefig(pdf)
    with open(os.path.splitext(path)[0] + '.source.txt', 'w') as f:
        f.write('\n'.join(rel) + '\n')
    plt.close(fig)
