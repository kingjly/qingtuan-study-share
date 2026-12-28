"""Topic-specific middle steps, separate from the closing explanation."""
from pathlib import Path
def parse():
    table={}
    for row in Path(__file__).with_name('texts').joinpath('scaffolds.psv').read_text(encoding='utf8').splitlines():
        if not row.strip():continue
        key,a,b=row.split('|')
        assert a and b and key not in table,key
        table[key]=(a,b)
    return table
HINTS=parse()

