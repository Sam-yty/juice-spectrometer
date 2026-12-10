"""Documentation diagrams: optical-path cross-section (dimensions from hardware/enclosure_v8/spectrophotometer_v1.scad,
module final_optics) and the wiring diagram (pins from AS7343_Standalone/AS7343_Standalone.ino).

Usage:  py -3.10 docs_figures.py   -> report/figures/fig_optical_path.* and fig_wiring.*
"""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyBboxPatch, Circle

HERE = Path(__file__).resolve().parent
OUT = HERE/'report'/'figures'
OUT.mkdir(parents=True, exist_ok=True)
INK, INK2 = '#191919', '#666666'
plt.rcParams.update({'font.family': 'serif', 'font.serif': ['Times New Roman', 'Times', 'DejaVu Serif'],
                     'mathtext.fontset': 'stix', 'font.size': 8, 'savefig.dpi': 300, 'savefig.bbox': 'tight',
                     'savefig.pad_inches': 0.03})


def save(fig, name):
    for ext in ('pdf', 'png'):
        fig.savefig(OUT/f'{name}.{ext}')
    plt.close(fig)
    print('wrote', OUT/f'{name}.pdf')


# ------------------------------------------------------------------ optical path (side section through the axis)
# Values copied from final_optics() in spectrophotometer_v1.scad (mm, fixture coordinates, x along the beam).
floor_t, optical_z, aperture_d = 3, 20, 8
led_carrier_x, led_front_h, led_lens_d, led_board_z = 16, 8, 5, 22
sample_cx, sample_x, sample_floor, sample_h = 43, 12, 2, 45
slot_x = sample_x + 2*0.3; holder_wall, holder_height = 3, 42
holder_x = slot_x + 2*holder_wall
sensor_px, sensor_pcb_t = 68 + 2.4 + 5, 1.5          # function sensor_px() = sensor_carrier_x + carrier_t + 5
cuv_wall = (12 - 10)/2                                 # Kartell 0196100: 12 mm outside, 10 mm path


