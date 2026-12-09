"""Run offline tests and optional native gates. No network by default; test failures recorded."""
from runtime import *
from project import project
from preflight_erratum import parse_candidate
from decimal import Decimal
from rdflib.compare import isomorphic
from PIL import Image
import numpy as np, sklearn, csv, io, zipfile, copy, tempfile, subprocess, platform, importlib.metadata as md, fnmatch
from collections import Counter
# Importing the unchanged WP1 smoke suite reruns the original tests.
from smoke_test import inspect
D=ROOT/'datasets'; R=ROOT/'results'; P=ROOT/'projections';R.mkdir(exist_ok=True);P.mkdir(exist_ok=True)
rows=[]; metrics=[];graphs={};shape=Graph().parse(F/'adc-shapes.ttl',format='turtle')
try:from pyshacl import validate as shacl_validate
except ImportError:shacl_validate=None

def check(group,name,expected,fun):
 try:
  observed=fun();status='PASS' if observed==expected else 'FAIL';detail=''
 except Exception as e:observed=None;status='FAIL';detail=f'{type(e).__name__}: {e}'
 rows.append(dict(group=group,test=name,expected=str(expected),observed=str(observed),status=status,detail=detail));print(f'{status:7} {group} | {name} | {observed} {detail}')
def blocked(group,name,detail):rows.append(dict(group=group,test=name,expected='native execution',observed='not evaluated',status='BLOCKED',detail=detail));print('BLOCKED',group,name,detail)
def native(group,name,g,expected):
 if shacl_validate is None:blocked(group,name,'pyshacl unavailable');return
 def run():
  ok,report,txt=shacl_validate(g,shacl_graph=shape,inference='none',meta_shacl=True,advanced=False,allow_infos=False,allow_warnings=False,do_owl_imports=False);(R/('shacl-'+re.sub(r'[^\w-]','_',name)+'.txt')).write_text(txt);return bool(ok)
 check(group,name,expected,run)
paths={'empty':F/'adc-empty.jsonld','minimal':F/'adc-minimal.jsonld','composite':F/'adc-composite-example.jsonld','iris':ROOT/'examples/iris.adc.jsonld','digits':ROOT/'examples/digits.adc.jsonld','text':ROOT/'examples/text.adc.jsonld'}
for name,path in paths.items():
 g=parse_candidate(json.loads(path.read_text(encoding='utf-8'),object_pairs_hook=unique));graphs[name]=g;expected=name!='empty'
 check('2.1 profile inspection',name,expected,lambda:not inspect(g));check('2.2 RDF',name+' Turtle round trip',True,lambda:isomorphic(g,Graph().parse(data=g.serialize(format='turtle'),format='turtle')));native('2.1 native SHACL',name,g,expected)
 if name!='empty':check('2.1 preflight E1',name,True,lambda:bool(parse_candidate(json.loads(path.read_text(encoding='utf-8')))))
# Graph mutations, including positive well-formed false assertion and unknown optional metadata.
g=graphs['iris']; ds=one(g,next(g.subjects(RDF.type,adc.AgenticDataCard)),adc.dataset);card=next(g.subjects(RDF.type,adc.AgenticDataCard));m=next(g.subjects(RDF.type,dqv.QualityMeasurement));a=next(g.objects(card,adc.assessment));fi=next(g.subjects(RDF.type,cr.FileObject));rec=next(g.objects(ds,cr.recordSet));field_node=next(g.objects(rec,cr.field))
mutations=[('missing title',lambda x:x.remove((ds,dct.title,None)),False),('missing creator',lambda x:x.remove((card,dct.creator,None)),False),('conflicting alias',lambda x:x.set((ds,sc.name,Literal('wrong'))),False),('untyped dangling recordset',lambda x:x.add((ds,cr.recordSet,URIRef('urn:untyped'))),False),('missing annotation target',lambda x:x.remove((a,oa.hasTarget,None)),False),('wrong measurement value kind',lambda x:x.set((m,dqv.value,URIRef('urn:value'))),False),('malformed file digest',lambda x:x.set((fi,sc.sha256,Literal('bad'))),False),('literal credential',lambda x:x.add((card,adc.credential,Literal('bad'))),False),('literal ODRL policy',lambda x:x.add((ds,odrl.hasPolicy,Literal('bad'))),False),('well-formed false value',lambda x:x.set((m,dqv.value,Literal('0.123',datatype=XSD.decimal))),True),('unknown optional evidence IRI',lambda x:x.add((a,prov.wasDerivedFrom,URIRef('urn:unknown-evidence'))),True),('open extra predicate',lambda x:x.add((ds,URIRef('urn:external:field'),Literal('additional metadata'))),True)]
for name,mut,expected in mutations:
 h=Graph();h+=g;mut(h);check('2.1 profile inspection',name,expected,lambda:not inspect(h));native('2.1 native SHACL',name,h,expected)
