"""Proposed ADC v0.2 implementation erratum E1, not a change to frozen WP1.
Reject invalid JSON-LD value/set/list object combinations before RDFLib may discard them.
This is a narrow guard, not a complete independent JSON-LD validator.
"""
from runtime import parse_document,unique,Invalid,json,Path

def guard(x):
 if isinstance(x,list):
  for v in x:guard(v)
 elif isinstance(x,dict):
  keys=set(x)
  if '@value' in keys:
   if keys-{'@value','@type','@language'} or {'@type','@language'}<=keys or isinstance(x['@value'],(dict,list)):
    raise Invalid('Invalid JSON-LD value object')
   if '@language' in keys and (not isinstance(x['@language'],str) or not isinstance(x['@value'],str)):
    raise Invalid('Invalid language-tagged value')
   if '@type' in keys and not isinstance(x['@type'],str):raise Invalid('Invalid value datatype')
  if '@set' in keys or '@list' in keys:
   if len(keys)!=1:raise Invalid('Invalid JSON-LD set/list object')
  for v in x.values():guard(v)
def parse_candidate(doc):guard(doc);return parse_document(doc)
