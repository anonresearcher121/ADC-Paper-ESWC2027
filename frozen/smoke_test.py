"""Checks executed offline; limited rule inspector, NOT a SHACL engine."""
import copy,json,re,hashlib,csv,base64
from pathlib import Path
from rdflib import Graph,Namespace,RDF,XSD,URIRef,BNode,Literal
from rdflib.collection import Collection
from rdflib.compare import isomorphic
from validate import parse_card,parse_document,consistency,InvalidADC,CTX,ROOT
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
ns={k:Namespace(v) for k,v in CTX.items()};globals().update(ns);sh=Namespace('http://www.w3.org/ns/shacl#'); S=Graph().parse(ROOT/'adc-shapes.ttl',format='turtle')
# Supported SHACL Core operators used by this profile. No imports or entailment.
def inspect(g):
 def check(n,s):
  out=[]
  def test(cond,label):
   if not cond:out.append(str(n)+' '+str(s)+' '+label)
  for k in S.objects(s,sh.nodeKind):test((k==sh.IRI and isinstance(n,URIRef)) or (k==sh.Literal and isinstance(n,Literal)) or (k==sh.BlankNodeOrIRI and isinstance(n,(BNode,URIRef))), 'nodeKind')
  for k in S.objects(s,sh['class']):test((n,RDF.type,k) in g,'class')
  for k in S.objects(s,sh.datatype):test(isinstance(n,Literal) and (n.datatype or (RDF.langString if n.language else XSD.string))==k and not getattr(n,'ill_typed',False),'datatype')
  for pat in S.objects(s,sh.pattern):test(bool(re.search(str(pat),str(n))) and not isinstance(n,BNode),'pattern')
  for k in S.objects(s,sh['or']):test(any(not check(n,z) for z in Collection(S,k)),'or')
  for k in S.objects(s,sh['and']):test(all(not check(n,z) for z in Collection(S,k)),'and')
  for k in S.objects(s,sh.node):out.extend(check(n,k))
  for p in S.objects(s,sh.property):
   path=S.value(p,sh.path); values=set(g.objects(n,path))
   for k in S.objects(p,sh.minCount):test(len(values)>=int(k),str(path)+' minCount')
   for k in S.objects(p,sh.maxCount):test(len(values)<=int(k),str(path)+' maxCount')
   for k in S.objects(p,sh.hasValue):test(k in values,str(path)+' hasValue')
   for k in S.objects(p,sh.equals):test(values==set(g.objects(n,k)),str(path)+' equals')
   for v in values:out.extend(check(v,p))
  return out
 out=consistency(g)
 for s in S.subjects(RDF.type,sh.NodeShape):
  nodes=set()
  for c in S.objects(s,sh.targetClass):nodes.update(g.subjects(RDF.type,c))
  for p in S.objects(s,sh.targetObjectsOf):nodes.update(g.objects(None,p))
  for p in S.objects(s,sh.targetSubjectsOf):nodes.update(g.subjects(p,None))
  for n in nodes:out.extend(check(n,s))
 return out
print('RDFLib',__import__('rdflib').__version__,'| preliminary shape inspection only')
for fn,expected in [('adc-empty.jsonld',False),('adc-minimal.jsonld',True),('adc-composite-example.jsonld',True),('iris.adc.jsonld',True)]:
 g=parse_card(ROOT/fn);assert isomorphic(g,Graph().parse(data=g.serialize(format='turtle'),format='turtle'));errs=inspect(g);assert (not errs)==expected,(fn,errs); print(fn,len(g),'triples; RDF round trip PASS; draft-rule inspection', 'PASS' if not errs else 'FAIL as expected')
orig=parse_card(ROOT/'iris.adc.jsonld'); ds=next(orig.objects(None,adc.dataset)); m=next(orig.subjects(RDF.type,dqv.QualityMeasurement)); card=next(orig.subjects(RDF.type,adc.AgenticDataCard)); ass=next(orig.objects(card,adc.assessment));
for label,mut in [('missing core title',lambda x:x.remove((ds,dct.title,None))),('mismatched Croissant title',lambda x:x.set((ds,sc.name,Literal('Conflict')))),('blank title',lambda x:x.set((ds,dct.title,Literal('  ')))),('dangling assessment',lambda x:x.add((card,adc.assessment,URIRef('urn:missing')))),('missing annotation body',lambda x:x.remove((ass,oa.hasBody,None))),('IRI measurement value',lambda x:x.set((m,dqv.value,URIRef('urn:value')))),('wrong metric datatype',lambda x:x.set((m,dqv.value,Literal('wrong')))),('wrong measurement target',lambda x:x.set((m,dqv.computedOn,ds))),('literal credential link',lambda x:x.add((card,adc.credential,Literal('not-an-iri'))))]:
 x=Graph();[x.add(t) for t in orig];mut(x);assert inspect(x),label;print('Negative fixture PASS:',label)
