"""Run the two archived scripts unchanged, exporting their figures and metrics."""
import argparse
import csv
import contextlib
import io
from pathlib import Path
import runpy
import re
import platform
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def write_csv(path, rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def run_source(script, figure_dir):
    original_show = plt.show
    def save_show(*args, **kwargs):
        fig = plt.gcf()
        title = fig.axes[0].get_title()
        slug = re.sub(r'[^a-z0-9]+', '_', title.lower()).strip('_')
        fig.tight_layout()
        fig.savefig(figure_dir / f'{slug}.png', dpi=160)
        plt.close(fig)
    plt.show = save_show
    stream = io.StringIO()
    try:
        with contextlib.redirect_stdout(stream):
            data = runpy.run_path(str(script), run_name='__main__')
    finally:
        plt.show = original_show
        plt.close('all')
    return data, stream.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('reproduced_output'))
    args = parser.parse_args()
    out = args.output
    figs = out / 'figures'; results = out / 'results'
    figs.mkdir(parents=True, exist_ok=True); results.mkdir(parents=True, exist_ok=True)
    src = Path(__file__).resolve().parent
    a, log_a = run_source(src / 'adc_full_scale.py', figs)
    b, log_b = run_source(src / 'channel_stress.py', figs)
    write_csv(results / 'adc_full_scale.csv', [dict(full_scale=fs, adc_step=a['adc_step_list'][i], clipping=a['clip_rate_list'][i], clean_adc_distortion_power=a['quant_error_power_list'][i], ser=a['ser_list'][i], ber=a['ber_list'][i], min_margin=a['min_margin_list'][i], min_normalized_margin=a['min_norm_margin_list'][i], avg_normalized_margin=a['avg_norm_margin_list'][i]) for i, fs in enumerate(a['adc_full_scale_list'])])
    write_csv(results / 'adc_level_statistics.csv', [dict(full_scale=fs, level=level, mean=st['mean'], std=st['std'], count=st['count'], margin=a['all_margins'][i][level], normalized_margin=a['all_norm_margins'][i][level]) for i, fs in enumerate(a['adc_full_scale_list']) for level, st in a['all_level_stats'][i].items()])
    write_csv(results / 'channel_stress.csv', [dict(channel=r['label'], channel_taps=';'.join(map(str,r['channel'])), fir_taps=';'.join(map(str,r['rx_fir'])), combined_response=';'.join(map(str,r['combined_response'])), ber=r['ber'], ser=r['ser'], min_normalized_margin=r['margin'], dfe_burden=r['dfe_burden'], noise_gain=r['noise_enhancement'], clipping=r['clipping']) for r in b['results']])
    (results / 'adc_full_scale.log').write_text(log_a, encoding='utf-8')
    (results / 'channel_stress.log').write_text(log_b, encoding='utf-8')
    (results / 'environment.txt').write_text(f'Python {platform.python_version()}\nNumPy {np.__version__}\nMatplotlib {matplotlib.__version__}\n', encoding='utf-8')
    print(log_a); print(log_b)

if __name__ == '__main__':
    main()
