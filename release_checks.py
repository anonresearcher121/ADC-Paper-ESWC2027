"""Additional release checks complementing the retained WP2 regression suite."""
import csv,io,copy,hashlib
from collections import Counter
from runtime import *
from preflight_erratum import parse_candidate
from validate_adc import validate_doc
from verify_credentials import verify_card_credentials,EVALUATION_TIME
from project_native import project_native
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

def run_release_checks(graphs,check,blocked,R):
    anchor=json.loads((ROOT/'credentials/demo-trust-anchor.json').read_text(encoding='utf-8'));all_credentials=[]
    key=serialization.load_pem_public_key((ROOT/'credentials/demo-public-key.pem').read_bytes())
    check('release credentials','public PEM equals independently configured JWK',True,lambda:b64(key.public_bytes_raw())==anchor['publicKeyJwk']['x'])
    jwk=json.loads((ROOT/'credentials/demo-public-key.jwk.json').read_text(encoding='utf-8'));check('release credentials','standalone public JWK matches trust anchor',True,lambda:all(jwk[k]==anchor['publicKeyJwk'][k] for k in ('kty','crv','x')) and jwk['kid']==anchor['kid'] and 'd' not in jwk)
    for name in ('iris','digits','text'):
        g=graphs[name];card=next(g.subjects(RDF.type,adc.AgenticDataCard));ds=one(g,card,adc.dataset);doc=json.loads((ROOT/f'examples/{name}.adc.jsonld').read_text(encoding='utf-8'))
        result=validate_doc(doc)
        if result['status']=='BLOCKED':blocked('release conformance',name+' complete three-stage validation',result['detail'])
        else:check('release conformance',name+' complete three-stage validation','PASS',lambda:result['status'])
        check('release structure',name+' exactly one distinct envelope and principal dataset',True,lambda:len(set(g.subjects(RDF.type,adc.AgenticDataCard)))==1 and len(set(g.objects(card,adc.dataset)))==1 and ds!=card)
        check('release structure',name+' all three layers present',True,lambda:bool(list(g.objects(ds,cr.recordSet))) and bool(list(g.objects(card,adc.assessment))) and bool(list(g.subjects(RDF.type,dqv.QualityMeasurement))) and bool(list(g.objects(None,odrl.hasPolicy))) and bool(list(g.objects(card,adc.credential))))
        # Native projected structure should be exactly the same as original (RDF graph equality).
        from rdflib.compare import isomorphic
        p=F/'iris.adc.jsonld' if name=='iris' else ROOT/f'fixtures/previous/{name}.adc.jsonld'
        a=Graph().parse(data=json.dumps(project_native(g)[0]),format='json-ld');b=Graph().parse(data=json.dumps(project_native(parse_card(p))[0]),format='json-ld')
        check('release structure',name+' native projection graph isomorphic to earlier tested version',True,lambda:isomorphic(a,b))
        results=verify_card_credentials(g,anchor);all_credentials+=results
        wanted=3 if name=='text' else 1
        check('release credentials',name+' credential count',wanted,lambda:len(results));check('release credentials',name+' each distribution attested',True,lambda:{x['subject'] for x in results}=={str(x) for x in g.subjects(RDF.type,dcat.Distribution)})
        for r in results:
            cid=r['credential'];sid=r['subject'];check('release credentials',cid+' verified','Verified',lambda:r['status'])
            if not sid:continue
            token=resolve(str(one(g,URIRef(cid),sc.contentUrl)),media='application/vc+jwt').decode();data=resolve(str(one(g,URIRef(sid),dcat.downloadURL)));a,b,c=token.split('.')
            check('release credentials',cid+' changed bytes rejected','Rejected',lambda:verify(token,anchor,cid,sid,data+b'x',EVALUATION_TIME)[0]);check('release credentials',cid+' signature tampering rejected','Rejected',lambda:verify(a+'.'+b+'.'+b64(bytes([unb64(c)[0]^1])+unb64(c)[1:]),anchor,cid,sid,data,EVALUATION_TIME)[0]);check('release credentials',cid+' incorrect subject rejected','Rejected',lambda:verify(token,anchor,cid,'urn:other',data,EVALUATION_TIME)[0]);check('release credentials',cid+' untrusted issuer rejected','Rejected',lambda:verify(token,{**anchor,'issuer':'urn:other'},cid,sid,data,EVALUATION_TIME)[0]);check('release credentials',cid+' incorrect credential identity rejected','Rejected',lambda:verify(token,anchor,'urn:wrong-credential',sid,data,EVALUATION_TIME)[0]);check('release credentials',cid+' before issuance rejected','Rejected',lambda:verify(token,anchor,cid,sid,data,'2026-12-08T23:59:59Z')[0]);wrong_key=Ed25519PrivateKey.generate().public_key();wrong_anchor=copy.deepcopy(anchor);wrong_anchor['publicKeyJwk']['x']=b64(wrong_key.public_bytes_raw());check('release credentials',cid+' wrong public key rejected','Rejected',lambda:verify(token,wrong_anchor,cid,sid,data,EVALUATION_TIME)[0])
        for target,pid in g.subject_objects(odrl.hasPolicy):
            check('release policies',name+' '+str(pid)+' planned attribution','Permitted',lambda:policy(g,pid,target,odrl.distribute,EVALUATION_TIME,True)[0]);check('release policies',name+' '+str(pid)+' absent plan','Unresolved',lambda:policy(g,pid,target,odrl.distribute,EVALUATION_TIME,False)[0]);check('release policies',name+' '+str(pid)+' unexpressed use','Unresolved',lambda:policy(g,pid,target,odrl.use,EVALUATION_TIME,True)[0])
    # Compare Iris content against the installed pinned upstream dataset, not just its declared hash.
    from sklearn.datasets import load_iris
    iris=load_iris(); actual=list(csv.DictReader(io.StringIO((F/'iris.csv').read_text(encoding='utf-8')))); cols=('sepal_length_cm','sepal_width_cm','petal_length_cm','petal_width_cm')
    check('release data','Iris numeric values and species match scikit-learn source',True,lambda:len(actual)==len(iris.data) and all(tuple(float(row[k]) for k in cols)==tuple(iris.data[i]) and row['species']==iris.target_names[iris.target[i]] for i,row in enumerate(actual)))
    (R/'credential-verification.json').write_text(json.dumps(all_credentials,indent=2)+'\n',encoding='utf-8')
    g=graphs['text'];ds=one(g,next(g.subjects(RDF.type,adc.AgenticDataCard)),adc.dataset);sources=set(g.objects(ds,dct.hasPart));activity=one(g,ds,prov.wasGeneratedBy)
    check('release composition','two identified source datasets and exactly one composite principal',True,lambda:len(sources)==2 and ds not in sources and all((s,RDF.type,dcat.Dataset) in g for s in sources))
    check('release composition','source datasets match derivation and construction activity inputs',True,lambda:sources==set(g.objects(ds,prov.wasDerivedFrom))==set(g.objects(activity,prov.used)))
    for s in sources:
        rs=next(r for r in g.objects(ds,cr.recordSet) if (r,prov.wasDerivedFrom,s) in g);d=one(g,s,dcat.distribution);data=resolve(str(one(g,d,dcat.downloadURL)));rows=list(csv.DictReader(io.StringIO(data.decode('utf-8'))));files=[f for f in g.objects(ds,sc.distribution) if (f,prov.wasDerivedFrom,s) in g]
        check('release composition',str(s)+' subset file and source distribution byte identity',True,lambda:len(files)==1 and resolve(str(one(g,files[0],sc.contentUrl)))==data)
        check('release composition',str(s)+' precise source document membership',True,lambda:{r['source_iri'] for r in rows}=={str(v) for v in g.objects(s,prov.hadMember)})
    from demo_exchange import run
    trace=run();(R/'exchange-transcript.json').write_text(json.dumps(trace,indent=2)+'\n',encoding='utf-8');check('release exchange','initial incomplete direct provenance triggers negotiation','Negotiate',lambda:trace['initial']['decision'])
    if trace['final']['conformance']=='BLOCKED':blocked('release exchange','accept after exactly one negotiation round','Actual SHACL gate required; trace ends Unresolved, not Accept')
    else:check('release exchange','accept after exactly one negotiation round','Accept',lambda:trace['final']['decision'])
