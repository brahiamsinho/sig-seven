import math


class InvalidClassifier(ValueError):
    pass


def classify_vector(vector, model):
    """Ordena candidatos; las puntuaciones no son probabilidades calibradas."""
    try:
        vector = [float(value) for value in vector]
        classes = model['clases']
        rows = model['coeficientes']
        offsets = model['interceptos']
        norm = math.sqrt(sum(value * value for value in vector))
        if (not vector or not math.isfinite(norm) or norm == 0 or
                len(classes) < 2 or len(rows) != len(classes) or len(offsets) != len(classes)):
            raise InvalidClassifier('Clasificador inválido.')
        scores = []
        for name, row, offset in zip(classes, rows, offsets):
            if not isinstance(name, str) or len(row) != len(vector):
                raise InvalidClassifier('Dimensiones incompatibles.')
            score = sum(float(a) * b / norm for a, b in zip(row, vector)) + float(offset)
            if not math.isfinite(score):
                raise InvalidClassifier('Puntuación inválida.')
            scores.append((score, name))
        return [name for _, name in sorted(scores, reverse=True)]
    except (KeyError, TypeError, ValueError, OverflowError) as error:
        raise InvalidClassifier('Clasificador inválido.') from error
