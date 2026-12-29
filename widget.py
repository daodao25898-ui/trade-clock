import json
import time
import webbrowser
import os
import threading
import tkinter as tk
from tkinter import ttk
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
DATA = Path(os.getenv('LOCALAPPDATA', str(ROOT))) / 'TradeClock'
DATA.mkdir(parents=True, exist_ok=True)
SETTINGS = DATA / 'settings.json'
CACHE = DATA / 'rates.json'
API = 'https://open.er-api.com/v6/latest/CNY'

# Each city has a time zone, currency and international calling code.
COUNTRIES = {
    '中国 · 北京': ('Asia/Shanghai', 'CNY', '+86'), '美国 · 纽约': ('America/New_York', 'USD', '+1'),
    '美国 · 洛杉矶': ('America/Los_Angeles', 'USD', '+1'), '美国 · 芝加哥': ('America/Chicago', 'USD', '+1'),
    '印度 · 新德里': ('Asia/Kolkata', 'INR', '+91'), '英国 · 伦敦': ('Europe/London', 'GBP', '+44'),
    '德国 · 柏林': ('Europe/Berlin', 'EUR', '+49'), '法国 · 巴黎': ('Europe/Paris', 'EUR', '+33'),
    '意大利 · 罗马': ('Europe/Rome', 'EUR', '+39'), '西班牙 · 马德里': ('Europe/Madrid', 'EUR', '+34'),
    '荷兰 · 阿姆斯特丹': ('Europe/Amsterdam', 'EUR', '+31'), '葡萄牙 · 里斯本': ('Europe/Lisbon', 'EUR', '+351'),
    '加拿大 · 多伦多': ('America/Toronto', 'CAD', '+1'), '加拿大 · 温哥华': ('America/Vancouver', 'CAD', '+1'),
    '澳大利亚 · 悉尼': ('Australia/Sydney', 'AUD', '+61'), '澳大利亚 · 珀斯': ('Australia/Perth', 'AUD', '+61'),
    '新西兰 · 奥克兰': ('Pacific/Auckland', 'NZD', '+64'), '日本 · 东京': ('Asia/Tokyo', 'JPY', '+81'),
    '韩国 · 首尔': ('Asia/Seoul', 'KRW', '+82'), '新加坡': ('Asia/Singapore', 'SGD', '+65'),
    '马来西亚 · 吉隆坡': ('Asia/Kuala_Lumpur', 'MYR', '+60'), '印度尼西亚 · 雅加达': ('Asia/Jakarta', 'IDR', '+62'),
    '泰国 · 曼谷': ('Asia/Bangkok', 'THB', '+66'), '越南 · 河内': ('Asia/Ho_Chi_Minh', 'VND', '+84'),
    '菲律宾 · 马尼拉': ('Asia/Manila', 'PHP', '+63'), '巴基斯坦 · 卡拉奇': ('Asia/Karachi', 'PKR', '+92'),
    '孟加拉国 · 达卡': ('Asia/Dhaka', 'BDT', '+880'), '阿联酋 · 迪拜': ('Asia/Dubai', 'AED', '+971'),
    '沙特阿拉伯 · 利雅得': ('Asia/Riyadh', 'SAR', '+966'), '土耳其 · 伊斯坦布尔': ('Europe/Istanbul', 'TRY', '+90'),
    '尼日利亚 · 拉各斯': ('Africa/Lagos', 'NGN', '+234'), '肯尼亚 · 内罗毕': ('Africa/Nairobi', 'KES', '+254'),
    '南非 · 约翰内斯堡': ('Africa/Johannesburg', 'ZAR', '+27'), '埃及 · 开罗': ('Africa/Cairo', 'EGP', '+20'),
    '加纳 · 阿克拉': ('Africa/Accra', 'GHS', '+233'), '巴西 · 圣保罗': ('America/Sao_Paulo', 'BRL', '+55'),
    '墨西哥 · 墨西哥城': ('America/Mexico_City', 'MXN', '+52'), '阿根廷 · 布宜诺斯艾利斯': ('America/Argentina/Buenos_Aires', 'ARS', '+54'),
    '俄罗斯 · 莫斯科': ('Europe/Moscow', 'RUB', '+7'), '瑞士 · 苏黎世': ('Europe/Zurich', 'CHF', '+41'),
    '中国香港': ('Asia/Hong_Kong', 'HKD', '+852'), '中国台湾 · 台北': ('Asia/Taipei', 'TWD', '+886'),
}
ROW_COUNT = 13
DEFAULT = [
    '美国 · 纽约', '美国 · 洛杉矶', '印度 · 新德里', '英国 · 伦敦', '德国 · 柏林',
    '阿联酋 · 迪拜', '尼日利亚 · 拉各斯', '肯尼亚 · 内罗毕', '南非 · 约翰内斯堡', '巴西 · 圣保罗',
    '沙特阿拉伯 · 利雅得', '埃及 · 开罗', '加纳 · 阿克拉',
]
CURRENCY_NAMES = {
    'CNY': '人民币', 'USD': '美元', 'INR': '印度卢比', 'GBP': '英镑', 'EUR': '欧元',
    'CAD': '加拿大元', 'AUD': '澳大利亚元', 'NZD': '新西兰元', 'JPY': '日元',
    'KRW': '韩元', 'SGD': '新加坡元', 'MYR': '马来西亚林吉特', 'IDR': '印尼盾',
    'THB': '泰铢', 'VND': '越南盾', 'PHP': '菲律宾比索', 'PKR': '巴基斯坦卢比',
    'BDT': '孟加拉塔卡', 'AED': '阿联酋迪拉姆', 'SAR': '沙特里亚尔', 'TRY': '土耳其里拉',
    'NGN': '尼日利亚奈拉', 'KES': '肯尼亚先令', 'ZAR': '南非兰特', 'EGP': '埃及镑',
    'GHS': '加纳塞地', 'BRL': '巴西雷亚尔', 'MXN': '墨西哥比索', 'ARS': '阿根廷比索',
    'RUB': '俄罗斯卢布', 'CHF': '瑞士法郎', 'HKD': '港元', 'TWD': '新台币',
}
CURRENCY_OPTIONS = [f'{code} {name}' for code, name in CURRENCY_NAMES.items()]
CURRENCY_OPTION_MAP = {code: f'{code} {name}' for code, name in CURRENCY_NAMES.items()}
BG, PANEL, LINE, WHITE, MUTED, BLUE = '#101927', '#182538', '#26374a', '#f2f6fc', '#9aaec3', '#5dd4c6'
COLUMNS = ('国家 / 城市', '国际电话区号', '当地时间', '参考汇率')
COLUMN_WEIGHTS = (5, 2, 3, 5)

