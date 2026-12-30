"""Recreate the browser casefold map using the pinned Python UCD (15.0.0)."""
import json, unicodedata
from pathlib import Path
assert unicodedata.unidata_version == '15.0.0'
m={c:c.casefold() for x in range(0x110000) if (c:=chr(x)).casefold()!=c}
path=Path(__file__).resolve().parents[1]/'dist/casefold.js'
path.write_text('// Generated from Python Unicode '+unicodedata.unidata_version+' casefold mappings.\nself.CASEFOLD='+json.dumps(m,ensure_ascii=True,separators=(',',':'))+';\n')
