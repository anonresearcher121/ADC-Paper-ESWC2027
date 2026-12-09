"""Dataset-rooted Croissant candidate projection. Native loader validation remains distinct."""
from runtime import *
# Appendix 1 context (Croissant 1.1); default language disabled to preserve ADC plain literals.
NATIVE={'@language':None,'@vocab':CTX['sc'],'sc':CTX['sc'],'cr':CTX['cr'],'rai':'http://mlcommons.org/croissant/RAI/','dct':CTX['dct'],'prov':CTX['prov'],'xsd':CTX['xsd']}
for k in 'annotation arrayShape citeAs column containedIn equivalentProperty excludes extract field fileProperty fileObject fileSet format includes isArray isLiveDataset jsonPath key md5 parentField recordSet references regex readLines sdVersion separator source subField transform unArchive value'.split():NATIVE[k]='cr:'+k
NATIVE.update({'data':{'@id':'cr:data','@type':'@json'},'examples':{'@id':'cr:examples','@type':'@json'},'dataType':{'@id':'cr:dataType','@type':'@vocab'},'conformsTo':'dct:conformsTo'})
SC_FIELDS={'name','description','license','url','creator','datePublished','version','distribution','contentUrl','contentSize','encodingFormat','sha256','sameAs','keywords','publisher'}
CR_FIELDS={k for k,v in NATIVE.items() if isinstance(v,str) and v.startswith('cr:')}|{'dataType','data','examples'}
EXPAND={'distribution','recordSet','field','subField','annotation','source','extract','transform','creator','publisher'}
ALWAYS_ARRAY={'distribution','recordSet','field','subField','annotation'}
URLS={'url','license','contentUrl','sameAs'}
def compact(iri):
 for p in ['sc','cr','dct','prov','xsd']:
  if str(iri).startswith(CTX[p]):return p+':'+str(iri)[len(CTX[p]):]
 return str(iri)
def project(g,local_base=None):
 card=next(g.subjects(RDF.type,adc.AgenticDataCard));ds=one(g,card,adc.dataset);missing=[];seen=set()
 def obj(n,root=False):
  if n in seen:return {'@id':str(n)}
  seen.add(n);result={} if isinstance(n,BNode) else {'@id':str(n)}
  typ=[compact(t) for t in g.objects(n,RDF.type) if str(t).startswith((CTX['sc'],CTX['cr']))];
  if root:typ=['sc:Dataset']
  if typ:result['@type']=typ[0] if len(typ)==1 else typ
  for pred in sorted(set(g.predicates(n)),key=str):
   p=compact(pred);prefix,_,k=p.partition(':')
   if not ((prefix=='sc' and k in SC_FIELDS) or (prefix=='cr' and k in CR_FIELDS)):continue
   vals=[]
   for v in sorted(g.objects(n,pred),key=str):
    if isinstance(v,Literal):
     if v.language:out={'@value':str(v),'@language':v.language}
     elif k=='datePublished':out=str(v)
     elif v.datatype and v.datatype!=XSD.string:out=v.toPython() if isinstance(v.toPython(),(bool,int,float)) else str(v)
     else:out=str(v)
    elif k=='dataType':out=compact(v)
    elif k in URLS:
     out=str(v)
     if k=='contentUrl' and local_base:out=local_base.get(out,out)
    elif k in EXPAND or isinstance(v,BNode):out=obj(v)
    elif k=='equivalentProperty':out=compact(v)
    else:out={'@id':str(v)}
    vals.append(out)
   if vals:result[k]=vals if k in ALWAYS_ARRAY or len(vals)>1 else vals[0]
  return result
 out=obj(ds,True);out={'@context':NATIVE,**out}
 for key,pred in [('name',dct.title),('description',dct.description),('license',dct.license),('version',dcat.version)]:
  if key not in out:
   vals=list(g.objects(ds,pred));
   if len(vals)==1:out[key]=str(vals[0])
 for k in ['name','description','license','url','creator','datePublished','distribution','recordSet']:
  if not out.get(k):missing.append(k)
 # Declaration is used only on a candidate with required top-level fields; not native certification.
 if not missing:out['conformsTo']='http://mlcommons.org/croissant/1.1'
 return out,missing
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('card');p.add_argument('output');a=p.parse_args();out,missing=project(parse_card(a.card));Path(a.output).write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n');print('Candidate projection; missing prerequisites:',missing)
