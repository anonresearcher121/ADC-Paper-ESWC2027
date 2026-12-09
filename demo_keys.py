"""Generate a NEW local demo signing key and attest to the Iris distribution.
The default run keeps the private key in memory. Optional output writes a
password-encrypted PKCS#8 PEM locally, never to the published credentials folder.
This is signing, not encryption of dataset content. Never use demo keys in production.
"""
import argparse, getpass, json, sys, uuid
from pathlib import Path
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from runtime import ROOT, F, b64, sign, verify
from verify_credentials import EVALUATION_TIME

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output-dir',type=Path,help='Optional NEW local directory for encrypted demo private key and public artefacts. No existing files will be overwritten.');args=parser.parse_args()
    if args.output_dir:
        out=args.output_dir.resolve()
        if out.exists():parser.error('Output directory must not exist')
        # Keep private keys outside the committed example/fixture folders.
        if out.is_relative_to(ROOT) and out!=ROOT/'local-keys':parser.error('Use local-keys/ (gitignored) or a directory outside this repository')
        password=getpass.getpass('Password for local demonstration private key PEM: ')
        if not password:parser.error('Password required for encrypted private PEM')
    key=Ed25519PrivateKey.generate();pub=key.public_key();tag=str(uuid.uuid4());issuer='urn:adc:local-demo:issuer:'+tag;cid='urn:adc:local-demo:credential:'+tag;kid=issuer+'#key-1'
    anchor={'issuer':issuer,'kid':kid,'publicKeyJwk':{'kty':'OKP','crv':'Ed25519','x':b64(pub.public_bytes_raw())},'scope':'New scratch demonstration key only; not the release trust anchor.'}
    payload=json.loads((ROOT/'credentials/iris-1.payload.json').read_text(encoding='utf-8'));payload.update(id=cid,issuer=issuer)
    token=sign(payload,{'alg':'EdDSA','typ':'vc+jwt','kid':kid},key);result,detail=verify(token,anchor,cid,payload['credentialSubject']['id'],(F/'iris.csv').read_bytes(),EVALUATION_TIME)
    if args.output_dir:
        out.mkdir(mode=0o700,parents=False)
        private=key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.BestAvailableEncryption(password.encode('utf-8')))
        private_path=out/'demo-private-key.encrypted.pem';private_path.write_bytes(private);private_path.chmod(0o600)
        (out/'demo-public-key.pem').write_bytes(pub.public_bytes(serialization.Encoding.PEM,serialization.PublicFormat.SubjectPublicKeyInfo))
        for name,obj in [('trust-anchor.json',anchor),('credential.payload.json',payload)]: (out/name).write_text(json.dumps(obj,indent=2)+'\n',encoding='utf-8')
        (out/'credential.vc.jwt').write_text(token,encoding='ascii')
        # Check the encrypted export round-trip with the same key, without exposing it.
        reloaded=serialization.load_pem_private_key(private,password.encode('utf-8'))
        if reloaded.public_key().public_bytes_raw()!=pub.public_bytes_raw():raise RuntimeError('PEM round-trip mismatch')
    print(json.dumps({'status':result,'detail':detail,'public_trust_anchor':anchor,'signed_credential':token,'private_key_persisted':bool(args.output_dir)},indent=2));return 0 if result=='Verified' else 1
if __name__=='__main__':sys.exit(main())