def read_json(path, fallback):
    try:
        with path.open('r', encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return fallback

def write_json(path, value):
    temporary = path.with_suffix('.tmp')
    with temporary.open('w', encoding='utf-8') as f:
        json.dump(value, f, ensure_ascii=False, indent=2)
    os.replace(temporary, path)

class Widget:
    def __init__(self, root):
        self.root = root
        self.settings = read_json(SETTINGS, {})
        self.data = read_json(CACHE, {})
        self.busy = False
        self.status_text = ''
        root.title('世界时钟 · 人民币汇率')
        root.configure(bg=BG)
        height = min(900, max(480, root.winfo_screenheight() - 110))
        root.geometry(self.settings.get('geometry', f'800x{height}'))
        root.minsize(720, 450)
        root.attributes('-topmost', bool(self.settings.get('topmost', False)))
        root.protocol('WM_DELETE_WINDOW', self.close)
        style = ttk.Style(root)
        style.theme_use('clam')
        style.configure('Country.TCombobox', fieldbackground=PANEL, background=PANEL, foreground=WHITE,
                        arrowcolor=BLUE, bordercolor=PANEL, lightcolor=PANEL, darkcolor=PANEL,
                        padding=(4, 2), font=('Microsoft YaHei UI', 12))
        style.map('Country.TCombobox', fieldbackground=[('readonly', PANEL)], foreground=[('readonly', WHITE)],
                  selectbackground=[('readonly', PANEL)], selectforeground=[('readonly', WHITE)])
        style.configure('Calc.TCombobox', fieldbackground='#101927', background='#101927', foreground=WHITE,
                        arrowcolor=BLUE, bordercolor=LINE, lightcolor=LINE, darkcolor=LINE,
                        padding=(4, 2), font=('Microsoft YaHei UI', 10))
        style.map('Calc.TCombobox', fieldbackground=[('readonly', '#101927')], foreground=[('readonly', WHITE)],
                  selectbackground=[('readonly', '#101927')], selectforeground=[('readonly', WHITE)])
        root.option_add('*TCombobox*Listbox.background', PANEL)
        root.option_add('*TCombobox*Listbox.foreground', WHITE)
        root.option_add('*TCombobox*Listbox.selectBackground', '#285666')
        root.option_add('*TCombobox*Listbox.font', ('Microsoft YaHei UI', 11))
        header = tk.Frame(root, bg=BG, padx=16, pady=8)
        header.pack(fill='x')
        tk.Label(header, text='WORLD CLOCK', font=('Segoe UI', 9, 'bold'), bg=BG, fg=BLUE).pack(anchor='w')
        tk.Label(header, text='世界时间  ·  人民币汇率', font=('Microsoft YaHei UI', 14, 'bold'), bg=BG, fg=WHITE).pack(anchor='w')
        tk.Label(header, text='选择国家 / 城市  ·  汇率为 1 单位外币换算人民币', font=('Microsoft YaHei UI', 9), bg=BG, fg=MUTED).pack(anchor='w', pady=(2, 0))
        bar = tk.Frame(root, bg=BG, padx=18)
        bar.pack(fill='x')
        for column, (text, weight) in enumerate(zip(COLUMNS, COLUMN_WEIGHTS)):
            bar.columnconfigure(column, weight=weight, uniform='cols')
            anchor = ('w', 'center', 'w', 'e')[column]
            tk.Label(bar, text=text, anchor=anchor, font=('Microsoft YaHei UI', 9), bg=BG, fg=MUTED).grid(row=0, column=column, sticky='ew')
        self.rows = []
        selected = self.settings.get('countries', [])
        if not isinstance(selected, list):
            selected = []
        selected = [c for c in selected if c in COUNTRIES][:ROW_COUNT]
        for c in DEFAULT:
            if len(selected) >= ROW_COUNT:
                break
            if c not in selected:
                selected.append(c)
        panel = tk.Frame(root, bg=BG, padx=14)
        panel.pack(side='top', fill='both', expand=True, pady=(4, 2))
        canvas = tk.Canvas(panel, bg=BG, height=1, highlightthickness=0)
        scroll = ttk.Scrollbar(panel, orient='vertical', command=canvas.yview)
        scroll.pack(side='right', fill='y')
        canvas.pack(side='left', fill='both', expand=True)
        canvas.configure(yscrollcommand=scroll.set)
        body = tk.Frame(canvas, bg=BG)
        window = canvas.create_window(0, 0, window=body, anchor='nw')
        def resize(event):
            h = max(event.height, body.winfo_reqheight())
            canvas.itemconfigure(window, width=event.width, height=h)
            canvas.configure(scrollregion=(0, 0, event.width, h))
        canvas.bind('<Configure>', resize)
        def wheel(event):
            if canvas.yview() != (0.0, 1.0):
                canvas.yview_scroll(-1 if event.delta > 0 else 1, 'units')
            return 'break'
        root.bind_all('<MouseWheel>', wheel)
        for i in range(ROW_COUNT):
            row = tk.Frame(body, bg=PANEL, padx=6, pady=3)
            row.pack(fill='both', expand=True, pady=1)
            for column, weight in enumerate(COLUMN_WEIGHTS):
                row.columnconfigure(column, weight=weight, uniform='cols')
            name = selected[i] if selected[i] in COUNTRIES else DEFAULT[i]
            var = tk.StringVar(value=name)
            combo = ttk.Combobox(row, textvariable=var, values=list(COUNTRIES), state='readonly',
                                 style='Country.TCombobox', font=('Microsoft YaHei UI', 12))
            combo.bind('<MouseWheel>', wheel)
            combo.grid(row=0, column=0, sticky='ew', padx=(0, 5))
            combo.bind('<<ComboboxSelected>>', self.changed)
            phone = tk.Label(row, text=COUNTRIES[name][2], bg=PANEL, fg=BLUE, font=('Segoe UI', 12, 'bold'))
            phone.grid(row=0, column=1, sticky='ew')
            clock = tk.Label(row, text='--:--:--', anchor='w', bg=PANEL, fg=WHITE, font=('Segoe UI', 13, 'bold'))
            clock.grid(row=0, column=2, sticky='ew')
            rate = tk.Label(row, text='汇率加载中', anchor='e', justify='right', bg=PANEL, fg=BLUE, font=('Microsoft YaHei UI', 9))
            rate.grid(row=0, column=3, sticky='ew')
            self.rows.append((var, clock, rate, phone))
        bottom = tk.Frame(root, bg=BG, padx=16, pady=5)
        bottom.pack(fill='x')
        info = tk.Frame(bottom, bg=BG)
        info.pack(fill='x')
        attribution = tk.Label(info, text='Rates By Exchange Rate API', bg=BG, fg=BLUE,
                               cursor='hand2', font=('Segoe UI', 9, 'underline'))
        attribution.pack(side='right')
        attribution.bind('<Button-1>', lambda _: webbrowser.open('https://www.exchangerate-api.com'))
        self.status = tk.Label(info, bg=BG, fg=MUTED, font=('Microsoft YaHei UI', 9), anchor='w', justify='left')
        self.status.pack(fill='x', pady=(0, 4))
        buttons = tk.Frame(bottom, bg=BG)
        buttons.pack(fill='x')
        self.button(buttons, '刷新汇率', self.refresh).pack(side='left')
        self.pin_button = self.button(buttons, '', self.toggle_top)
        self.pin_button.pack(side='left', padx=8)
        self.update_pin_label()
        tk.Label(buttons, text='参考汇率，实际成交价以银行或报价为准', bg=BG, fg=MUTED,
                 font=('Microsoft YaHei UI', 9)).pack(side='right')
        calc_wrap = tk.Frame(root, bg=BG, padx=14)
        calc_wrap.pack(fill='x', pady=(0, 8))
        calc_bar = tk.Frame(calc_wrap, bg=PANEL, padx=10, pady=7, highlightbackground=LINE, highlightthickness=1)
        calc_bar.pack(fill='x')
        tk.Label(calc_bar, text='汇率计算', bg=PANEL, fg=BLUE,
                 font=('Microsoft YaHei UI', 10, 'bold')).pack(side='left', padx=(0, 8))
        self.calc_amount_var = tk.StringVar(value=str(self.settings.get('calc_amount', '100')))
        self.calc_amount_var.trace_add('write', self.on_calc_change)
        amount_entry = tk.Entry(
            calc_bar, textvariable=self.calc_amount_var, width=10, bg='#101927', fg=WHITE,
            insertbackground=WHITE, relief='flat', justify='right',
            highlightbackground=LINE, highlightcolor=BLUE, highlightthickness=1,
            font=('Segoe UI', 11, 'bold')
        )
        amount_entry.pack(side='left', ipady=2, padx=(0, 6))
        saved_from = self.settings.get('calc_from', 'USD')
        if saved_from not in CURRENCY_OPTION_MAP:
            saved_from = 'USD'
        saved_to = self.settings.get('calc_to', 'CNY')
        if saved_to not in CURRENCY_OPTION_MAP:
            saved_to = 'CNY'
        self.calc_from_var = tk.StringVar(value=CURRENCY_OPTION_MAP[saved_from])
        self.calc_to_var = tk.StringVar(value=CURRENCY_OPTION_MAP[saved_to])
        from_combo = ttk.Combobox(
            calc_bar, textvariable=self.calc_from_var, values=CURRENCY_OPTIONS,
            state='readonly', style='Calc.TCombobox', width=13, font=('Microsoft YaHei UI', 10)
        )
        from_combo.pack(side='left')
        from_combo.bind('<<ComboboxSelected>>', self.on_calc_unit_change)
        swap_btn = tk.Button(
            calc_bar, text='⇄', command=self.swap_calc_units, bg='#263a4b', fg=BLUE,
            activebackground='#37576a', activeforeground=WHITE, relief='flat',
            padx=6, pady=1, font=('Segoe UI', 10, 'bold'), cursor='hand2'
        )
        swap_btn.pack(side='left', padx=5)
        to_combo = ttk.Combobox(
            calc_bar, textvariable=self.calc_to_var, values=CURRENCY_OPTIONS,
            state='readonly', style='Calc.TCombobox', width=13, font=('Microsoft YaHei UI', 10)
        )
        to_combo.pack(side='left')
        to_combo.bind('<<ComboboxSelected>>', self.on_calc_unit_change)
        self.calc_result = tk.Label(
            calc_bar, text='= --', bg=PANEL, fg=BLUE, anchor='e',
            font=('Segoe UI', 11, 'bold')
        )
        self.calc_result.pack(side='right', fill='x', expand=True, padx=(8, 0))
        self.render_rates()
        self.tick()
        self.refresh(auto=True)
        self.root.after(60 * 60 * 1000, self.periodic)

    def button(self, parent, text, command):
        return tk.Button(parent, text=text, command=command, bg='#263a4b', fg=WHITE, activebackground='#37576a',
                         activeforeground=WHITE, relief='flat', padx=10, pady=3, font=('Microsoft YaHei UI', 10), cursor='hand2')

    def tick(self):
        self.tick_now()
        self.root.after(1000, self.tick)

    def render_rates(self):
        rates = self.data.get('rates', {}) if isinstance(self.data, dict) else {}
        for var, _, label, _ in self.rows:
            code = COUNTRIES[var.get()][1]
            currency_name = CURRENCY_NAMES.get(code, code)
            try:
                value = 1 if code == 'CNY' else 1 / float(rates[code])
                label.config(text=f'{currency_name} {code} → 人民币 CNY\n1 {code} = ¥{value:.4f}')
            except (KeyError, ValueError, TypeError, ZeroDivisionError):
                label.config(text=f'{currency_name} {code} → 人民币 CNY\n暂无汇率')
        stamp = self.data.get('time_last_update_utc') if isinstance(self.data, dict) else None
        if stamp:
            try:
                stamp = parsedate_to_datetime(stamp).astimezone().strftime('%Y-%m-%d %H:%M')
            except (ValueError, TypeError):
                pass
            label = f'数据时间：{stamp}（本机时间）'
        else:
            label = '尚无汇率数据，请检查网络后刷新'
        self.status.config(text=label + (f'  ·  {self.status_text}' if self.status_text else ''))
        self.calculate_fx()

    def get_calc_code(self, var):
        text = var.get().strip()
        return text.split(' ', 1)[0] if text else 'CNY'

    def on_calc_change(self, *_args):
        self.calculate_fx()

    def on_calc_unit_change(self, _event=None):
        self.calculate_fx()
        self.save()

    def swap_calc_units(self):
        src = self.calc_from_var.get()
        dst = self.calc_to_var.get()
        self.calc_from_var.set(dst)
        self.calc_to_var.set(src)
        self.calculate_fx()
        self.save()

    def calculate_fx(self):
        raw = self.calc_amount_var.get().strip().replace(',', '')
        if not raw:
            self.calc_result.config(text='= --', fg=MUTED)
            return
        try:
            amount = float(raw)
        except ValueError:
            self.calc_result.config(text='请输入数字', fg='#f28b82')
            return
        rates = self.data.get('rates', {}) if isinstance(self.data, dict) else {}
        from_code = self.get_calc_code(self.calc_from_var)
        to_code = self.get_calc_code(self.calc_to_var)
        try:
            rate_from = 1.0 if from_code == 'CNY' else float(rates[from_code])
            rate_to = 1.0 if to_code == 'CNY' else float(rates[to_code])
            result = amount * (rate_to / rate_from)
            abs_res = abs(result)
            if abs_res >= 1 or abs_res == 0:
                formatted = f'{result:,.2f}'
            elif abs_res >= 0.01:
                formatted = f'{result:,.4f}'
            else:
                formatted = f'{result:,.6f}'
            self.calc_result.config(text=f'= {formatted} {to_code}', fg=BLUE)
        except (KeyError, ValueError, TypeError, ZeroDivisionError):
            self.calc_result.config(text='暂无汇率', fg=MUTED)

    def refresh(self, auto=False):
        if auto and (self.data.get('time_next_update_unix') or 0) > time.time():
            return
        if self.busy:
            return
        self.busy = True
        self.status_text = '正在更新'
        self.render_rates()
        def fetch():
            try:
                req = Request(API, headers={'User-Agent': 'WorldClockRMB/1.0'})
                with urlopen(req, timeout=20) as response:
                    result = json.load(response)
                if result.get('result') != 'success' or result.get('base_code') != 'CNY' or not isinstance(result.get('rates'), dict):
                    raise ValueError('invalid exchange data')
                write_json(CACHE, result)
                self.root.after(0, lambda: self.finish_refresh(result, ''))
            except Exception:
                self.root.after(0, lambda: self.finish_refresh(None, '更新失败，显示缓存' if self.data else '更新失败'))
        threading.Thread(target=fetch, daemon=True).start()

    def finish_refresh(self, result, status):
        self.busy = False
        if result is not None:
            self.data = result
        self.status_text = status
        self.render_rates()

    def periodic(self):
        self.refresh(auto=True)
        self.root.after(60 * 60 * 1000, self.periodic)

    def changed(self, _event=None):
        for var, _, _, phone in self.rows:
            phone.config(text=COUNTRIES[var.get()][2])
        self.save()
        self.render_rates()
        self.tick_now()

    def tick_now(self):
        now = datetime.now(timezone.utc)
        for var, clock, _, _ in self.rows:
            try:
                clock.config(text=now.astimezone(ZoneInfo(COUNTRIES[var.get()][0])).strftime('%H:%M:%S'))
            except Exception:
                clock.config(text='时区不可用')

    def toggle_top(self):
        self.root.attributes('-topmost', not bool(self.root.attributes('-topmost')))
        self.update_pin_label()
        self.save()

    def update_pin_label(self):
        self.pin_button.config(text='取消置顶' if self.root.attributes('-topmost') else '窗口置顶')

    def save(self):
        self.settings = {
            'countries': [var.get() for var, _, _, _ in self.rows],
            'geometry': self.root.geometry(),
            'topmost': bool(self.root.attributes('-topmost')),
            'calc_amount': self.calc_amount_var.get().strip(),
            'calc_from': self.get_calc_code(self.calc_from_var),
            'calc_to': self.get_calc_code(self.calc_to_var),
        }
        write_json(SETTINGS, self.settings)

    def close(self):
        self.save()
        self.root.destroy()

if __name__ == '__main__':
    Widget(tk.Tk()).root.mainloop()