# Cross-check non-SHACL normative consistency rules separately.
for name,mut in [('wrong datatype',lambda x:x.set((m,dqv.value,Literal('wrong')))),('wrong target',lambda x:x.set((m,dqv.computedOn,ds)))]:
 h=Graph();h+=g;mut(h);check('2.1 consistency',name,True,lambda:bool(consistency(h)))
# A native contained-in file path is incompatible with frozen ADC FileShape, even though Croissant supports it.
h=Graph();h+=g;h.set((fi,sc.contentUrl,Literal('iris.csv')));h.add((fi,cr.containedIn,URIRef('urn:archive')));check('2.2 profile limitation','native archive-relative contentUrl rejected by frozen profile',True,lambda:bool(inspect(h)))
# Actual malformed JSON-LD accepted by frozen parser; proposed E1 catches it.
base=json.loads(paths['minimal'].read_text())
for name,v in [('mixed value and id',{'@id':'urn:test','@value':'ignored'}),('both language and datatype',{'@value':'x','@language':'en','@type':'xsd:string'}),('set with property',{'@set':['x'],'dct:title':'extra'})]:
 doc=copy.deepcopy(base);doc['@graph'][1]['dct:alternative']=v
 def rejects(fn):
  try:fn(doc);return False
  except Exception:return True
 observed=rejects(parse_document);print(f'HISTORICAL 2.1 frozen parser | {name} | rejects={observed} (informational only)');check('2.1 proposed E1',name,True,lambda:rejects(parse_candidate))
# SPARQL queries across standard predicates. Record independent expected counts.
queries={'dataset title':'SELECT ?v WHERE { ?c adc:dataset ?d . ?d dct:title ?v }','record sets':'SELECT DISTINCT ?r WHERE { ?c adc:dataset ?d . ?d cr:recordSet ?r }','assessments':'SELECT DISTINCT ?a WHERE { ?c adc:assessment ?a . ?a oa:hasTarget ?t ; dct:creator ?author }','measurements':'SELECT DISTINCT ?m WHERE { ?m a dqv:QualityMeasurement ; dqv:computedOn ?t ; dqv:isMeasurementOf ?metric ; dqv:value ?value }','credential links':'SELECT DISTINCT ?v WHERE { ?c adc:credential ?v }','source-specific sets':'SELECT DISTINCT ?r ?s WHERE { ?c adc:dataset ?d . ?d cr:recordSet ?r . ?r prov:wasDerivedFrom ?s }','usage policies':'SELECT DISTINCT ?p WHERE { ?r odrl:hasPolicy ?p }'}
expected_counts={'minimal':[1,0,0,0,0,0,0],'composite':[1,2,0,0,0,2,0],'iris':[1,1,4,3,1,0,1],'digits':[1,1,3,2,1,1,1],'text':[1,2,3,4,3,2,2]}
qout=[]
for name,expected in expected_counts.items():
 for (label,q),cnt in zip(queries.items(),expected):
  result=list(graphs[name].query(q,initNs=N));qout.append({'card':name,'query':label,'rows':[[str(v) for v in r] for r in result]});check('2.2 SPARQL',name+' '+label,cnt,lambda:len(result))
