"""Bounded reference implementation for WP2. No network resolution or full ODRL/VC claims."""
import json,hashlib,re,base64,sys,mimetypes
from pathlib import Path,PurePosixPath,PureWindowsPath
from datetime import datetime,timezone
from rdflib import Graph,Namespace,RDF,XSD,URIRef,BNode,Literal
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey,Ed25519PrivateKey
ROOT=Path(__file__).resolve().parent; F=ROOT/'frozen';sys.path.insert(0,str(F))
from validate import parse_card,parse_document,consistency,unique,CTX
N={k:Namespace(v) for k,v in CTX.items()};globals().update(N)
class Unresolved(ValueError):pass
class Invalid(ValueError):pass

def resolve(iri,root=ROOT,manifest=None,expected_sha256=None,media=None):
 """Only explicitly mapped regular files; reject traversal and out-of-root symlinks."""
 root=Path(root).resolve(strict=True); mapping=manifest if manifest is not None else json.loads((root/'bundle-map.json').read_text(encoding='utf-8'),object_pairs_hook=unique)
 if not re.fullmatch(r'(https?://[^\s]+|urn:[^\s]+)',str(iri)):raise Invalid('not absolute IRI')
 if str(iri) not in mapping:raise Unresolved('IRI not mapped; no implicit network fetch')
 s=mapping[str(iri)]
 if not isinstance(s,str) or not s or '\\' in s or PurePosixPath(s).is_absolute() or PureWindowsPath(s).drive or '..' in PurePosixPath(s).parts:raise Invalid('unsafe mapping')
 try:p=(root/s).resolve(strict=True)
 except FileNotFoundError as e:raise Unresolved('file unavailable') from e
 if not p.is_relative_to(root) or not p.is_file():raise Invalid('outside root or not regular file')
 b=p.read_bytes()
 if media:
  # Limited transport sanity checks, not authoritative format validation.
  if media=='application/zip':
   import zipfile,io
   if not zipfile.is_zipfile(io.BytesIO(b)):raise Invalid('not a zip')
  elif media=='text/csv':
   import csv,io
   try:
    rows=list(csv.reader(io.StringIO(b.decode('utf-8')),strict=True));assert rows and len(rows[0])>0 and all(len(row)==len(rows[0]) for row in rows)
   except Exception as e:raise Invalid('not supported UTF-8 rectangular CSV') from e
  elif media=='application/vc+jwt':
   if not re.fullmatch(rb'[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\s*',b):raise Invalid('not compact JWS')
  else:raise Unresolved('unsupported media type')
 if expected_sha256 is not None and hashlib.sha256(b).hexdigest()!=expected_sha256.lower():raise Invalid('checksum mismatch')
 return b

def dt(v):
 d=datetime.fromisoformat(str(v).replace('Z','+00:00'))
 if d.tzinfo is None:raise ValueError('timezone required')
 return d.astimezone(timezone.utc)
def one(g,n,p):
 a=list(g.objects(n,p));return a[0] if len(a)==1 else None

def policy(g,policy_id,target,action,when,attribute_plan):
 """Returns Permitted/Prohibited/Unresolved for a *single* explicit odrl:Set. Not legal advice or general ODRL engine."""
 p,t,a=map(URIRef,(policy_id,target,action));now=dt(when)
 if a not in {odrl.use,odrl.modify,odrl.distribute}:return 'Unresolved','unsupported action'
 if set(g.objects(p,RDF.type))!={odrl.Set}:return 'Unresolved','unsupported policy type'
 def extras(n,allowed):return any(str(k).startswith(str(odrl)) and k not in allowed for k in g.predicates(n))
 if extras(p,{odrl.permission,odrl.prohibition}):return 'Unresolved','unsupported policy feature'
 def constraints(r):
  unknown=False;false=False
  for c in g.objects(r,odrl.constraint):
   left,op,right=(one(g,c,k) for k in [odrl.leftOperand,odrl.operator,odrl.rightOperand])
   if extras(c,{odrl.leftOperand,odrl.operator,odrl.rightOperand}) or left!=odrl.dateTime or op not in {odrl.lt,odrl.lte} or not isinstance(right,Literal) or right.datatype!=XSD.dateTime or getattr(right,'ill_typed',False):unknown=True;continue
   try:bound=dt(right)
   except Exception:unknown=True;continue
   false |= not (now<bound if op==odrl.lt else now<=bound)
  return False if false else None if unknown else True
 yes=False;unknown=False
 for relation,kind in [(odrl.prohibition,odrl.Prohibition),(odrl.permission,odrl.Permission)]:
  for r in g.objects(p,relation):
   target_value=one(g,r,odrl.target);action_value=one(g,r,odrl.action)
   # Uninterpreted target/action hierarchies may change scope; fail closed.
   if target_value is None or action_value is None:unknown=True;continue
   if target_value!=t:continue
   if action_value not in {odrl.use,odrl.modify,odrl.distribute}:unknown=True;continue
   if action_value!=a:continue
   if set(g.objects(r,RDF.type))!={kind} or extras(r,{odrl.target,odrl.action,odrl.constraint,odrl.duty} if relation==odrl.permission else {odrl.target,odrl.action,odrl.constraint}):unknown=True;continue
   applies=constraints(r)
   if applies is False:continue
   if applies is None:unknown=True;continue
   if relation==odrl.prohibition:return 'Prohibited','explicit applicable prohibition'
   good=True
   for duty in g.objects(r,odrl.duty):
    if set(g.objects(duty,RDF.type))!={odrl.Duty} or extras(duty,{odrl.action,odrl.target}) or one(g,duty,odrl.action)!=odrl.attribute or one(g,duty,odrl.target)!=t:unknown=True;good=False
    elif attribute_plan is not True:good=False
   yes |= good
 return ('Unresolved','unsupported applicable feature') if unknown else ('Permitted','supported permission and declared duty plan') if yes else ('Unresolved','no established applicable permission')

