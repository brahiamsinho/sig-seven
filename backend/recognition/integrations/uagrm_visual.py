import base64
import json
import os
import unicodedata
from functools import lru_cache
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps

from recognition.services.uagrm_classifier import classify_vector


DATA = Path('/app/var/recognition_uagrm')
MODEL = '/app/var/clip-uagrm'


@lru_cache(maxsize=1)
def _assets():
    import torch
    from transformers import CLIPModel, CLIPProcessor

    classifier = json.loads((DATA / 'classifier.json').read_text(encoding='utf-8'))
    if classifier.get('extractor_visual') != 'openai/clip-vit-base-patch32':
        raise ValueError('Extractor incompatible')
    processor = CLIPProcessor.from_pretrained(MODEL, local_files_only=True)
    model = CLIPModel.from_pretrained(MODEL, local_files_only=True).eval()
    return torch, classifier, processor, model


def _clean_image(content):
    with Image.open(BytesIO(content)) as original:
        image = ImageOps.exif_transpose(original).convert('RGB')
        image.thumbnail((1024, 1024))
        # Pillow copia el comentario JPEG original al volver a guardar.
        image.info.clear()
        output = BytesIO()
        image.save(output, format='JPEG', quality=85)
        return image, output.getvalue()


def _reference_paths(classifier):
    root = DATA / 'photos'
    files = {unicodedata.normalize('NFC', str(path.relative_to(root)).replace('\\', '/')): path
             for path in root.rglob('*') if path.is_file()}
    result = {}
    for label, paths in classifier['referencias'].items():
        if not paths:
            raise ValueError('Falta una referencia')
        result[label] = [files[unicodedata.normalize('NFC', path)] for path in paths]
    return result


def _encoded(content):
    return 'data:image/jpeg;base64,' + base64.b64encode(content).decode('ascii')


def _parse_selection(raw, candidates):
    try:
        result = json.loads(raw)
        if not isinstance(result, dict) or set(result) != {'selection'}:
            raise ValueError('Respuesta de reconocimiento inválida')
        selection = result['selection']
        options = {f'candidate_{index}': name for index, name in enumerate(candidates, start=1)}
        if selection == 'none':
            return []
        if not isinstance(selection, str) or selection not in options:
            raise ValueError('Respuesta de reconocimiento inválida')
        return [options[selection]]
    except (TypeError, json.JSONDecodeError) as error:
        raise ValueError('Respuesta de reconocimiento inválida') from error


def analyze_visual_photo(content):
    from openai import OpenAI

    torch, classifier, processor, model = _assets()
    image, clean = _clean_image(content)
    inputs = processor(images=image, return_tensors='pt')
    with torch.no_grad():
        output = model.get_image_features(**inputs)
    vector = output if isinstance(output, torch.Tensor) else output.pooler_output
    candidates = classify_vector(vector.squeeze(0).tolist(), classifier)[:3]
    references = _reference_paths(classifier)
    parts = [{'type': 'input_text', 'text': (
        'Compara la foto final con las referencias. Devuelve el identificador del candidato '
        'solo si hay evidencia suficiente; de lo contrario devuelve none. No inventes.'
    )}]
    for index, label in enumerate(candidates, start=1):
        parts.append({'type': 'input_text', 'text': f'candidate_{index}: {label}'})
        # Todas las vistas del candidato: una sola foto puede no mostrar el mismo lado del edificio.
        for path in references[label]:
            _, reference = _clean_image(path.read_bytes())
            parts.extend([{'type': 'input_text', 'text': f'Referencia: {label}'},
                          {'type': 'input_image', 'image_url': _encoded(reference)}])
    parts.extend([{'type': 'input_text', 'text': 'Foto de consulta:'},
                  {'type': 'input_image', 'image_url': _encoded(clean)}])
    response = OpenAI(api_key=os.environ['OPENAI_API_KEY'], max_retries=0, timeout=30).responses.create(
        model='gpt-4o-mini', input=[{'role': 'user', 'content': parts}], store=False,
        text={'format': {'type': 'json_schema', 'name': 'module_selection', 'strict': True,
                         'schema': {'type': 'object', 'properties': {'selection': {
                             'type': 'string', 'enum': ['none'] + [
                                 f'candidate_{i}' for i in range(1, len(candidates) + 1)]}},
                                    'required': ['selection'], 'additionalProperties': False}}},
    )
    return _parse_selection(response.output_text, candidates)
