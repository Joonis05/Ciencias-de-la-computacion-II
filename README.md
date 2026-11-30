# Ciencias de la computacion II


## Grafos – módulos nuevos

- **Representación de la Información** (`views/grafos_representacion.py`): matriz de distancias (Floyd, con iteraciones J = 1..n),
  matriz de incidencia, adyacencia de vértices y de aristas, circuitos, circuitos fundamentales, conjuntos de corte,
  conjuntos de corte fundamentales y circuitos dirigidos con Floyd. Se elige árbol de expansión **mínimo o máximo**;
  el grafo se colorea paso a paso (verde = mínimo, rojo = máximo, ramas verdes / cuerdas naranja).
- **Floyd** (`views/grafos_floyd.py`): camino **mínimo, máximo o ambos** entre dos vértices dibujado en color sobre el grafo,
  matrices de cada iteración, tabla de caminos entre todos los pares y circuitos. El máximo usa Floyd (`>`) cuando el grafo es
  dirigido sin circuitos; si hay circuitos o aristas no dirigidas usa búsqueda exhaustiva de camino simple (se indica en pantalla).
- Lógica sin interfaz en `views/grafo_calculos.py`; editor reutilizable en `views/grafo_editor.py`; dibujo en `views/grafo_lienzo.py`.