# Bounded checksum credential profile. Full VC JSON-LD conformance and status methods are separate gates.
VCCTX='https://www.w3.org/ns/credentials/v2'
def b64(b):return base64.urlsafe_b64encode(b).decode().rstrip('=')
def unb64(s):
 if not re.fullmatch(r'[A-Za-z0-9_-]+',s):raise Invalid('non-base64url segment')
 b=base64.urlsafe_b64decode(s+'='*((-len(s))%4))
 if b64(b)!=s:raise Invalid('noncanonical base64url')
 return b

def jsonobj(b):
 obj=json.loads(b,object_pairs_hook=unique,parse_constant=lambda x: (_ for _ in ()).throw(Invalid('invalid JSON number')))
 if not isinstance(obj,dict):raise Invalid('object expected')
 return obj

def sign(payload,header,key):
 a,b=(b64(json.dumps(v,separators=(',',':'),ensure_ascii=False).encode()) for v in [header,payload]);return a+'.'+b+'.'+b64(key.sign((a+'.'+b).encode()))

def verify(token,anchor,expected_id,expected_subject,data,when):
 try:
  a,b,c=token.strip().split('.');h=jsonobj(unb64(a));v=jsonobj(unb64(b));sig=unb64(c)
  if h.get('alg')!='EdDSA' or h.get('typ')!='vc+jwt' or h.get('kid')!=anchor['kid'] or set(h)-{'alg','typ','kid','cty'} or ('cty' in h and h['cty']!='vc'):raise Invalid('unsupported header or key')
  jwk=anchor['publicKeyJwk'];
  if jwk['kty']!='OKP' or jwk['crv']!='Ed25519':raise Invalid('wrong JWK type')
  Ed25519PublicKey.from_public_bytes(unb64(jwk['x'])).verify(sig,(a+'.'+b).encode())
  context=v.get('@context');types=v.get('type');issuer=v.get('issuer'); issuer=issuer.get('id') if isinstance(issuer,dict) else issuer
  if context!=[VCCTX,{'spdx':CTX['spdx'],'xsd':CTX['xsd']}] or not isinstance(types,list) or types!=['VerifiableCredential']:raise Invalid('unsupported VC context/type')
  if issuer!=anchor['issuer'] or v.get('id')!=expected_id:raise Invalid('issuer/credential ID mismatch')
  if not all(re.fullmatch(r'(https?://[^\s]+|urn:[^\s]+)',i) for i in [issuer,expected_id,expected_subject]):raise Invalid('identifier not absolute')
  now=dt(when);start=dt(v['validFrom']) if 'validFrom' in v else None;end=dt(v['validUntil']) if 'validUntil' in v else None
  if start and end and start>=end:raise Invalid('invalid validity interval')
  if (start and now<start) or (end and now>=end):raise Invalid('outside validity interval')
  if set(v)-{'@context','type','id','issuer','validFrom','validUntil','credentialSubject','credentialStatus','credentialSchema'}:raise Unresolved('unsupported additional claim')
  if 'credentialStatus' in v or 'credentialSchema' in v:raise Unresolved('status/schema mechanism not implemented')
  s=v['credentialSubject']; checksum=s['spdx:checksum'];value=checksum['spdx:checksumValue']
  if set(s)!={'id','spdx:checksum'} or s['id']!=expected_subject or checksum['@type']!='spdx:Checksum' or checksum['spdx:algorithm']!={'@id':'spdx:checksumAlgorithm_sha256'} or value['@type']!='xsd:hexBinary' or not re.fullmatch('[a-fA-F0-9]{64}',value['@value']):raise Invalid('wrong subject or checksum claim scope')
  if hashlib.sha256(data).hexdigest()!=value['@value'].lower():raise Invalid('digest mismatch')
  return 'Verified','local pinned issuer, checksum only'
 except Unresolved as e:return 'Unresolved',str(e)
 except Exception as e:return 'Rejected',str(e) or type(e).__name__
