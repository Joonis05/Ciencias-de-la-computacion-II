# Ciencias de la computacion II

## Ejecución

- **Ejecutable independiente:** Doble clic en `Ciencias2.exe` (ubicado en la raíz).
- **Desde código fuente:**
  ```bash
  python src/app.py
  ```

## Estructura del Proyecto

- `Ciencias2.exe`: Ejecutable compilado para Windows listo para usar sin requerir Python instalado.
- `src/`: Carpeta con todo el código fuente del proyecto (`app.py` y el paquete `views/`).

## Grafos – módulos nuevos

- **Representación de la Información** (`src/views/grafos_representacion.py`): matriz de distancias (Floyd, con iteraciones J = 1..n),
  matriz de incidencia, adyacencia de vértices y de aristas, circuitos, circuitos fundamentales, conjuntos de corte,
  conjuntos de corte fundamentales y circuitos dirigidos con Floyd. Se elige árbol de expansión **mínimo o máximo**;
  el grafo se colorea paso a paso (verde = mínimo, rojo = máximo, ramas verdes / cuerdas naranja).
- **Floyd** (`src/views/grafos_floyd.py`): camino **mínimo, máximo o ambos** entre dos vértices dibujado en color sobre el grafo,
  matrices de cada iteración, tabla de caminos entre todos los pares y circuitos. El máximo usa Floyd (`>`) cuando el grafo es
  dirigido sin circuitos; si hay circuitos o aristas no dirigidas usa búsqueda exhaustiva de camino simple (se indica en pantalla).
- Lógica sin interfaz en `src/views/grafo_calculos.py`; editor reutilizable en `src/views/grafo_editor.py`; dibujo en `src/views/grafo_lienzo.py`.
