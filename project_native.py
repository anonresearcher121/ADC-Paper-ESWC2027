"""Bounded Croissant native export adapter for the pinned mlcroissant loader.
The frozen ADC uses the HTTP Schema.org namespace from the 1.1 specification
appendix. The loader expects HTTPS. Only the derived native document is adapted.
"""
from copy import deepcopy
from project import project


def project_native(graph, local_base=None):
    doc, missing = project(graph, local_base=local_base)
    doc = deepcopy(doc)
    doc['@context']['@vocab'] = 'https://schema.org/'
    doc['@context']['sc'] = 'https://schema.org/'
    for term in ('replace', 'samplingRate', 'repeated', 'path'):
        doc['@context'][term] = 'cr:' + term
    # The original projector emits CURIEs for all Schema.org types/properties;
    # changing the context maps these terms without rewriting resource identifiers.
    return doc, missing
