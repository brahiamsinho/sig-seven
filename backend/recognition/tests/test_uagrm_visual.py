from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase
from PIL import Image

from recognition.integrations.uagrm_visual import _clean_image, _reference_paths, analyze_visual_photo, _parse_selection


def photo():
    output = BytesIO()
    Image.new('RGB', (64, 64), 'red').save(output, 'JPEG')
    return output.getvalue()


class UagrmVisualTests(SimpleTestCase):
    def test_structured_selection_maps_candidates_and_rejects_bad_responses(self):
        candidates = ['Módulo 236', 'Módulo 225']
        self.assertEqual(_parse_selection('{"selection":"candidate_1"}', candidates), ['Módulo 236'])
        self.assertEqual(_parse_selection('{"selection":"none"}', candidates), [])
        for raw in ('{"selection":"candidate_3"}', 'Módulo 236', '{"selection":null}', '{}'):
            with self.assertRaises(ValueError):
                _parse_selection(raw, candidates)

    def test_clean_image_removes_metadata(self):
        source = BytesIO()
        exif = Image.Exif()
        exif[270] = 'private metadata'
        Image.new('RGB', (64, 64), 'red').save(source, 'JPEG', exif=exif, comment=b'private comment')
        image, encoded = _clean_image(source.getvalue())
        self.assertEqual(image.mode, 'RGB')
        with Image.open(BytesIO(encoded)) as decoded:
            self.assertFalse(decoded.getexif())
        self.assertNotIn(b'private comment', encoded)

    @patch('recognition.integrations.uagrm_visual._reference_paths')
    @patch('recognition.integrations.uagrm_visual._assets')
    @patch('openai.OpenAI')
    def test_unknown_provider_response_is_rejected(self, client, assets, paths):
        import torch
        classifier = {'clases': ['225', '236', '244'],
                      'coeficientes': [[1, 0], [0, 1], [1, 1]], 'interceptos': [0, 0, 0]}
        processor = MagicMock(return_value={})
        model = MagicMock()
        model.get_image_features.return_value = torch.tensor([[1.0, 1.0]])
        assets.return_value = torch, classifier, processor, model
        reference = MagicMock()
        reference.read_bytes.return_value = photo()
        paths.return_value = {name: [reference] for name in classifier['clases']}
        client.return_value.responses.create.return_value.output_text = '{"selection":"none"}'
        with patch.dict('os.environ', {'OPENAI_API_KEY': 'test-key'}):
            self.assertEqual(analyze_visual_photo(photo()), [])
        self.assertFalse(client.return_value.responses.create.call_args.kwargs['store'])
        client.return_value.responses.create.return_value.output_text = 'Inventado'
        with patch.dict('os.environ', {'OPENAI_API_KEY': 'test-key'}):
            with self.assertRaises(ValueError):
                analyze_visual_photo(photo())

    @patch('recognition.integrations.uagrm_visual._reference_paths')
    @patch('recognition.integrations.uagrm_visual._assets')
    @patch('openai.OpenAI')
    def test_sends_every_reference_of_the_top_three_candidates_only(self, client, assets, paths):
        import torch
        classifier = {'clases': ['225', '236', '244', '264'],
                      'coeficientes': [[1, 0], [0, 1], [1, 1], [-1, -1]], 'interceptos': [0, 0, 0, 0]}
        model = MagicMock()
        model.get_image_features.return_value = torch.tensor([[1.0, 1.0]])
        assets.return_value = torch, classifier, MagicMock(return_value={}), model
        references = {}
        for name, count in {'225': 2, '236': 3, '244': 1, '264': 4}.items():
            reference = MagicMock()
            reference.read_bytes.return_value = photo()
            references[name] = [reference] * count
        paths.return_value = references
        client.return_value.responses.create.return_value.output_text = '{"selection":"candidate_2"}'
        with patch.dict('os.environ', {'OPENAI_API_KEY': 'test-key'}):
            self.assertEqual(analyze_visual_photo(photo()), ['236'])
        parts = client.return_value.responses.create.call_args.kwargs['input'][0]['content']
        texts = [part['text'] for part in parts if part['type'] == 'input_text']
        self.assertEqual([texts.count(f'Referencia: {name}') for name in references], [2, 3, 1, 0])
        # Six references plus the query photo.
        self.assertEqual(sum(part['type'] == 'input_image' for part in parts), 7)
        client.return_value.responses.create.assert_called_once()
        format_spec = client.return_value.responses.create.call_args.kwargs['text']['format']
        self.assertTrue(format_spec['strict'])
        self.assertEqual(format_spec['schema']['properties']['selection']['enum'],
                         ['none', 'candidate_1', 'candidate_2', 'candidate_3'])

    def test_reference_paths_returns_all_files_and_rejects_empty_label(self):
        with TemporaryDirectory() as folder:
            root = Path(folder) / 'photos' / '236'
            root.mkdir(parents=True)
            for name in ('a.jpg', 'b.jpg'):
                (root / name).write_bytes(photo())
            with patch('recognition.integrations.uagrm_visual.DATA', Path(folder)):
                found = _reference_paths({'referencias': {'236': ['236/a.jpg', '236/b.jpg']}})
                self.assertEqual([path.name for path in found['236']], ['a.jpg', 'b.jpg'])
                with self.assertRaises(ValueError):
                    _reference_paths({'referencias': {'236': []}})