(R/'queries.json').write_text(json.dumps({'queries':queries,'results':qout},indent=2))
# Native projection candidate checks and actual byte extraction based on candidate definitions.
def load_csv(b):
 r=csv.DictReader(io.StringIO(b.decode('utf-8')));return list(r),r.fieldnames

def verify_projection(name,g):
 out,missing=project(g);(P/(name+'.croissant.json')).write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n');return out,missing
for name in ['minimal','composite','iris','digits','text']:
 out,missing=verify_projection(name,graphs[name]);expected=name in {'iris','digits','text'};check('2.2 projection',name+' top-level candidate completeness',expected,lambda:not missing)
 if not expected:continue
 check('2.2 projection',name+' RDF parse',True,lambda:len(Graph().parse(data=json.dumps(out),format='json-ld'))>0)
 # Check resource/field IDs and data source relationships survive projection.
 pg=Graph().parse(data=json.dumps(out),format='json-ld');g=graphs[name]
 for cls in [cr.FileObject,cr.FileSet,cr.RecordSet,cr.Field]:check('2.2 projection',name+' '+str(cls).split('/')[-1]+' IDs',True,lambda:set(pg.subjects(RDF.type,cls))==set(g.subjects(RDF.type,cls)))
 for pred in [cr.fileObject,cr.fileSet,cr.dataType,cr.containedIn,cr.column,cr.fileProperty,cr.regex,cr.field,cr.recordSet]:
  check('2.2 projection',name+' '+str(pred).split('/')[-1]+' values',True,lambda:Counter(g.objects(None,pred))==Counter(pg.objects(None,pred)))
 # Data access and actual extraction for declared native fields.
 for f in out['distribution']:
  if f.get('@type')!='cr:FileObject':continue
  check('2.3 data',name+' '+f['name']+' hash',True,lambda:bool(resolve(f['contentUrl'],expected_sha256=f['sha256'],media=f['encodingFormat'])))
 for rs in out['recordSet']:
  files={r['@id']:r for r in out['distribution']}; count=0
  for f in rs.get('field',[]):
   src=f['source'];ex=src['extract'];
   if 'fileObject' in src:
    file=files[src['fileObject']['@id']];data,cols=load_csv(resolve(file['contentUrl'],media='text/csv'));count=len(data);check('2.3 extraction',name+' '+rs['name']+'/'+f['name'],True,lambda:ex['column'] in cols and all(ex['column'] in r for r in data))
   else:
    fs=files[src['fileSet']['@id']]; archive=files[fs['containedIn']['@id']];b=resolve(archive['contentUrl'],media='application/zip');
    with zipfile.ZipFile(io.BytesIO(b)) as z:
     members=[k for k in z.namelist() if fnmatch.fnmatch(k,fs['includes'])];count=len(members)
     if ex['fileProperty']=='filename':
      if 'transform' in src:check('2.3 extraction',name+' '+f['name']+' regex',True,lambda:all(re.fullmatch(src['transform']['regex'],k) for k in members))
      else:check('2.3 extraction',name+' filename key unique',True,lambda:len(set(members))==len(members))
     else:check('2.3 extraction',name+' all images decode',True,lambda:all(np.array(Image.open(io.BytesIO(z.read(k)))).shape==(8,8) for k in members))
  check('2.3 extraction',name+' '+rs['name']+' count',{'iris':150,'digits':1797,'text':6 if rs['name']=='toy' else 8}[name],lambda:count)
 # Native gate is executed separately below, after all offline tests.
# Actual source membership: record IDs and source IRIs from CSV match exact PROV collections and installed source documents.
g=graphs['text']; seen=set();folder=Path(sklearn.__file__).parent/'datasets'/'descr'
for rs in g.subjects(RDF.type,cr.RecordSet):
 s=one(g,rs,prov.wasDerivedFrom);f=one(g,rs,sc.name);data,cols=load_csv((D/f'text-{f}.csv').read_bytes());src={r['source_iri'] for r in data};check('2.3 provenance',str(f)+' membership exact',True,lambda:src=={str(v) for v in g.objects(s,prov.hadMember)});check('2.3 provenance',str(f)+' document bytes match source text',True,lambda:all(r['text']==(folder/r['filename']).read_text(encoding='utf-8') for r in data));check('2.3 provenance',str(f)+' no duplicate source membership',True,lambda:not (seen&src));seen|=src