def fig_optical_path():
    fig, ax = plt.subplots(figsize=(6.3, 2.7))
    black = '#2b2f33'
    h0, h1 = sample_cx - holder_x/2, sample_cx + holder_x/2
    top = optical_z + 7
    # printed body: tunnel walls above and below the aperture, holder walls, floor
    ax.add_patch(Rectangle((led_carrier_x - 2.4, 0), sensor_px + 4 - led_carrier_x + 2.4, floor_t, color=black))
    for x0, x1 in [(led_carrier_x + led_front_h + 0.3, h0), (h1, sensor_px - 0.5)]:
        ax.add_patch(Rectangle((x0, floor_t), x1 - x0, optical_z - aperture_d/2 - floor_t, color=black))
        ax.add_patch(Rectangle((x0, optical_z + aperture_d/2), x1 - x0, top - optical_z - aperture_d/2, color=black))
    for x0 in (h0, h1 - holder_wall):
        ax.add_patch(Rectangle((x0, floor_t), holder_wall, optical_z - aperture_d/2 - floor_t, color=black))
        ax.add_patch(Rectangle((x0, optical_z + aperture_d/2), holder_wall, floor_t + holder_height - optical_z - aperture_d/2, color=black))
    # cap (removable, black): an open-bottom box over the holder top; the cuvette top sits inside it
    cb = floor_t + holder_height - 5; cc = floor_t + sample_floor + sample_h + 0.8; cw = 2.4
    ci0, ci1 = h0 - 0.15, h1 + 0.15
    ax.add_patch(Rectangle((ci0 - cw, cb), cw, cc + cw - cb, color='#44494e'))
    ax.add_patch(Rectangle((ci1, cb), cw, cc + cw - cb, color='#44494e'))
    ax.add_patch(Rectangle((ci0 - cw, cc), ci1 - ci0 + 2*cw, cw, color='#44494e'))
    # cuvette and liquid
    cx0 = sample_cx - sample_x/2; cz0 = floor_t + sample_floor
    ax.add_patch(Rectangle((cx0, cz0), sample_x, sample_h, fill=False, ec='#5aa9c9', lw=1.2, zorder=3))
    ax.add_patch(Rectangle((cx0 + cuv_wall, cz0 + cuv_wall), sample_x - 2*cuv_wall, 27, color='#f2a600', alpha=0.45, lw=0))
    # LED
    ax.add_patch(Rectangle((led_carrier_x - 1, optical_z - led_board_z/2), 1, led_board_z, color='#008a17'))
    ax.add_patch(Rectangle((led_carrier_x, optical_z - 3.75), 3, 7.5, color='#dddddd', ec=INK2, lw=0.5))
    ax.add_patch(FancyBboxPatch((led_carrier_x + 3, optical_z - led_lens_d/2), led_front_h - 3, led_lens_d,
                                boxstyle='round,pad=0,rounding_size=2.4', color='#fff6c8', ec=INK2, lw=0.5))
    # sensor board
    ax.add_patch(Rectangle((sensor_px, optical_z - 12.7), sensor_pcb_t, 25.4, color='#257de0'))
    ax.add_patch(Rectangle((sensor_px - 0.8, optical_z - 1.5), 0.8, 3, color=INK))
    # beam
    ax.annotate('', xy=(sensor_px - 0.9, optical_z), xytext=(led_carrier_x + led_front_h, optical_z),
                arrowprops=dict(arrowstyle='-|>', color='#ec4647', lw=1.0, shrinkA=0, shrinkB=0))
    # dimensions
    def dim(x0, x1, y, text, above=True):
        ax.annotate('', xy=(x0, y), xytext=(x1, y), arrowprops=dict(arrowstyle='<->', color=INK2, lw=0.6, shrinkA=0, shrinkB=0))
        ax.text((x0 + x1)/2, y + (0.8 if above else -0.8), text, ha='center', va='bottom' if above else 'top', fontsize=6.8, color=INK)
    dim(led_carrier_x + led_front_h, cx0, -4.5, f'{cx0 - led_carrier_x - led_front_h:.0f} mm', above=False)
    dim(cx0 + cuv_wall, cx0 + sample_x - cuv_wall, -4.5, '$l$ = 10 mm', above=False)
    dim(cx0 + sample_x, sensor_px, -4.5, f'{sensor_px - cx0 - sample_x:.1f} mm', above=False)
    ax.annotate('', xy=(sensor_px + 8, floor_t + sample_floor), xytext=(sensor_px + 8, optical_z),
                arrowprops=dict(arrowstyle='<->', color=INK2, lw=0.6, shrinkA=0, shrinkB=0))
    ax.text(sensor_px + 9, (optical_z + floor_t + sample_floor)/2, f'{optical_z - floor_t - sample_floor:.0f} mm', va='center', fontsize=6.8)
    ax.plot([sample_cx + 2, sensor_px + 9], [floor_t + sample_floor]*2, ':', color=INK2, lw=0.6)
    # numbered call-outs, key on the right
    def tag(n, x, y):
        ax.add_patch(Circle((x, y), 1.9, fc='white', ec=INK, lw=0.7, zorder=5))
        ax.text(x, y, str(n), ha='center', va='center', fontsize=7, zorder=6)
    tag(1, led_carrier_x - 4.5, optical_z + 8)
    tag(2, 29, optical_z + 6.8)
    tag(3, cx0 + 3.2, 47.5)
    tag(4, sample_cx, 13)
    tag(5, sample_cx, 56.5)
    tag(6, sensor_px - 4.5, optical_z + 11)
    tag(7, 66, floor_t/2)
    key = ['white LED module (DFRobot DFR0031)', '8 mm aperture tunnel, black PLA', 'PMMA cuvette, 10 mm path (Kartell 0196100)',
           'juice sample', 'removable light cap (black PLA)', 'AS7343 breakout (Adafruit 6477)', 'printed base / optics fixture']
    y = 56
    for i, k in enumerate(key, 1):
        tag(i, 84, y)
        ax.text(86.8, y, k, va='center' if '\n' not in k else 'top', fontsize=6.8, color=INK)
        y -= 6.2 if '\n' in k else 4.6
    ax.set_xlim(0, 125); ax.set_ylim(-9, 60); ax.set_aspect('equal'); ax.axis('off')
    save(fig, 'fig_optical_path')