x=Graph();[x.add(t) for t in orig];x.set((m,dqv.value,Literal('0.123',datatype=XSD.decimal)));assert not inspect(x);print('Well-formed false value is not caught by conformance: PASS (expected)')
doc=json.loads((ROOT/'adc-minimal.jsonld').read_text())
for label,mut in [('no envelope',lambda x:x['@graph'].pop(0)),('two envelopes',lambda x:x['@graph'].append({**x['@graph'][0],'@id':'urn:second'})),('remote context',lambda x:x.update({'@context':'https://example.org/context'})),('redefined prefix',lambda x:x['@context'].update({'dct':'https://example.org/bad/'})),('relative ID',lambda x:x['@graph'][0].update({'@id':'relative'})),('unknown predicate',lambda x:x['@graph'][0].update({'unknown':'value'})),('named graph',lambda x:x['@graph'][0].update({'@graph':[]}))]:
 x=copy.deepcopy(doc);mut(x)
 try:parse_document(x)
 except Exception:print('Preflight negative PASS:',label)
 else:raise AssertionError(label)
# Provenance links in the synthetic composite are independently queryable.
c=parse_card(ROOT/'adc-composite-example.jsonld'); cds=next(c.objects(None,adc.dataset)); source_sets=[set(c.objects(rs,prov.wasDerivedFrom)) for rs in c.objects(cds,cr.recordSet)]; assert len(source_sets)==2 and len(set.union(*source_sets))==2;print('Composite record-set source links: PASS (metadata-only fixture)')
raw=(ROOT/'iris.csv').read_bytes();digest=hashlib.sha256(raw).hexdigest();f=next(orig.subjects(RDF.type,cr.FileObject));assert str(orig.value(f,sc.sha256))==digest==str(next(orig.objects(None,spdx.checksumValue))); print('Iris checksum: PASS')
with (ROOT/'iris.csv').open() as fp:r=csv.DictReader(fp);rows=list(r);cols=r.fieldnames
assert len(rows)==150 and len(cols)==5 and set(cols)=={str(n) for n in orig.objects(None,cr.column)};expected={'cell-completeness':sum(v!='' for row in rows for v in row.values())/(len(rows)*len(cols)),'distinct-row-proportion':len({tuple(row.values()) for row in rows})/len(rows),'label-coverage':sum(row['species']!='' for row in rows)/len(rows)}
for q in orig.subjects(RDF.type,dqv.QualityMeasurement):assert abs(float(orig.value(q,dqv.value))-expected[str(orig.value(q,dqv.isMeasurementOf)).split('/')[-1]])<1e-6
print('Iris field extraction names and three shared-metric values: PASS')
dec=lambda x:base64.urlsafe_b64decode(x+'='*((-len(x))%4));anchor=json.loads((ROOT/'demo-trust-anchor.json').read_text());a,b,c=(ROOT/'iris-checksum.vc.jwt').read_text().strip().split('.');head=json.loads(dec(a));payload=json.loads(dec(b));key=Ed25519PublicKey.from_public_bytes(dec(anchor['publicKeyJwk']['x']));key.verify(dec(c),(a+'.'+b).encode());assert head['alg']=='EdDSA' and head['kid']==anchor['kid'] and payload['issuer']==anchor['issuer']; assert (card,adc.credential,URIRef(payload['id'])) in orig;subject=URIRef(payload['credentialSubject']['id']);assert (ds,dcat.distribution,subject) in orig;assert payload['credentialSubject']['spdx:checksum']['spdx:checksumValue']['@value']==digest
try:key.verify(dec(c),(a+'.'+b+'A').encode());raise AssertionError('accepted tamper')
except InvalidSignature:pass
print('Existing local VC signature, issuer, target, digest and tamper rejection: PASS (not full VC conformance)')
print('Actual SHACL engine, native Croissant loader, complete ODRL/VC conformance: NOT RUN; WP2.')
