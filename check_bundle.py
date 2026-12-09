"""Check immutable bundled artefacts against their published SHA-256 manifest."""
from pathlib import Path
import hashlib,sys
ROOT=Path(__file__).resolve().parent

def main():
    count=0;bad=[]
    for line in (ROOT/'MANIFEST.sha256').read_text(encoding='utf-8').splitlines():
        expected,rel=line.split('  ',1);p=(ROOT/rel).resolve();count+=1
        if not p.is_relative_to(ROOT) or not p.is_file():bad.append(rel+' (missing/unsafe)');continue
        if hashlib.sha256(p.read_bytes()).hexdigest()!=expected:bad.append(rel+' (digest mismatch)')
    print(f'{count-len(bad)}/{count} immutable artefacts verified');print('\n'.join(bad)) if bad else None
    return bool(bad)
if __name__=='__main__':sys.exit(main())