check('2.3 provenance','source union covers all installed description files',14,lambda:len(seen))
# Actual data-quality recomputation. Distinct row comparison is exact string tuple, distinct images ignore label.
for name in ['iris','digits','text']:
 g=graphs[name];
 for q in g.subjects(RDF.type,dqv.QualityMeasurement):
  target=one(g,q,dqv.computedOn);metric=one(g,q,dqv.isMeasurementOf);slug=str(metric).split('/')[-1];value=Decimal(str(one(g,q,dqv.value)));url=one(g,target,dcat.downloadURL) or one(g,target,sc.contentUrl);b=resolve(str(url));
  if name=='digits':
   with zipfile.ZipFile(io.BytesIO(b)) as z:images=[np.array(Image.open(io.BytesIO(z.read(k)))) for k in z.namelist()]
   numerator=int(sum(a.shape==(8,8) and a.dtype==np.uint8 and a.max()<=16 for a in images)) if slug=='valid-digit-image-proportion' else len({a.tobytes() for a in images});denom=len(images)
  else:
   data,cols=load_csv(b)
   if slug=='cell-completeness':numerator=sum(v!='' for r in data for v in r.values());denom=len(data)*len(cols)
   elif slug=='distinct-row-proportion':numerator=len({tuple(r.values()) for r in data});denom=len(data)
   elif slug=='label-coverage':numerator=sum(r['species']!='' for r in data);denom=len(data)
   else:raise ValueError(slug)
  computed=Decimal(numerator)/denom;metrics.append(dict(dataset=name,target=str(target),metric=str(metric),numerator=numerator,denominator=denom,reported=str(value),recomputed=str(computed)));check('2.4 DQV',name+' '+str(target).split('/')[-1]+' '+slug,True,lambda:abs(computed-value)<=Decimal('0.0000005'))
# Independent source label/pixel verification.
from sklearn.datasets import load_digits
orig=load_digits();
with zipfile.ZipFile(D/'digits.zip') as z:
 check('2.3 data','all 1797 PNG labels and pixel matrices equal sklearn originals',True,lambda:all(int(re.fullmatch(r'digit_(\d)_(\d{4})\.png',k)[1])==orig.target[int(re.fullmatch(r'digit_(\d)_(\d{4})\.png',k)[2])] and np.array_equal(np.array(Image.open(io.BytesIO(z.read(k)))),orig.images[int(re.fullmatch(r'digit_(\d)_(\d{4})\.png',k)[2])]) for k in z.namelist()))
# Policy scope and boundaries.
g=Graph().parse(F/'odrl-test-fixture.jsonld',format='json-ld');p=next(g.subjects(RDF.type,odrl.Set));rule=next(g.objects(p,odrl.permission));target=one(g,rule,odrl.target);con=next(g.objects(rule,odrl.constraint));before='2026-11-26T16:06:00Z';boundary='2027-01-01T00:00:00Z'
for label,act,when,plan,expected in [('permitted use',odrl.use,before,True,'Permitted'),('missing attribution plan',odrl.use,before,False,'Unresolved'),('prohibited distribution',odrl.distribute,before,True,'Prohibited'),('unlisted modification',odrl.modify,before,True,'Unresolved'),('exclusive expiry boundary',odrl.use,boundary,True,'Unresolved'),('timezone equivalent boundary',odrl.use,'2026-12-31T19:00:00-05:00',True,'Unresolved'),('unsupported action',odrl.read,before,True,'Unresolved')]:check('2.5 ODRL',label,expected,lambda:policy(g,p,target,act,when,plan)[0])
for label,mut,expected,when in [('inclusive expiry',lambda x:x.set((con,odrl.operator,odrl.lte)),'Permitted',boundary),('unsupported constraint',lambda x:x.set((con,odrl.leftOperand,odrl.purpose)),'Unresolved',before),('unsupported party',lambda x:x.add((rule,odrl.assignee,URIRef('urn:party'))),'Unresolved',before),('explicit conflict',lambda x:[x.add(t) for t in [(p,odrl.prohibition,URIRef('urn:deny-use')),(URIRef('urn:deny-use'),RDF.type,odrl.Prohibition),(URIRef('urn:deny-use'),odrl.target,target),(URIRef('urn:deny-use'),odrl.action,odrl.use)]],'Prohibited',before),('unsupported inheritance',lambda x:x.add((p,odrl.inheritFrom,URIRef('urn:parent'))),'Unresolved',before),('additional failed constraint',lambda x:[x.add(t) for t in [(rule,odrl.constraint,URIRef('urn:extra')),(URIRef('urn:extra'),odrl.leftOperand,odrl.dateTime),(URIRef('urn:extra'),odrl.operator,odrl.lt),(URIRef('urn:extra'),odrl.rightOperand,Literal('2026-01-01T00:00:00Z',datatype=XSD.dateTime))]],'Unresolved',before)]:
 h=Graph();h+=g;mut(h);check('2.5 ODRL',label,expected,lambda:policy(h,p,target,odrl.use,when,True)[0])
