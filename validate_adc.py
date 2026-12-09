"""Three-stage ADC conformance gate. Not a data integrity or trust decision."""
import argparse,json,sys
from runtime import F,Graph,unique,consistency,Invalid
from preflight_erratum import parse_candidate

def validate_doc(doc):
    try:g=parse_candidate(doc)
    except Exception as e:return {'status':'FAIL','stage':'document','detail':str(e)}
    try:from pyshacl import validate
    except ImportError:return {'status':'BLOCKED','stage':'SHACL','detail':'pyshacl not installed; normative conformance not evaluated'}
    try:
        ok,_,report=validate(g,shacl_graph=Graph().parse(F/'adc-shapes.ttl',format='turtle'),inference='none',meta_shacl=True,advanced=False,allow_infos=False,allow_warnings=False,do_owl_imports=False)
    except Exception as e:return {'status':'BLOCKED','stage':'SHACL','detail':str(e)}
    if not ok:return {'status':'FAIL','stage':'SHACL','detail':report}
    errors=consistency(g)
    return {'status':'FAIL','stage':'consistency','detail':errors} if errors else {'status':'PASS','stage':'all three','detail':'Document, SHACL and additional consistency checks passed'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('card');a=p.parse_args()
    try:
        with open(a.card,encoding='utf-8') as f:doc=json.load(f,object_pairs_hook=unique,parse_constant=lambda v: (_ for _ in ()).throw(Invalid('Non-JSON number')))
        r=validate_doc(doc)
    except Exception as e:r={'status':'FAIL','stage':'document','detail':str(e)}
    print(json.dumps(r,indent=2));return {'PASS':0,'FAIL':1,'BLOCKED':2}[r['status']]
if __name__=='__main__':sys.exit(main())
