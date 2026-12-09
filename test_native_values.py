"""Offline unit tests of the native value oracle, not tests of mlcroissant."""
from runtime import *
from project_native import project_native
from native_values import verify_records
import csv, io, zipfile, re, copy
from PIL import Image
cases=0
for name,p in [('iris',ROOT/'examples/iris.adc.jsonld'),('text',ROOT/'examples/text.adc.jsonld'),('digits',ROOT/'examples/digits.adc.jsonld')]:
 doc,_=project_native(parse_card(p))
 for rs in doc['recordSet']:
  if name=='digits':
   with zipfile.ZipFile(ROOT/'datasets/digits.zip') as z:
    records=[{'filename':k,'image':z.read(k),'label':re.fullmatch(r'digit_([0-9])_[0-9]{4}\.png',Path(k).name).group(1)} for k in z.namelist()]
  else:
   path=F/'iris.csv' if name=='iris' else ROOT/'datasets'/f'text-{rs["name"]}.csv'
   with path.open(encoding='utf-8',newline='') as f:records=list(csv.DictReader(f))
  verify_records(name,rs,records,ROOT);cases+=1
  changed=copy.copy(records);changed[0]=dict(changed[0]);k='label' if name=='digits' else 'species' if name=='iris' else 'text';changed[0][k]='wrong'
  try:verify_records(name,rs,changed,ROOT)
  except AssertionError:cases+=1
  else:raise AssertionError('Oracle accepted changed record')
print(f'{cases} oracle tests passed (synthetic loader-output inputs from the actual data; not native loading).')
