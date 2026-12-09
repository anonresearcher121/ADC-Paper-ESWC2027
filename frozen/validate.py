"""ADC v0.2 preflight and normative SHACL runner; offline by default."""
from pathlib import Path
import argparse,json,re,sys
from rdflib import Graph, Namespace, RDF, Literal, URIRef, XSD
ROOT=Path(__file__).parent
CTX=json.loads((ROOT/'context.json').read_text())
adc=Namespace(CTX['adc']); dqv=Namespace(CTX['dqv']); sc=Namespace(CTX['sc']); dct=Namespace(CTX['dct']); dcat=Namespace(CTX['dcat'])
class InvalidADC(ValueError):pass
def unique(pairs):
 obj={}
 for k,v in pairs:
  if k in obj:raise InvalidADC(f'Duplicate JSON key: {k}')
  obj[k]=v
 return obj
def parse_card(path):
 return parse_document(json.loads(Path(path).read_text(),object_pairs_hook=unique,parse_constant=lambda s: (_ for _ in ()).throw(InvalidADC('Non-JSON number: '+s))))
def parse_document(doc):
 if not isinstance(doc,dict) or set(doc)!={'@context','@graph'} or not isinstance(doc['@graph'],list) or not all(isinstance(n,dict) for n in doc['@graph']):raise InvalidADC('Expected root inline @context and @graph array of node objects')
 ctx=doc['@context']
 if not isinstance(ctx,dict):raise InvalidADC('Inline prefix context required; no remote contexts')
 for k,v in ctx.items():
  if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]*',k) or not isinstance(v,str) or not re.match(r'^(https?://[^\s]+|urn:[^\s]+)[/#:]$',v):raise InvalidADC('Context must contain only absolute prefix namespaces: '+k)
  if k in CTX and v!=CTX[k]:raise InvalidADC('Reserved namespace redefined: '+k)
 if ctx.get('adc')!=CTX['adc']:raise InvalidADC('ADC prefix missing or incorrect')
 def iri(x,blank=True):
  if not isinstance(x,str) or any(c.isspace() for c in x):return False
  if blank and re.fullmatch(r'_:[A-Za-z0-9_][A-Za-z0-9_.-]*',x):return True
  if re.match(r'^(https?://[^/\s]+|urn:[^\s]+)',x):return True
  a,sep,b=x.partition(':');return bool(sep and a in ctx and b)
 def walk(x):
  if isinstance(x,list):
   for v in x:walk(v)
  elif isinstance(x,dict):
   for k,v in x.items():
    if k=='@id':
     if not iri(v):raise InvalidADC('Relative or invalid resource identifier: '+str(v))
    elif k=='@type':
     if not all(iri(z,False) for z in (v if isinstance(v,list) else [v])):raise InvalidADC('Invalid type IRI')
    elif k in ('@value','@language','@list','@set'):walk(v)
    elif k.startswith('@') or not iri(k,False):raise InvalidADC('Unrecognised key or nested JSON-LD context/graph: '+k)
    else:walk(v)
 for n in doc['@graph']:walk(n)
 g=Graph().parse(data=json.dumps(doc,allow_nan=False),format='json-ld')
 if len(set(g.subjects(RDF.type,adc.AgenticDataCard)))!=1:raise InvalidADC('Exactly one explicit ADC envelope required')
 for c in g.subjects(RDF.type,adc.AgenticDataCard):
  if (c,adc.dataset,c) in g:raise InvalidADC('Card and dataset identifiers must differ')
 # Reject ill-typed known RDF literals even where an optional field is not in a shape.
 for v in g.objects():
  if isinstance(v,Literal) and getattr(v,'ill_typed',False):raise InvalidADC('Ill-typed RDF literal: '+str(v))
 return g

def consistency(g):
 errors=[]
 for target,m in g.subject_objects(dqv.hasQualityMeasurement):
  if set(g.objects(m,dqv.computedOn))!={target}:errors.append('DQV link/target mismatch: '+str(m))
 for m in g.subjects(RDF.type,dqv.QualityMeasurement):
  for metric in g.objects(m,dqv.isMeasurementOf):
   for dt in g.objects(metric,dqv.expectedDataType):
    for value in g.objects(m,dqv.value):
     if isinstance(value,Literal) and (value.datatype or (RDF.langString if value.language else XSD.string))!=dt:errors.append('DQV value differs from declared expectedDataType: '+str(m))
 return errors

def main():
 p=argparse.ArgumentParser();p.add_argument('card');a=p.parse_args()
 try:g=parse_card(a.card)
 except Exception as e:print('Preflight FAIL:',e);return 1
 errors=consistency(g)
 if errors:print('\n'.join(errors));return 1
 try:from pyshacl import validate
 except ImportError:print('NOT EVALUATED: install pyshacl to execute normative SHACL validation');return 2
 try:
  shapes=Graph().parse(ROOT/'adc-shapes.ttl',format='turtle'); ok,_,report=validate(g,shacl_graph=shapes,inference='none',meta_shacl=True,advanced=False,allow_infos=False,allow_warnings=False,do_owl_imports=False)
 except Exception as e:print('VALIDATION ERROR:',e);return 2
 print(report);return 0 if ok else 1
if __name__=='__main__':sys.exit(main())
