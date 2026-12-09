"""Check every loaded record against the bundled bytes; fail on unsupported output."""
import csv, io, zipfile, re
from collections import Counter
from pathlib import PurePosixPath
import numpy as np
from PIL import Image

def text(v):
    return v.decode('utf-8') if isinstance(v,(bytes,bytearray,np.bytes_)) else str(v)

def field_value(record, field):
    fid=field['@id']; name=field['name']
    matches=[v for k,v in record.items() if str(k) in (fid,name) or str(k).endswith('/'+fid.rsplit('/',1)[-1])]
    if len(matches)!=1: raise AssertionError(f'Expected exactly one value for {fid}, got keys {list(record)}')
    return matches[0]

def verify_records(name, rs, records, root):
    fields=rs['field']; names=[f['name'] for f in fields]
    loaded=[dict(zip(names,[field_value(r,f) for f in fields])) for r in records]
    if name=='digits':
        with zipfile.ZipFile(root/'datasets/digits.zip') as z:
            expected={PurePosixPath(k).name:k for k in z.namelist() if k.endswith('.png')}
            seen=set()
            for r in loaded:
                fname=PurePosixPath(text(r['filename']).replace('\\','/')).name
                if fname in seen or fname not in expected: raise AssertionError(f'Unexpected or duplicate filename {fname}')
                seen.add(fname)
                label=re.fullmatch(r'digit_([0-9])_[0-9]{4}\.png',fname).group(1)
                if text(r['label'])!=label: raise AssertionError(f'Label mismatch: {fname}: {r["label"]!r}')
                image=r['image']
                if isinstance(image,(bytes,bytearray,memoryview)):
                    with Image.open(io.BytesIO(bytes(image))) as im: actual=np.array(im)
                elif isinstance(image,(Image.Image,np.ndarray)): actual=np.array(image)
                else: raise AssertionError(f'Unsupported native image representation {type(image).__name__}')
                with Image.open(io.BytesIO(z.read(expected[fname]))) as im: wanted=np.array(im)
                if not np.array_equal(actual,wanted): raise AssertionError(f'Pixel mismatch: {fname}')
            if seen!=set(expected):raise AssertionError('Incomplete image membership')
    else:
        p=root/'frozen/iris.csv' if name=='iris' else root/'datasets'/f'text-{rs["name"]}.csv'
        with p.open(encoding='utf-8',newline='') as f: expected=list(csv.DictReader(f))
        def row(r):return tuple(float(r[k]) if name=='iris' and k!='species' else text(r[k]) for k in names)
        if Counter(map(row,loaded))!=Counter(map(row,expected)):raise AssertionError(f'Native record values differ from bundled CSV: {name}/{rs["name"]}')
