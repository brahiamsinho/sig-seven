import json
import unicodedata
from pathlib import Path

from ..models import ReuseStatus, SpatialElement, VerificationStatus
from .photo_matching import Candidate

# Etiqueta del clasificador -> código del catálogo; las asociaciones no están verificadas en campo.
LINKS = Path(__file__).resolve().parent.parent / 'data' / 'visual_modules.json'
EVIDENCE = 'Candidato visual experimental; edificio asociado sin verificar'


def _key(label):
    return unicodedata.normalize('NFC', label)


def locate_visual_labels(labels):
    """Devuelve (etiqueta, candidato del catálogo o None) respetando el orden recibido."""
    links = {_key(label): code for label, code in json.loads(LINKS.read_text(encoding='utf-8')).items()}
    codes = [links[_key(label)] for label in labels if _key(label) in links]
    elements = SpatialElement.objects.filter(code__in=codes).exclude(
        verification_status=VerificationStatus.REJECTED).exclude(
        source__reuse_status=ReuseStatus.BLOCKED).select_related('source', 'category', 'zone')
    by_code = {element.code: element for element in elements}
    located = []
    for label in labels:
        element = by_code.get(links.get(_key(label)))
        located.append((label, Candidate('element', element, 'VISUAL', EVIDENCE, element) if element else None))
    return located
