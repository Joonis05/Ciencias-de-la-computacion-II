import customtkinter as ctk
from views.base_view import BaseView


class ViewManager(ctk.CTkFrame):

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)

        self._views: dict[str, type[BaseView]] = {}

        self._history: list[str] = []

        self._current_view: BaseView | None = None

        # Clave de la vista que se está construyendo (para los breadcrumbs).
        self._building_key: str | None = None

        self._register_views()

    def _register_views(self):
        from views.inicio import InicioView
        from views.busquedas import BusquedasView
        from views.busquedas_internas import BusquedasInternasView
        from views.busquedas_externas import BusquedasExternasView
        from views.secuencial import SecuencialView
        from views.binaria import BinariaView
        from views.transformacion_claves import TransformacionClavesView
        from views.Residuos import ResiduosView
        from views.Arbol_digital import ArbolDigitalView
        from views.Arbol_trie import ArbolTrieView
        from views.Arbol_multiple import ArbolMultipleView
        from views.huffman import HuffmanView
        from views.grafos import GrafosView
        from views.ext_secuencial import BusquedaSecuencialExternaView
        from views.ext_binaria import BusquedaBinariaExternaView
        from views.ext_transformacion_claves import BusquedaTransformacionClavesExternaView
        from views.ext_dinamicas import BusquedaDinamicaExternaView
        from views.indices import IndicesView
        from views.grafos_operaciones import GrafosOperacionesView
        from views.grafos_productos import GrafosProductosView
        from views.grafos_arboles import GrafosArbolesView
        from views.grafos_representacion import GrafosRepresentacionView
        from views.grafos_floyd import GrafosFloydView

        self._views = {
            "inicio": InicioView,
            "busquedas": BusquedasView,
            "busquedas_internas": BusquedasInternasView,
            "busquedas_externas": BusquedasExternasView,
            "secuencial": SecuencialView,
            "binaria": BinariaView,
            "transformacion_claves": TransformacionClavesView,
            "residuos": ResiduosView,
            "arbol_digital": ArbolDigitalView,
            "arbol_trie": ArbolTrieView,
            "arbol_multiple": ArbolMultipleView,
            "huffman": HuffmanView,
            "grafos": GrafosView,
            "ext_secuencial": BusquedaSecuencialExternaView,
            "ext_binaria": BusquedaBinariaExternaView,
            "ext_transformacion_claves": BusquedaTransformacionClavesExternaView,
            "ext_dinamicas": BusquedaDinamicaExternaView,
            "indices": IndicesView,
            "grafos_operaciones": GrafosOperacionesView,
            "grafos_productos": GrafosProductosView,
            "grafos_arboles": GrafosArbolesView,
            "grafos_representacion": GrafosRepresentacionView,
            "grafos_floyd": GrafosFloydView,
        }

    def show_view(self, view_key: str):
        if view_key not in self._views:
            raise KeyError(f"Vista '{view_key}' no registrada.")

        if self._current_view is not None:
            self._history.append(self._current_view.view_key)
            self._current_view.destroy()

        view_class = self._views[view_key]
        self._building_key = view_key
        self._current_view = view_class(self, view_manager=self)
        self._building_key = None
        self._current_view.view_key = view_key
        self._current_view.pack(fill="both", expand=True)

    def go_back(self):
        if self._history:
            previous_key = self._history.pop()
            if self._current_view is not None:
                self._current_view.destroy()
            self._current_view = None
            view_class = self._views[previous_key]
            self._building_key = previous_key
            self._current_view = view_class(self, view_manager=self)
            self._building_key = None
            self._current_view.view_key = previous_key
            self._current_view.pack(fill="both", expand=True)

    def go_home(self):
        self._history.clear()
        if self._current_view is not None:
            self._current_view.destroy()
        self._current_view = None
        self.show_view("inicio")

    def get_breadcrumbs(self) -> list[str]:
        LABELS = {
            "inicio": "Inicio",
            "busquedas": "Búsquedas",
            "busquedas_internas": "Búsquedas Internas",
            "busquedas_externas": "Búsquedas Externas",
            "secuencial": "Secuencial",
            "binaria": "Binaria",
            "transformacion_claves": "Transformación de Claves",
            "residuos": "Búsqueda por Residuos",
            "arbol_digital": "Árbol Digital",
            "arbol_trie": "Árbol Trie",
            "arbol_multiple": "Residuos Múltiples",
            "huffman": "Árboles de Huffman",
            "grafos": "Grafos",
            "ext_secuencial": "Secuencial",
            "ext_binaria": "Binaria",
            "ext_transformacion_claves": "Transformación de Claves",
            "ext_dinamicas": "Dinámicas",
            "indices": "Índices",
            "grafos_operaciones": "Operaciones",
            "grafos_productos": "Productos",
            "grafos_arboles": "Árboles como Grafos",
            "grafos_representacion": "Representación",
            "grafos_floyd": "Floyd",
        }
        crumbs = [LABELS.get(k, k) for k in self._history]
        current_key = self._building_key
        if current_key is None and self._current_view:
            current_key = self._current_view.view_key
        if current_key:
            crumbs.append(LABELS.get(current_key, ""))
        return crumbs