# ------------------------------------------------------------------ wiring diagram
NANO_L = ['D13/SCK', '3V3', 'AREF', 'A0', 'A1', 'A2', 'A3', 'A4/SDA', 'A5/SCL', 'A6', 'A7', '+5V', 'RST', 'GND', 'VIN']
NANO_R = ['D12', 'D11/MOSI', 'D10', 'D9', 'D8', 'D7', 'D6', 'D5', 'D4', 'D3', 'D2', 'GND', 'RST', 'D0/RX', 'D1/TX']
COL = {'3V3': '#ec4647', 'GND': '#191919', 'VIN': '#f47230', 'SDA': '#257de0', 'SCL': '#f2a600',
       'DIN': '#6a4ce2', 'CLK': '#00b894', 'CS': '#ee7fac', 'DC': '#008a17', 'RST': '#8c6d1f', 'BL': '#666666', 'SIG': '#00a3c4'}


def fig_wiring():
    fig, ax = plt.subplots(figsize=(6.3, 4.3))
    P = 2.2                      # pin pitch in drawing units
    nx0, nx1, ny_top = 40, 56, 40
    ax.add_patch(FancyBboxPatch((nx0, ny_top - 15*P - 1), nx1 - nx0, 15*P + 4, boxstyle='round,pad=0.4', fc='#e9eef3', ec=INK2))
    ax.text((nx0 + nx1)/2, ny_top + 4.2, 'Arduino Nano 33\nBLE Sense Rev2', ha='center', va='bottom', fontsize=7.5, fontweight='bold')
    ax.add_patch(Rectangle(((nx0 + nx1)/2 - 2.5, ny_top + 1.6), 5, 2.2, fc='#bbbbbb', ec=INK2, lw=0.5))
    ax.text((nx0 + nx1)/2, ny_top + 2.7, 'USB', ha='center', va='center', fontsize=5.5)
    pin = {}
    for i, n in enumerate(NANO_L):
        y = ny_top - i*P; pin['L' + n] = (nx0, y)
        ax.add_patch(Circle((nx0 + 0.9, y), 0.45, fc='#c9a227', ec='none'))
        ax.text(nx0 + 2, y, n, va='center', fontsize=6)
    for i, n in enumerate(NANO_R):
        y = ny_top - i*P; pin['R' + n] = (nx1, y)
        ax.add_patch(Circle((nx1 - 0.9, y), 0.45, fc='#c9a227', ec='none'))
        ax.text(nx1 - 2, y, n, va='center', ha='right', fontsize=6)

    def box(x, y, w, h, title, pins, side, sub=''):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.3', fc='white', ec=INK2))
        ax.text(x + w/2 if side == 'R' else x + 1, y + h + 0.9, title, ha='center' if side == 'R' else 'left', va='bottom', fontsize=7.2, fontweight='bold')
        if sub: ax.text(x + w/2, y - 1.0, sub, ha='center', va='top', fontsize=6, color=INK2)
        out = {}
        for i, n in enumerate(pins):
            yy = y + h - 1.6 - i*P
            xx = x + w if side == 'R' else x
            ax.text(xx + (-0.8 if side == 'R' else 0.8), yy, n, ha='right' if side == 'R' else 'left', va='center', fontsize=6)
            out[n] = (xx, yy)
        return out

    def wire(p0, p1, col, xm, label=None):
        (x0, y0), (x1, y1) = p0, p1
        ax.plot([x0, xm, xm, x1], [y0, y0, y1, y1], '-', color=col, lw=1.3, solid_capstyle='round', zorder=1)
        for x, y in (p0, p1): ax.add_patch(Circle((x, y), 0.35, fc=col, ec='none', zorder=2))

    # AS7343 (left, via Qwiic cable)
    s = box(4, 21, 15, 11.5, 'AS7343 breakout', ['3V3 (red)', 'GND (black)', 'SDA (blue)', 'SCL (yellow)'], 'R',
            'Qwiic cable')
    wire(s['3V3 (red)'], pin['L3V3'], COL['3V3'], 33)
    wire(s['GND (black)'], pin['LGND'], COL['GND'], 31)
    wire(s['SDA (blue)'], pin['LA4/SDA'], COL['SDA'], 35)
    wire(s['SCL (yellow)'], pin['LA5/SCL'], COL['SCL'], 37)
    # LED (left bottom)
    l = box(4, 2, 15, 7.2, 'White LED module', ['VCC (red)', 'GND (black)', 'SIG (green)'], 'R', 'DFR0031, D3 HIGH = on')
    wire(l['VCC (red)'], pin['L3V3'], COL['3V3'], 27)
    wire(l['GND (black)'], pin['LGND'], COL['GND'], 29)
    # signal to D3 on the right side: route under the Nano
    x0, y0 = l['SIG (green)']; xd, yd = pin['RD3']
    ax.plot([x0, 24, 24, 60, 60, xd], [y0, y0, -2.5, -2.5, yd, yd], '-', color=COL['SIG'], lw=1.3, zorder=1)
    for p in (l['SIG (green)'], pin['RD3']): ax.add_patch(Circle(p, 0.35, fc=COL['SIG'], ec='none', zorder=2))
    # LCD (right)
    names = ['VCC', 'GND', 'DIN', 'CLK', 'CS', 'DC', 'RST', 'BL']
    c = box(77, 19, 17, 19.5, 'Waveshare 1.69" LCD', names, 'L', 'ST7789, 240 × 280, SPI')
    wire(c['DIN'], pin['RD11/MOSI'], COL['DIN'], 66)
    wire(c['CS'], pin['RD10'], COL['CS'], 64)
    wire(c['BL'], pin['RD9'], COL['BL'], 62)
    wire(c['RST'], pin['RD8'], COL['RST'], 68)
    wire(c['DC'], pin['RD7'], COL['DC'], 70)
    # CLK = D13 sits on the left header: route over the top
    x0, y0 = c['CLK']; xs, ys = pin['LD13/SCK']
    ax.plot([x0, 72, 72, 38.5, 38.5, xs], [y0, y0, 50, 50, ys, ys], '-', color=COL['CLK'], lw=1.3, zorder=1)
    for p in (c['CLK'], pin['LD13/SCK']): ax.add_patch(Circle(p, 0.35, fc=COL['CLK'], ec='none', zorder=2))
    # LCD VCC/GND to the left rails, over the top
    for n, xm, ytop, key in [('VCC', 74, 52, 'L3V3'), ('GND', 75.5, 54, 'LGND')]:
        x0, y0 = c[n]; xs, ys = pin[key]
        xl = 25 if n == 'VCC' else 23
        ax.plot([x0, xm, xm, xl, xl, xs], [y0, y0, ytop, ytop, ys, ys], '-', color=COL['3V3' if n == 'VCC' else 'GND'], lw=1.3, zorder=1)
        ax.add_patch(Circle(c[n], 0.35, fc=COL['3V3' if n == 'VCC' else 'GND'], ec='none', zorder=2))
    # battery (bottom right) to VIN / GND
    b = box(77, 2, 17, 7.2, '4 × AA holder, switch', ['+ 6 V (red)', '− (black)'], 'L', 'switch under the base')
    x0, y0 = b['+ 6 V (red)']; xs, ys = pin['LVIN']
    ax.plot([x0, 73, 73, 21, 21, xs], [y0, y0, -5, -5, ys, ys], '-', color=COL['VIN'], lw=1.3, zorder=1)
    x0, y0 = b['− (black)']; xs, ys = pin['RGND']
    ax.plot([x0, 58, 58, xs], [y0, y0, ys, ys], '-', color=COL['GND'], lw=1.3, zorder=1)
    for p in (b['+ 6 V (red)'], pin['LVIN'], b['− (black)'], pin['RGND']):
        ax.add_patch(Circle(p, 0.35, fc=COL['VIN'] if p in (b['+ 6 V (red)'], pin['LVIN']) else COL['GND'], ec='none', zorder=2))
    ax.text(50, -8.2, 'All 3V3 and GND connections are made on the breadboard power rails; the drawing shows them as separate wires. '
            'Nano GND pins are common.', ha='center', fontsize=6.2, color=INK2)
    ax.set_xlim(0, 100); ax.set_ylim(-10, 57); ax.set_aspect('equal'); ax.axis('off')
    save(fig, 'fig_wiring')


if __name__ == '__main__':
    fig_optical_path()
    fig_wiring()
