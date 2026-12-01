"""Métricas de la respuesta del LLM (sin depender del LLM, para poder probarlas).

Fidelidad: ¿el LLM narra la misma secuencia de calles que la ruta que le dio la herramienta?
Calles inventadas: nombres que el LLM menciona y que no aparecen en el texto de la herramienta.
Consistencia: fracción de pares de repeticiones con la misma secuencia de calles."""
import json
import re
import unicodedata
from difflib import SequenceMatcher
from itertools import combinations


def norm(name):
    """Minúsculas, sin acentos ni espacios repetidos: 'Av. Eugenio  Garza Sada' -> 'av. eugenio garza sada'."""
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s).strip().lower()


def collapse(seq):
    """Quita repeticiones consecutivas: [A, A, B, A] -> [A, B, A]."""
    out = []
    for x in seq:
        if not out or out[-1] != x:
            out.append(x)
    return out


def street_sequence(road, route):
    """Secuencia de calles (normalizada) que recorre una ruta de nodos."""
    return collapse([norm(road.name[e]) for e in zip(route, route[1:])])


def streets_in_text(text):
    """Nombres de calle que aparecen en el texto de la herramienta (líneas 'Calle|a>b|seg')."""
    return {norm(line.split("|")[0]) for line in text.splitlines() if line.count("|") == 2}


def parse_answer(raw):
    """Extrae la lista 'calles' del JSON que devuelve el LLM. (lista normalizada, json_valido)."""
    try:
        data = json.loads(raw)
        calles = data.get("calles", [])
        if not isinstance(calles, list):
            return [], False
        return collapse([norm(c) for c in calles if isinstance(c, str) and c.strip()]), True
    except (json.JSONDecodeError, AttributeError):
        return [], False


def named(seq):
    """Solo calles con nombre: los tramos 'sin nombre (...)' de OSM (enlaces, accesos) no son instrucciones
    que una persona daría, y el LLM tiende a omitirlos. Se quitan de la respuesta y de la referencia."""
    return collapse([x for x in seq if not x.startswith("sin nombre")])


def fidelity(answer, reference):
    """(exacta, similitud). exacta: misma secuencia; similitud: razón de SequenceMatcher en [0, 1]."""
    return answer == reference, SequenceMatcher(None, answer, reference).ratio()


def invented(answer, text):
    """Calles que el LLM menciona y que no están en el texto que recibió."""
    known = streets_in_text(text)
    return [c for c in answer if c not in known]


def agreement(sequences):
    """Fracción de pares de repeticiones con secuencia idéntica (1.0 si hay una sola)."""
    pairs = list(combinations([tuple(s) for s in sequences], 2))
    return 1.0 if not pairs else sum(a == b for a, b in pairs) / len(pairs)
