"""Offline smoke tests. Run with a graphical desktop."""
import os
import tempfile
from unittest.mock import patch

def main():
    with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, LOCALAPPDATA=folder):
        import widget as w
        for zone, code, prefix in w.COUNTRIES.values():
            w.ZoneInfo(zone)
            assert code in w.CURRENCY_NAMES and prefix.startswith('+')
        root = w.tk.Tk()
        root.withdraw()
        with patch.object(w.Widget, 'refresh'):
            app = w.Widget(root)
        assert len(app.rows) == 13
        assert all(':' in row[1]['text'] for row in app.rows)
        app.rows[0][0].set('印度 · 新德里')
        app.changed()
        assert app.rows[0][3]['text'] == '+91'
        app.finish_refresh({'rates': {'USD': 0.125}}, '')
        assert app.calc_result['text'] == '= 800.00 CNY'
        app.swap_calc_units()
        assert app.calc_result['text'] == '= 12.50 USD'
        app.finish_refresh(None, 'offline')
        assert app.calc_result['text'] == '= 12.50 USD'
        app.close()
        assert w.read_json(w.SETTINGS, {})['countries'][0] == '印度 · 新德里'
        print('OK', len(w.COUNTRIES), len(w.CURRENCY_NAMES))

if __name__ == '__main__':
    main()
