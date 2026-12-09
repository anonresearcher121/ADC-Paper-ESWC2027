"""Build three full example cards from unchanged WP2 data and metadata.
Generate an ephemeral Ed25519 signing key; publish only public trust material.
Build only into an empty examples directory; for a new release use new IDs and timestamp.
No network access, no production key material. See README before running.
"""
import argparse, copy, hashlib, json
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from runtime import ROOT, F, CTX, sign, b64, resolve, VCCTX
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
B='https://example.org/adc-release/2026-12-09/'
STAMP='2026-12-09T13:00:00Z'
I=lambda v:{'@id':v}
V=lambda v,t:{'@value':v,'@type':t}
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,x):p.parent.mkdir(exist_ok=True,parents=True);p.write_text(json.dumps(x,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
def typ(n,t):return t in ([n.get('@type')] if isinstance(n.get('@type'),str) else n.get('@type',[]))
def build():
    examples=ROOT/'examples'; creds=ROOT/'credentials'; mapping=read(ROOT/'bundle-map.json')
    # Remove former release mappings, retaining original regression fixture mappings.
    mapping={k:v for k,v in mapping.items() if not v.startswith('credentials/')}
    key=Ed25519PrivateKey.generate(); pub=key.public_key(); issuer=B+'issuer'; kid=issuer+'#key-1'
    anchor={'issuer':issuer,'kid':kid,'publicKeyJwk':{'kty':'OKP','crv':'Ed25519','x':b64(pub.public_bytes_raw())},'scope':'Locally configured demonstration issuer; checksum claims only. No independent institutional endorsement.'}
    write(creds/'demo-trust-anchor.json',anchor)
    (creds/'demo-public-key.pem').write_bytes(pub.public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo))
    (creds/'demo-public-key.jwk.json').write_text(json.dumps({**anchor['publicKeyJwk'],'kid':kid,'alg':'EdDSA','use':'sig'},indent=2)+'\n',encoding='utf-8')
    base_paths={'iris':F/'iris.adc.jsonld','digits':ROOT/'fixtures/previous/digits.adc.jsonld','text':ROOT/'fixtures/previous/text.adc.jsonld'}
    for name,path in base_paths.items():
        doc=read(path); nodes=doc['@graph']; card=next(n for n in nodes if typ(n,'adc:AgenticDataCard')); ds=next(n for n in nodes if n['@id']==card['adc:dataset']['@id']); old=card['@id']
        card.update({'@id':B+name+'/card/1','dcat:version':str(int(card['dcat:version'])+1),'dct:created':V(STAMP,'xsd:dateTime'),'dct:creator':I(B+'metadata-agent'),'prov:wasRevisionOf':I(old),'prov:wasGeneratedBy':I(B+name+'/metadata-revision')})
        # Original Iris credential remains in frozen historical fixture, not the new card.
        old_creds={r['@id'] for r in card.pop('adc:credential',[])}
        nodes[:]=[n for n in nodes if n['@id'] not in old_creds]
        nodes.extend([{'@id':B+'metadata-agent','@type':'prov:SoftwareAgent','rdfs:label':'ADC demonstration metadata generator'}, {'@id':B+name+'/metadata-revision','@type':'prov:Activity','prov:used':[I(old),I(ds['@id'])],'prov:wasAssociatedWith':I(B+'metadata-agent'),'prov:endedAtTime':V(STAMP,'xsd:dateTime')}, {'@id':issuer,'@type':'prov:Agent','rdfs:label':'Local demonstration checksum issuer'}])
        dist=next(n for n in nodes if n['@id']==ds['dcat:distribution']['@id'])
        # Actual source collections are identified as independently addressable datasets,
        # not independently published or independently licensed sources.
        if name=='text':
            parts=[]
            for subset in ('toy','other'):
                source=next(n for n in nodes if n['@id'].endswith('/source/'+subset)); file=next(n for n in nodes if n['@id'].endswith('/file/text-'+subset+'.csv'))
                source['@type']=['dcat:Dataset','prov:Entity','prov:Collection'];source['dct:description']=f'Materialised {subset} collection of scikit-learn 1.8.0 dataset descriptions; separately addressable input collection, from the same upstream package.'
                source['dcat:distribution']=I(source['@id']+'/distribution'); source['dct:source']=I('https://github.com/scikit-learn/scikit-learn/tree/1.8.0/sklearn/datasets/descr')
                parts.append(I(source['@id']))
                data=resolve(file['sc:contentUrl']['@id'],manifest=mapping)
                nodes.append({'@id':source['@id']+'/distribution','@type':['dcat:Distribution','prov:Entity'],'dcat:downloadURL':file['sc:contentUrl'],'dct:format':'text/csv','dcat:byteSize':V(str(len(data))+'.0','xsd:decimal'),'spdx:checksum':{'@type':'spdx:Checksum','spdx:algorithm':I('spdx:checksumAlgorithm_sha256'),'spdx:checksumValue':V(hashlib.sha256(data).hexdigest(),'xsd:hexBinary')}})
            ds['dct:hasPart']=parts
        # Usage examples: partial translation, not an independent grant. The text policy
        # concerns package notice retention only; rights in quoted material remain unresolved.
        targets=[dist] if name=='digits' else [n for n in nodes if typ(n,'cr:FileObject')] if name=='text' else []
        for idx,t in enumerate(targets):
            pid=B+name+f'/policy/{idx+1}';t['odrl:hasPolicy']=I(pid)
            licence='https://creativecommons.org/licenses/by/4.0/' if name=='digits' else 'https://spdx.org/licenses/BSD-3-Clause.html'
            note='Partial illustrative expression of attribution on redistribution; consult the original licence. Not an independent grant or complete legal interpretation.' if name=='digits' else 'Illustrative partial expression of package notice/attribution on redistribution. Does not establish rights to third-party quoted content; full licence and applicable rights prevail.'
            nodes.append({'@id':pid,'@type':'odrl:Set','dct:source':I(licence),'dct:description':note,'odrl:permission':[{'@type':'odrl:Permission','odrl:target':I(t['@id']),'odrl:action':I('odrl:distribute'),'odrl:duty':[{'@type':'odrl:Duty','odrl:action':I('odrl:attribute'),'odrl:target':I(t['@id'])}]}]})
        # Bind a distinct credential to each materialised distribution, including the
        # two independently addressable source CSV distributions of the composite.
        card['adc:credential']=[]
        for idx,t in enumerate(n for n in nodes if typ(n,'dcat:Distribution')):
            cid=B+name+f'/credential/{idx+1}';url=B+name+f'/credential/{idx+1}.vc.jwt'; data=resolve(t['dcat:downloadURL']['@id'],manifest=mapping)
            payload={'@context':[VCCTX,{'spdx':CTX['spdx'],'xsd':CTX['xsd']}],'id':cid,'type':['VerifiableCredential'],'issuer':issuer,'validFrom':STAMP,'credentialSubject':{'id':t['@id'],'spdx:checksum':{'@type':'spdx:Checksum','spdx:algorithm':I('spdx:checksumAlgorithm_sha256'),'spdx:checksumValue':V(hashlib.sha256(data).hexdigest(),'xsd:hexBinary')}}}
            rel=f'credentials/{name}-{idx+1}.vc.jwt'; mapping[url]=rel; token=sign(payload,{'alg':'EdDSA','typ':'vc+jwt','kid':kid},key)
            (ROOT/rel).write_text(token,encoding='ascii');write(creds/f'{name}-{idx+1}.payload.json',payload)
            card['adc:credential'].append(I(cid));nodes.append({'@id':cid,'@type':['dcat:Resource','prov:Entity'],'dct:format':'application/vc+jwt','sc:contentUrl':I(url),'dct:description':'Local demo issuer SHA-256 checksum credential for exact distribution bytes; not an endorsement.','dct:creator':I(issuer),'dct:created':V(STAMP,'xsd:dateTime')})
        write(examples/f'{name}.adc.jsonld',doc)
    write(ROOT/'bundle-map.json',mapping)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--rotate-demo-key',action='store_true',required=True,help='Acknowledge generation of a new ephemeral demonstration signing key.');p.parse_args();
    if any((ROOT/'examples').glob('*.adc.jsonld')): p.error('Refusing to overwrite published example identities. For a new release, work in a separate copy, remove the example and credential files, and change B and STAMP to new identifiers/timestamp.')
    build()
