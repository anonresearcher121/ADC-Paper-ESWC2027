"""Verify release VC references against exact mapped distribution bytes and a local trust anchor."""
import argparse,sys
from runtime import *
from preflight_erratum import parse_candidate
EVALUATION_TIME='2026-12-09T13:30:00Z'

def verify_card_credentials(g,anchor,when=EVALUATION_TIME):
    card=next(g.subjects(RDF.type,adc.AgenticDataCard));ds=one(g,card,adc.dataset)
    # Only explicit principal and source-component distributions can be attested here.
    subjects=set(g.objects(ds,dcat.distribution))
    for source in g.objects(ds,dct.hasPart):subjects.update(g.objects(source,dcat.distribution))
    out=[]
    for cid in sorted(g.objects(card,adc.credential),key=str):
        try:
            url=one(g,cid,sc.contentUrl)
            if not url:raise Unresolved('No credential access reference')
            token=resolve(str(url),media='application/vc+jwt').decode('ascii');_,payload,_=token.strip().split('.')
            v=jsonobj(unb64(payload));sid=URIRef(v['credentialSubject']['id'])
            if sid not in subjects:raise Invalid('Claim subject not an identified distribution of the offered dataset or source component')
            target_url=one(g,sid,dcat.downloadURL)
            if not target_url:raise Unresolved('No distribution download reference')
            data=resolve(str(target_url));status,detail=verify(token,anchor,str(cid),str(sid),data,when)
        except Unresolved as e:status,detail='Unresolved',str(e);sid=None
        except Exception as e:status,detail='Rejected',str(e);sid=None
        out.append({'credential':str(cid),'subject':str(sid) if sid else None,'status':status,'detail':detail})
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('card');p.add_argument('--at',default=EVALUATION_TIME,help='Explicit evaluation timestamp (default: fixed release test instant)');p.add_argument('--anchor',default=str(ROOT/'credentials/demo-trust-anchor.json'));a=p.parse_args()
    g=parse_candidate(json.loads(Path(a.card).read_text(encoding='utf-8'),object_pairs_hook=unique));anchor=json.loads(Path(a.anchor).read_text(encoding='utf-8'));r=verify_card_credentials(g,anchor,a.at);print(json.dumps(r,indent=2));return 0 if r and all(x['status']=='Verified' for x in r) else 1
if __name__=='__main__':sys.exit(main())