check('2.5 ODRL','absent policy','Unresolved',lambda:policy(Graph(),p,target,odrl.use,before,True)[0])
# Exercise the actual partial Iris policy; no inference of legal permission.
ig=graphs['iris']; ip=next(ig.subjects(RDF.type,odrl.Set)); ir=next(ig.objects(ip,odrl.permission)); it=one(ig,ir,odrl.target)
for label,act,plan,expected in [('Iris partial distribution policy',odrl.distribute,True,'Permitted'),('Iris attribution not planned',odrl.distribute,False,'Unresolved'),('Iris use not expressed in partial policy',odrl.use,True,'Unresolved')]:check('2.5 ODRL',label,expected,lambda:policy(ig,ip,it,act,before,plan)[0])
# Credential signature, issuer, ID, subject, digest, time, header, structure and unsupported status.
anchor=json.loads((F/'demo-trust-anchor.json').read_text());v=json.loads((F/'iris-checksum-vc-payload.json').read_text());tok=(F/'iris-checksum.vc.jwt').read_text();cid=v['id'];sid=v['credentialSubject']['id'];data=(F/'iris.csv').read_bytes();now=before
check('2.6 VC','existing Iris credential','Verified',lambda:verify(tok,anchor,cid,sid,data,now)[0]);check('2.6 VC','changed bytes','Rejected',lambda:verify(tok,anchor,cid,sid,data+b'x',now)[0]);check('2.6 VC','wrong subject','Rejected',lambda:verify(tok,anchor,cid,'urn:wrong',data,now)[0]);check('2.6 VC','wrong credential ID','Rejected',lambda:verify(tok,anchor,'urn:wrong',sid,data,now)[0]);check('2.6 VC','wrong issuer trust anchor','Rejected',lambda:verify(tok,{**anchor,'issuer':'urn:wrong'},cid,sid,data,now)[0]);a,b,c=tok.strip().split('.');bad=b64(bytes([unb64(c)[0]^1])+unb64(c)[1:]);check('2.6 VC','signature tampering','Rejected',lambda:verify(a+'.'+b+'.'+bad,anchor,cid,sid,data,now)[0]);check('2.6 VC','future evaluation before issuance','Rejected',lambda:verify(tok,anchor,cid,sid,data,'2026-11-25T00:00:00Z')[0]);
# Ephemeral key for signed negative fixtures, never persisted.
key=Ed25519PrivateKey.generate();test_anchor=copy.deepcopy(anchor);test_anchor['publicKeyJwk']['x']=b64(key.public_key().public_bytes_raw());head=jsonobj(unb64(a))
for label,mut,header_mut,expected in [('valid fresh signature',lambda x:None,lambda x:None,'Verified'),('expired',lambda x:x.update({'validUntil':'2026-11-26T15:00:00Z'}),lambda x:None,'Rejected'),('expiry equality',lambda x:x.update({'validUntil':now}),lambda x:None,'Rejected'),('invalid validity interval',lambda x:x.update({'validUntil':'2026-11-25T00:00:00Z'}),lambda x:None,'Rejected'),('unknown status',lambda x:x.update({'credentialStatus':{'id':'urn:status','type':'UnsupportedStatus'}}),lambda x:None,'Unresolved'),('missing subject',lambda x:x.pop('credentialSubject'),lambda x:None,'Rejected'),('missing VC type',lambda x:x.pop('type'),lambda x:None,'Rejected'),('unexpected context',lambda x:x.update({'@context':['https://example.org/unknown']}),lambda x:None,'Rejected'),('unsupported alg',lambda x:None,lambda x:x.update({'alg':'none'}),'Rejected'),('unknown kid',lambda x:None,lambda x:x.update({'kid':'urn:other'}),'Rejected'),('critical header',lambda x:None,lambda x:x.update({'crit':['unknown'],'unknown':True}),'Rejected'),('wrong claim algorithm',lambda x:x['credentialSubject']['spdx:checksum'].update({'spdx:algorithm':{'@id':'spdx:checksumAlgorithm_md5'}}),lambda x:None,'Rejected')]:
 vv=copy.deepcopy(v);hh=copy.deepcopy(head);mut(vv);header_mut(hh);t=sign(vv,hh,key);check('2.6 VC',label,expected,lambda:verify(t,test_anchor,cid,sid,data,now)[0])
