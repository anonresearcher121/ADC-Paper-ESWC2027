"""Run native Croissant 1.1 loads for the three release examples.
Loopback-only server serves exact mapped files (no directory listing).
All loaded values are compared to bundled bytes.
"""
from runtime import *
from project_native import project_native
from preflight_erratum import parse_candidate
def read_card(path):return parse_candidate(json.loads(path.read_text(encoding="utf-8"),object_pairs_hook=unique))
import http.server,threading, tempfile, traceback, urllib.parse
try:import mlcroissant as mlc
except ImportError:
 (ROOT/'results/native-croissant.json').unlink(missing_ok=True)
 print('NOT EVALUATED: install mlcroissant==1.1.1');sys.exit(2)
manifest=json.loads((ROOT/'bundle-map.json').read_text()); routes={f'/resource/{i}/{Path(manifest[iri]).name}':iri for i,iri in enumerate(manifest)}
class Handler(http.server.BaseHTTPRequestHandler):
 def handle_resource(self,body):
  iri=routes.get(urllib.parse.urlsplit(self.path).path)
  if iri is None:self.send_error(404);return
  try:data=resolve(iri,manifest=manifest)
  except Exception:self.send_error(404);return
  self.send_response(200);self.send_header('Content-Length',str(len(data)));self.send_header('Content-Type',mimetypes.guess_type(manifest[iri])[0] or 'application/octet-stream');self.end_headers()
  if body:self.wfile.write(data)
 def do_GET(self):self.handle_resource(True)
 def do_HEAD(self):self.handle_resource(False)
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler);thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
urls={iri:f'http://127.0.0.1:{server.server_port}{path}' for path,iri in routes.items()}
paths={'iris':ROOT/'examples/iris.adc.jsonld','digits':ROOT/'examples/digits.adc.jsonld','text':ROOT/'examples/text.adc.jsonld'};expected={'iris':{'iris-records':150},'digits':{'digits':1797},'text':{'toy':6,'other':8}};results=[]
try:
 with tempfile.TemporaryDirectory() as temp:
  for name,path in paths.items():
   doc,missing=project_native(read_card(path),local_base=urls)
   try:
    assert not missing,missing
    assert all(f['contentUrl'] in urls.values() for f in doc['distribution'] if f.get('@type')=='cr:FileObject'), 'Unmapped file URL: refusing native loader access'
    (ROOT/'projections'/f'{name}.native.croissant.json').write_text(json.dumps(project_native(read_card(path))[0],indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    local=Path(temp)/(name+'.json');local.write_text(json.dumps(doc,ensure_ascii=False),encoding='utf-8');ds=mlc.Dataset(jsonld=str(local));
    for rs in doc['recordSet']:
     rid=rs['@id']; records=list(ds.records(record_set=rid)); count=len(records);n=150 if name=='iris' else 1797 if name=='digits' else expected[name][rs['name']];
     if count!=n:raise AssertionError(f'{rid}: expected {n}, observed {count}')
     from native_values import verify_records
     verify_records(name,rs,records,ROOT)
     results.append({'dataset':name,'recordSet':rid,'expected':n,'observed':count,'status':'PASS','values_verified':True})
   except Exception as e:results.append({'dataset':name,'status':'FAIL','error':repr(e),'traceback':traceback.format_exc()})
finally:server.shutdown();server.server_close()
(ROOT/'results/native-croissant.json').write_text(json.dumps(results,indent=2),encoding='utf-8');print(json.dumps(results,indent=2));sys.exit(1 if any(r['status']=='FAIL' for r in results) else 0)
