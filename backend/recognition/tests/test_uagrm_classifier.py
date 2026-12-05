from django.test import SimpleTestCase

from recognition.services.uagrm_classifier import classify_vector, InvalidClassifier


class UagrmClassifierTests(SimpleTestCase):
    def test_rank_labels_from_normalized_visual_vector(self):
        model = {'clases': ['225', '236'], 'coeficientes': [[1, 0], [0, 1]],
                 'interceptos': [0, 0]}
        self.assertEqual(classify_vector([3, 4], model), ['236', '225'])

    def test_reject_invalid_dimensions_and_zero_vector(self):
        model = {'clases': ['225', '236'], 'coeficientes': [[1, 0], [0, 1]],
                 'interceptos': [0, 0]}
        with self.assertRaises(InvalidClassifier):
            classify_vector([0, 0], model)
        with self.assertRaises(InvalidClassifier):
            classify_vector([1], model)