# Resolver adversarial tests (local only).
manifest=json.loads((ROOT/'bundle-map.json').read_text());access=next(k for k,v in manifest.items() if v=='frozen/iris.csv');check('2.7 resolver','explicit IRI mapping',True,lambda:resolve(access,media='text/csv')==data)
def refuses(fn,klass):
 try:fn();return False
 except klass:return True
for label,mapping,klass in [('unmapped',{},Unresolved),('parent traversal',{access:'../outside'},Invalid),('absolute POSIX',{access:'/etc/passwd'},Invalid),('absolute Windows',{access:'C:\\Windows\\win.ini'},Invalid),('missing file',{access:'missing.csv'},Unresolved),('directory',{access:'datasets'},Invalid)]:check('2.7 resolver',label,True,lambda:refuses(lambda:resolve(access,manifest=mapping),klass))
with tempfile.TemporaryDirectory() as t:
 p=Path(t);(p/'outside').write_text('outside');(p/'root').mkdir()
 try:(p/'root'/'link').symlink_to(p/'outside')
 except OSError as e:
  if getattr(e,'winerror',None)==1314 or e.errno in (1,13,95):blocked('2.7 resolver','symlink escape',f'OS denied symlink creation; not evaluated: {e}')
  else:raise
 else:check('2.7 resolver','symlink escape',True,lambda:refuses(lambda:resolve(access,root=p/'root',manifest={access:'link'}),Invalid))
check('2.7 resolver','wrong digest',True,lambda:refuses(lambda:resolve(access,expected_sha256='0'*64),Invalid));check('2.7 resolver','wrong media',True,lambda:refuses(lambda:resolve(access,media='application/zip'),Invalid));check('2.7 resolver','unrecognised media',True,lambda:refuses(lambda:resolve(access,media='application/unknown'),Unresolved));check('2.7 resolver','untrusted remote IRI not fetched',True,lambda:refuses(lambda:resolve('https://example.com/unmapped'),Unresolved))
# All DCAT distribution checksums and credential sidecar binding to exact ADC ID.
for name in ['iris','digits','text']:
 gg=graphs[name]
 for dd in gg.subjects(RDF.type,dcat.Distribution):
  ck=one(gg,dd,spdx.checksum);digest=str(one(gg,ck,spdx.checksumValue));url=str(one(gg,dd,dcat.downloadURL));check('2.7 resolver',name+' DCAT digest',True,lambda:bool(resolve(url,expected_sha256=digest)))
check('2.6 VC','credential sidecar resolved from ADC',True,lambda:resolve(str(one(parse_card(F/'iris.adc.jsonld'),URIRef(cid),sc.contentUrl)),media='application/vc+jwt').decode()==tok)
# Independent packaging and vocabulary checks.
with zipfile.ZipFile(D/'text-corpus.zip') as z:
 check('2.3 data','combined text archive contains byte-identical subsets',True,lambda:all(z.read(f'text-{k}.csv')==(D/f'text-{k}.csv').read_bytes() for k in ['toy','other']))
