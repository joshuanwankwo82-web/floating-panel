"""Refresh compact official Google name indexes and the offline template symbols."""
from concurrent.futures import ThreadPoolExecutor
import json
from urllib.request import urlopen
from google_assets import ASSETS, normalize_symbol, symbol_url

MATERIAL='https://raw.githubusercontent.com/google/material-design-icons/master/'
ALIASES={
    'bell':'notifications','x':'close','panel-left':'left_panel_open','panel-left-close':'left_panel_close',
    'chevron-left':'chevron_left','chevron-right':'chevron_right','chevron-down':'expand_more','toggle-left':'toggle_off',
    'search':'search','menu':'menu','arrow-left':'arrow_back','arrow-right':'arrow_forward','arrow-up-right':'north_east',
    'house':'home','mail':'mail','chart-no-axes-column':'bar_chart','settings':'settings','ellipsis':'more_horiz',
    'plus':'add','loader-circle':'progress_activity','square':'check_box_outline_blank','layout-dashboard':'dashboard',
    'users':'group','package':'inventory_2','activity':'monitor_heart','credit-card':'credit_card','circle-question-mark':'help',
    'folder':'folder','pin':'push_pin','server':'dns','database':'database','zap':'bolt','sparkles':'auto_awesome',
    'panels-top-left':'space_dashboard','circle-check':'check_circle',
}


def fetch(url):
    with urlopen(url,timeout=25) as r:return r.read().decode('utf-8')


def save(name,data):
    (ASSETS/name).write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf-8')


def main():
    raw=fetch('https://fonts.google.com/metadata/fonts')
    fonts=json.loads(raw[raw.index('{'):])['familyMetadataList']
    save('google-fonts-index.json',{f['family']:list(f['fonts']) for f in fonts if f.get('isOpenSource',True) and f.get('fonts')})
    names=set(line.split()[0] for line in fetch(MATERIAL+'variablefont/MaterialSymbolsOutlined%5BFILL,GRAD,opsz,wght%5D.codepoints').splitlines() if line.strip())
    save('material-symbol-names.json',sorted(names))
    unique=sorted(set(ALIASES.values()))
    def one(name):
        data=fetch(symbol_url(name))
        try:return name,normalize_symbol(data)
        except Exception as e:raise RuntimeError(f"{name}: {data[:170]}") from e
    with ThreadPoolExecutor(max_workers=8) as pool:geo=dict(pool.map(one,unique))
    save('material-template-symbols.json',dict(sorted({**geo,**{alias:geo[name] for alias,name in ALIASES.items()}}.items())))
    (ASSETS/'MATERIAL-SYMBOLS-LICENSE.txt').write_text(fetch(MATERIAL+'LICENSE'),encoding='utf-8')
    print(f'{len(fonts)} Google font metadata entries, {len(names)} Material Symbol names, {len(unique)} offline template symbols')


if __name__=='__main__':main()
