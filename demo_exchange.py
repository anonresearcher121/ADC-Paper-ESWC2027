"""Deterministic protocol-independent illustration of Figure 3, not an LLM or A2A/MCP deployment."""
import copy,json
from runtime import *
from preflight_erratum import parse_candidate
from validate_adc import validate_doc
from verify_credentials import verify_card_credentials

BASE='https://example.org/adc-exchange-demo/'
def run():
    original=json.loads((ROOT/'examples/text.adc.jsonld').read_text(encoding='utf-8'))
    anchor=json.loads((ROOT/'credentials/demo-trust-anchor.json').read_text(encoding='utf-8'))
    initial=copy.deepcopy(original);revised=copy.deepcopy(original)
    def envelope(doc):return next(n for n in doc['@graph'] if 'adc:AgenticDataCard' in n.get('@type',[]))
    def recordset(doc):return next(n for n in doc['@graph'] if n['@id'].endswith('/records/toy'))
    # Create separate demonstration card revisions, leaving the full published card intact.
    for n,doc in enumerate((initial,revised),1):
        env=envelope(doc);env['@id']=BASE+f'card/{n}';env['dcat:version']=str(n)
        env.pop('prov:wasGeneratedBy',None);env['prov:wasRevisionOf']={'@id':BASE+'card/1'} if n==2 else {'@id':envelope(original)['@id']}
    required_source=recordset(revised)['prov:wasDerivedFrom']['@id'];recordset(initial).pop('prov:wasDerivedFrom')
    transcript=[]
    def emit(sender,receiver,message,**details):transcript.append(dict(sender=sender,receiver=receiver,message=message,**details))
    def evaluate(doc):
        g=parse_candidate(doc);rs=URIRef(recordset(doc)['@id']);sources=set(g.objects(rs,prov.wasDerivedFrom));checks=validate_doc(doc);creds=verify_card_credentials(g,anchor)
        # No acceptance when the normative conformance gate is blocked.
        if checks['status']=='FAIL' or any(x['status']=='Rejected' for x in creds):decision='Reject'
        elif sources and sources!={URIRef(required_source)}:decision='Reject'
        elif not sources:decision='Negotiate'
        elif checks['status']!='PASS' or not creds or any(x['status']!='Verified' for x in creds):decision='Unresolved'
        else:decision='Accept'
        return {'decision':decision,'conformance':checks['status'],'credentials':[x['status'] for x in creds],'direct_subset_source':[str(x) for x in sources]}
    emit('receiver','supplier','Request dataset with direct source provenance for toy RecordSet and verified distribution checksums')
    emit('supplier','receiver','Offer dataset/access reference and initial ADC',card=envelope(initial)['@id'])
    r1=evaluate(initial);emit('receiver','supplier','Negotiate: request direct source relationship for toy RecordSet',evaluation=r1)
    emit('supplier','receiver','Supply revised ADC with source relationship; underlying dataset unchanged',card=envelope(revised)['@id'],revision_of=envelope(initial)['@id'])
    r2=evaluate(revised);emit('receiver','supplier',r2['decision']+' after re-evaluation',evaluation=r2)
    return {'scenario':'Illustrative Fig. 3; exactly one negotiation round','required_source':required_source,'transcript':transcript,'initial':r1,'final':r2}
if __name__=='__main__':
    r=run();print(json.dumps(r,indent=2));sys.exit(0 if r['final']['decision']=='Accept' else 2 if r['final']['decision']=='Unresolved' else 1)