for name in ['iris','digits','text']:
 gg=graphs[name];custom={str(p) for p in gg.predicates() if str(p).startswith(CTX['adc'])};types={str(t) for t in gg.objects(None,RDF.type) if str(t).startswith(CTX['adc'])};check('2.2 RDF',name+' only frozen ADC vocabulary',True,lambda:custom<={str(adc.dataset),str(adc.assessment),str(adc.credential)} and types=={str(adc.AgenticDataCard)})
# Execute the native adapter regression and actual loader when available.
from project_native import project_native
from importlib.util import find_spec
for name in ('iris','digits','text'):
 doc,missing=project_native(graphs[name]); pg=Graph().parse(data=json.dumps(doc),format='json-ld')
 check('2.2 native adapter',name+' HTTPS Dataset type',True,lambda:len(set(pg.subjects(RDF.type,URIRef('https://schema.org/Dataset'))))==1 and not list(pg.subjects(RDF.type,sc.Dataset)))
 check('2.2 native adapter',name+' preserves field IDs and data type mapping',True,lambda:set(pg.subjects(RDF.type,cr.Field))==set(graphs[name].subjects(RDF.type,cr.Field)) and Counter(URIRef(str(v).replace('http://schema.org/','https://schema.org/',1)) if str(v).startswith('http://schema.org/') else v for v in graphs[name].objects(None,cr.dataType))==Counter(pg.objects(None,cr.dataType)))
 (P/f'{name}.native.croissant.json').write_text(json.dumps(doc,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
if find_spec('mlcroissant') is None:
 for p in (R/'native-croissant.json',R/'native-gate.log'):p.unlink(missing_ok=True)
 for name in ('iris','digits','text'):blocked('2.2 native Croissant',name+' native load','mlcroissant not installed')
else:
 gate_file=R/'native-croissant.json';gate_file.unlink(missing_ok=True)
 proc=subprocess.run([sys.executable,str(ROOT/'native_gate.py')],cwd=ROOT,capture_output=True,text=True,encoding='utf-8',errors='replace',env={**__import__('os').environ,'PYTHONUTF8':'1'})
 (R/'native-gate.log').write_text(proc.stdout+'\n'+proc.stderr,encoding='utf-8')
 gate=json.loads(gate_file.read_text(encoding='utf-8')) if gate_file.exists() else []
 for name,nsets in [('iris',1),('digits',1),('text',2)]:
  rs=[r for r in gate if r['dataset']==name];check('2.2 native Croissant',name+' native load and values',True,lambda:len(rs)==nsets and all(r['status']=='PASS' and r.get('values_verified') for r in rs))

# Release-specific tests on the actual three examples.
from release_checks import run_release_checks
run_release_checks(graphs,check,blocked,R)

# Report machine-readable outputs.
with (R/'tests.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
with (R/'quality-measurements.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(metrics[0]));w.writeheader();w.writerows(metrics)
versions={'python':platform.python_version()}
for lib in ['rdflib','cryptography','scikit-learn','numpy','pillow','pyshacl','mlcroissant']:
 try:versions[lib]=md.version(lib)
 except md.PackageNotFoundError:versions[lib]=None
summary={'status_counts':dict(Counter(r['status'] for r in rows)),'groups':{g:dict(Counter(r['status'] for r in rows if r['group']==g)) for g in sorted(set(r['group'] for r in rows))},'graph_triples':{k:len(v) for k,v in graphs.items()},'versions':versions,'failures':[r for r in rows if r['status']=='FAIL'],'blocked':[r for r in rows if r['status']=='BLOCKED']};(R/'summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8');print(json.dumps(summary['status_counts'],indent=2))
# Nonzero status when a regression fails, 2 when only native gates are blocked.
if summary['status_counts'].get('FAIL'):sys.exit(1)
if summary['status_counts'].get('BLOCKED'):sys.exit(2)
