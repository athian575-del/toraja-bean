"""Mesin graf modul aplikasi murni (agnostik, BFS kiri->kanan tahan siklus, hub in-degree, & fokus 3-kolom)."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Iterable

from .config import natural_sort_key

if TYPE_CHECKING:
    from .analyzer import DependencyAnalyzer

DEFAULT_APP_HUB_THRESHOLD = 4

_DYNAMIC_MECH_TOKENS: tuple[str, ...] = (
    "importlib",
    "import_module",
    "pkgutil",
    "subprocess",
    "os.system",
    "runpy",
    "dynamic router",
)

_UNREF_STATUSES: frozenset[str] = frozenset({"UNREF", "ASSET-UNREF"})


def _is_dynamic_mechanism(mech: str) -> bool:
    low = mech.lower()
    return any(tok in low for tok in _DYNAMIC_MECH_TOKENS)


def _node_folder(rel_path: str) -> str:
    if "/" in rel_path:
        return rel_path.rsplit("/", 1)[0]
    return "<root>"


def _node_name(rel_path: str) -> str:
    if "/" in rel_path:
        return rel_path.rsplit("/", 1)[1]
    return rel_path


def _infer_kind(rel_path: str, status: str) -> str:
    if status.startswith("ASSET"):
        return "asset"
    low = rel_path.lower()
    if low.endswith((".py", ".pyw")):
        return "python"
    return "asset"


@dataclass
class AppNode:
    """Satu simpul modul/aset aplikasi dalam graf alur eksekusi."""

    key: str
    name: str
    folder: str
    status: str  # ANCHOR | LINKED | UNREF | ASSET-LINKED | ASSET-UNREF
    kind: str = "python"  # python | asset
    line_count: int = -1
    bfs_depth: int = -1

    @property
    def is_unref(self) -> bool:
        return self.status in _UNREF_STATUSES

    def to_dict(self) -> dict[str, object]:
        return {
            "key": self.key,
            "name": self.name,
            "folder": self.folder,
            "status": self.status,
            "kind": self.kind,
            "line_count": self.line_count,
            "bfs_depth": self.bfs_depth,
            "is_unref": self.is_unref,
        }


@dataclass(frozen=True)
class AppEdge:
    """Satu sisi berarah teragregasi: from_key (pemanggil) -> to_key (dipanggil)."""

    edge_id: str
    from_key: str
    to_key: str
    mechanisms: tuple[str, ...]
    is_dynamic: bool
    is_self_loop: bool
    is_mutual_cycle: bool
    label: str

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.edge_id,
            "from": self.from_key,
            "to": self.to_key,
            "mechanisms": list(self.mechanisms),
            "is_dynamic": self.is_dynamic,
            "is_self_loop": self.is_self_loop,
            "is_mutual_cycle": self.is_mutual_cycle,
            "label": self.label,
        }


@dataclass
class ActiveAppGraph:
    """Snapshot subgraf modul aplikasi aktif beserta lajur BFS kiri->kanan dan filter hub."""

    active_nodes: list[AppNode] = field(default_factory=list)
    active_keys: set[str] = field(default_factory=set)
    active_edges: list[AppEdge] = field(default_factory=list)
    visible_edges: list[AppEdge] = field(default_factory=list)
    suppressed_hub_edges: list[AppEdge] = field(default_factory=list)
    hub_keys: set[str] = field(default_factory=set)
    hub_threshold: int = DEFAULT_APP_HUB_THRESHOLD
    hide_hub_edges: bool = False
    include_unref: bool = False
    in_degree_active: dict[str, int] = field(default_factory=dict)
    out_degree_active: dict[str, int] = field(default_factory=dict)
    layers: list[list[str]] = field(default_factory=list)
    layer_index: dict[str, int] = field(default_factory=dict)
    mutual_cycles: list[tuple[str, str]] = field(default_factory=list)


class AppGraphEngine:
    """Mesin analisis graf ketergantungan modul aplikasi 100% agnostik (pola seragam SchemaGraphEngine)."""

    def __init__(self) -> None:
        self.anchor_key: str = ""
        self.nodes_by_key: dict[str, AppNode] = {}
        self.ordered_keys: list[str] = []
        self.edges: list[AppEdge] = []

        # Peta ketetanggaan graf penuh (mengecualikan self-loop)
        self.callers_of: dict[str, set[str]] = {}  # callee -> set(caller)
        self.targets_of: dict[str, set[str]] = {}  # caller -> set(callee)
        self.self_loop_keys: set[str] = set()

        # Derajat graf penuh
        self.in_degree: dict[str, int] = {}
        self.out_degree: dict[str, int] = {}

    def clear(self) -> None:
        """Kosongkan seluruh struktur graf di RAM (kepatuhan Zero-Retention)."""
        self.anchor_key = ""
        self.nodes_by_key.clear()
        self.ordered_keys.clear()
        self.edges.clear()
        self.callers_of.clear()
        self.targets_of.clear()
        self.self_loop_keys.clear()
        self.in_degree.clear()
        self.out_degree.clear()

    def load_from_analyzer(self, analyzer: DependencyAnalyzer) -> None:
        """Bangun graf modul & aset langsung dari hasil DependencyAnalyzer.analyze() secara read-only."""
        root = analyzer.root_dir.resolve()

        def _to_rel(fp: Path) -> str:
            try:
                return fp.resolve().relative_to(root).as_posix()
            except ValueError:
                return fp.name

        anchor_rel = _to_rel(analyzer.anchor_file) if analyzer.anchor_file else ""
        linked_rels = {_to_rel(p) for p in analyzer.linked_files}
        all_py_rels = {_to_rel(p) for p in analyzer.all_local_py}

        linked_assets = getattr(analyzer, "linked_assets", set())
        all_assets = getattr(analyzer, "all_local_assets", set())
        asset_linked_rels = {_to_rel(p) for p in linked_assets}
        asset_unref_rels = {_to_rel(p) for p in all_assets if p not in linked_assets}

        line_counts: dict[str, int] = {}
        for fp, cnt in analyzer.line_cache.items():
            line_counts[_to_rel(fp)] = cnt

        self.load_graph(
            anchor_rel=anchor_rel,
            execution_edges=analyzer.execution_edges,
            linked_rels=linked_rels,
            all_py_rels=all_py_rels,
            line_counts=line_counts,
            asset_linked_rels=asset_linked_rels,
            asset_unref_rels=asset_unref_rels,
        )

    def load_graph(
        self,
        anchor_rel: str,
        execution_edges: Iterable[tuple[str, str, str]],
        linked_rels: Iterable[str] = (),
        all_py_rels: Iterable[str] = (),
        line_counts: dict[str, int] | None = None,
        asset_linked_rels: Iterable[str] = (),
        asset_unref_rels: Iterable[str] = (),
    ) -> None:
        """Muat data graf modul & sisi eksekusi secara deterministik dan tahan siklus."""
        self.clear()
        self.anchor_key = anchor_rel.strip()
        lcounts = line_counts or {}

        linked_set = {s.strip() for s in linked_rels if s and s.strip()}
        all_py_set = {s.strip() for s in all_py_rels if s and s.strip()}
        asset_linked_set = {s.strip() for s in asset_linked_rels if s and s.strip()}
        asset_unref_set = {s.strip() for s in asset_unref_rels if s and s.strip()}

        # Agregasi sisi (from_key, to_key) -> daftar mekanisme unik
        edge_mechs: dict[tuple[str, str], list[str]] = {}
        edge_nodes: set[str] = set()
        for raw_src, raw_dst, raw_mech in execution_edges:
            src = raw_src.strip()
            dst = raw_dst.strip()
            if not src or not dst:
                continue
            edge_nodes.add(src)
            edge_nodes.add(dst)
            mechs = edge_mechs.setdefault((src, dst), [])
            mech_clean = raw_mech.strip() or "import"
            if mech_clean not in mechs:
                mechs.append(mech_clean)

        all_node_keys: set[str] = set(linked_set) | all_py_set | asset_linked_set | asset_unref_set | edge_nodes
        if self.anchor_key:
            all_node_keys.add(self.anchor_key)

        def _classify_status(key: str) -> str:
            if self.anchor_key and key == self.anchor_key:
                return "ANCHOR"
            if key in asset_linked_set:
                return "ASSET-LINKED"
            if key in linked_set:
                return "LINKED"
            if key in all_py_set:
                return "UNREF"
            if key in asset_unref_set:
                return "ASSET-UNREF"
            if key in edge_nodes:
                return "LINKED" if key.lower().endswith((".py", ".pyw")) else "ASSET-LINKED"
            return "UNREF"

        ordered = sorted(
            all_node_keys,
            key=lambda k: (k != self.anchor_key, natural_sort_key(k)),
        )
        self.ordered_keys = ordered

        for key in self.ordered_keys:
            st = _classify_status(key)
            self.nodes_by_key[key] = AppNode(
                key=key,
                name=_node_name(key),
                folder=_node_folder(key),
                status=st,
                kind=_infer_kind(key, st),
                line_count=lcounts.get(key, -1),
                bfs_depth=-1,
            )
            self.callers_of[key] = set()
            self.targets_of[key] = set()

        # Bangun sisi teragregasi + deteksi self-loop & mutual cycle
        edge_pairs = set(edge_mechs.keys())
        seq = 0
        for src, dst in sorted(
            edge_pairs,
            key=lambda p: (natural_sort_key(p[0]), natural_sort_key(p[1])),
        ):
            seq += 1
            mechs_tuple = tuple(edge_mechs[(src, dst)])
            is_self = src == dst
            is_mutual = (not is_self) and ((dst, src) in edge_pairs)
            is_dyn = any(_is_dynamic_mechanism(m) for m in mechs_tuple)
            if len(mechs_tuple) <= 2:
                label = "; ".join(mechs_tuple)
            else:
                label = f"{mechs_tuple[0]}; {mechs_tuple[1]} (+{len(mechs_tuple) - 2})"

            edge = AppEdge(
                edge_id=f"ae{seq}",
                from_key=src,
                to_key=dst,
                mechanisms=mechs_tuple,
                is_dynamic=is_dyn,
                is_self_loop=is_self,
                is_mutual_cycle=is_mutual,
                label=label,
            )
            self.edges.append(edge)

            if is_self:
                self.self_loop_keys.add(src)
                continue

            self.targets_of[src].add(dst)
            self.callers_of[dst].add(src)

        for key in self.ordered_keys:
            self.in_degree[key] = len(self.callers_of[key])
            self.out_degree[key] = len(self.targets_of[key])

        # Hitung kedalaman BFS dari anchor (anti-siklus)
        if self.anchor_key and self.anchor_key in self.nodes_by_key:
            self.nodes_by_key[self.anchor_key].bfs_depth = 0
            queue: deque[str] = deque([self.anchor_key])
            while queue:
                curr = queue.popleft()
                next_depth = self.nodes_by_key[curr].bfs_depth + 1
                for dst in sorted(self.targets_of.get(curr, set()), key=natural_sort_key):
                    node_obj = self.nodes_by_key.get(dst)
                    if node_obj is not None and node_obj.bfs_depth == -1:
                        node_obj.bfs_depth = next_depth
                        queue.append(dst)

    # ------------------------------------------------------------------
    # Analisis Hub (In-Degree), Siklus, & Penelusuran Turunan Anti-Loop
    # ------------------------------------------------------------------

    def get_hub_nodes(self, threshold: int = DEFAULT_APP_HUB_THRESHOLD) -> set[str]:
        """Kembalikan himpunan modul yang di-import oleh >= threshold modul unik lain."""
        if threshold <= 0:
            return set()
        return {k for k, deg in self.in_degree.items() if deg >= threshold}

    def max_in_degree(self) -> int:
        return max(self.in_degree.values(), default=0)

    def detect_mutual_cycles(
        self,
        allowed_keys: set[str] | None = None,
    ) -> list[tuple[str, str]]:
        """Deteksi pasangan siklus import 2-arah (A <-> B) secara agnostik."""
        scope = allowed_keys if allowed_keys is not None else set(self.nodes_by_key.keys())
        pairs: list[tuple[str, str]] = []
        seen: set[tuple[str, str]] = set()
        for a in self.ordered_keys:
            if a not in scope:
                continue
            for b in self.targets_of.get(a, set()):
                if b not in scope:
                    continue
                if a in self.targets_of.get(b, set()):
                    pair = (a, b) if a < b else (b, a)
                    if pair not in seen:
                        seen.add(pair)
                        pairs.append(pair)
        pairs.sort(key=lambda p: (natural_sort_key(p[0]), natural_sort_key(p[1])))
        return pairs

    def get_reachable_descendants(
        self,
        root_key: str,
        allowed_keys: set[str] | None = None,
    ) -> list[str]:
        """Hitung seluruh modul yang dipanggil (langsung/transitif) dari root_key secara BFS anti-siklus."""
        if root_key not in self.nodes_by_key:
            return []
        visited: set[str] = {root_key}
        queue: deque[str] = deque([root_key])
        descendants: list[str] = []

        while queue:
            curr = queue.popleft()
            for dst in sorted(self.targets_of.get(curr, set()), key=natural_sort_key):
                if dst in visited:
                    continue
                if allowed_keys is not None and dst not in allowed_keys:
                    continue
                visited.add(dst)
                descendants.append(dst)
                queue.append(dst)
        return descendants

    # ------------------------------------------------------------------
    # Subgraf Aktif, Penataan Lajur Kiri -> Kanan (BFS), & Fokus 3-Kolom
    # ------------------------------------------------------------------

    def build_active_subgraph(
        self,
        active_keys: Iterable[str] | None = None,
        include_unref: bool = False,
        hub_threshold: int = DEFAULT_APP_HUB_THRESHOLD,
        hide_hub_edges: bool = False,
    ) -> ActiveAppGraph:
        """Bangun subgraf modul aktif lengkap dengan filter UNREF, filter Hub, dan lajur BFS kiri->kanan."""
        if active_keys is None:
            candidate_set = set(self.nodes_by_key.keys())
        else:
            candidate_set = {k for k in active_keys if k in self.nodes_by_key}

        if not include_unref:
            active_set = {k for k in candidate_set if not self.nodes_by_key[k].is_unref}
        else:
            active_set = candidate_set

        active_nodes = [self.nodes_by_key[k] for k in self.ordered_keys if k in active_set]

        active_edges: list[AppEdge] = []
        callers_active: dict[str, set[str]] = {k: set() for k in active_set}
        targets_active: dict[str, set[str]] = {k: set() for k in active_set}

        for edge in self.edges:
            if edge.from_key in active_set and edge.to_key in active_set:
                active_edges.append(edge)
                if not edge.is_self_loop:
                    targets_active[edge.from_key].add(edge.to_key)
                    callers_active[edge.to_key].add(edge.from_key)

        in_deg_active = {k: len(v) for k, v in callers_active.items()}
        out_deg_active = {k: len(v) for k, v in targets_active.items()}

        hub_keys: set[str] = set()
        if hub_threshold > 0:
            hub_keys = {k for k, deg in in_deg_active.items() if deg >= hub_threshold}

        visible_edges: list[AppEdge] = []
        suppressed_hub_edges: list[AppEdge] = []

        for edge in active_edges:
            if hide_hub_edges and (not edge.is_self_loop) and (edge.to_key in hub_keys):
                suppressed_hub_edges.append(edge)
            else:
                visible_edges.append(edge)

        layers, layer_index = self._compute_bfs_layers(
            active_nodes=active_nodes,
            in_deg=in_deg_active,
            out_deg=out_deg_active,
        )
        mutual_cycles = self.detect_mutual_cycles(allowed_keys=active_set)

        return ActiveAppGraph(
            active_nodes=active_nodes,
            active_keys=active_set,
            active_edges=active_edges,
            visible_edges=visible_edges,
            suppressed_hub_edges=suppressed_hub_edges,
            hub_keys=hub_keys,
            hub_threshold=hub_threshold,
            hide_hub_edges=hide_hub_edges,
            include_unref=include_unref,
            in_degree_active=in_deg_active,
            out_degree_active=out_deg_active,
            layers=layers,
            layer_index=layer_index,
            mutual_cycles=mutual_cycles,
        )

    def _compute_bfs_layers(
        self,
        active_nodes: list[AppNode],
        in_deg: dict[str, int],
        out_deg: dict[str, int],
    ) -> tuple[list[list[str]], dict[str, int]]:
        """
        Tata modul Kiri -> Kanan berdasarkan kedalaman BFS dari anchor (100% tahan siklus 2-arah).
        Lajur 0 = Anchor, lajur berikutnya = kedalaman BFS (dirapatkan tanpa kolom kosong),
        dan modul UNREF/tak terjangkau diletakkan di lajur paling kanan.
        """
        if not active_nodes:
            return [], {}

        def _sort_key(node_key: str) -> tuple[int, int, int, tuple[tuple[int, int | str], ...]]:
            is_not_anchor = 0 if node_key == self.anchor_key else 1
            return (
                is_not_anchor,
                -in_deg.get(node_key, 0),
                -out_deg.get(node_key, 0),
                natural_sort_key(node_key),
            )

        buckets: dict[int, list[str]] = {}
        unreachable: list[str] = []

        for node in active_nodes:
            if node.bfs_depth >= 0 and not node.is_unref:
                buckets.setdefault(node.bfs_depth, []).append(node.key)
            else:
                unreachable.append(node.key)

        layers: list[list[str]] = []
        layer_index: dict[str, int] = {}

        for depth_val in sorted(buckets.keys()):
            col_keys = sorted(buckets[depth_val], key=_sort_key)
            col_idx = len(layers)
            layers.append(col_keys)
            for k in col_keys:
                layer_index[k] = col_idx

        if unreachable:
            col_keys = sorted(unreachable, key=_sort_key)
            col_idx = len(layers)
            layers.append(col_keys)
            for k in col_keys:
                layer_index[k] = col_idx

        return layers, layer_index

    def get_focus_neighborhood(
        self,
        focus_key: str,
        active_keys: set[str] | None = None,
    ) -> dict[str, object]:
        """Data Mode Fokus 3-Kolom (Pemanggil -> Modul Fokus -> Dipanggil) tahan siklus 2-arah."""
        if focus_key not in self.nodes_by_key:
            return {
                "callers": [],
                "focus": [],
                "callees": [],
                "mutual_keys": [],
                "self_loop": False,
            }

        allowed = (
            {k for k in active_keys if k in self.nodes_by_key}
            if active_keys is not None
            else set(self.nodes_by_key.keys())
        )
        if focus_key not in allowed:
            return {
                "callers": [],
                "focus": [],
                "callees": [],
                "mutual_keys": [],
                "self_loop": False,
            }

        callers_set = {c for c in self.callers_of.get(focus_key, set()) if c in allowed}
        callees_set = {t for t in self.targets_of.get(focus_key, set()) if t in allowed}
        mutual_set = callers_set & callees_set

        return {
            "callers": sorted(callers_set, key=natural_sort_key),
            "focus": [focus_key],
            "callees": sorted(callees_set, key=natural_sort_key),
            "mutual_keys": sorted(mutual_set, key=natural_sort_key),
            "self_loop": focus_key in self.self_loop_keys,
        }

    def export_visual_payload(
        self,
        active_keys: Iterable[str] | None = None,
        include_unref: bool = False,
        hub_threshold: int = DEFAULT_APP_HUB_THRESHOLD,
        hide_hub_edges: bool = True,
    ) -> dict[str, object]:
        """Siapkan payload JSON 100% offline untuk APP_FLOW_VISUAL.html."""
        sub = self.build_active_subgraph(
            active_keys=active_keys,
            include_unref=include_unref,
            hub_threshold=hub_threshold,
            hide_hub_edges=hide_hub_edges,
        )

        nodes_payload: list[dict[str, object]] = []
        for node in sub.active_nodes:
            k = node.key
            n_dict = node.to_dict()
            n_dict["in_degree"] = sub.in_degree_active.get(k, 0)
            n_dict["out_degree"] = sub.out_degree_active.get(k, 0)
            n_dict["layer"] = sub.layer_index.get(k, 0)
            n_dict["is_hub"] = k in sub.hub_keys
            n_dict["has_self_loop"] = k in self.self_loop_keys
            nodes_payload.append(n_dict)

        unref_total = sum(1 for n in self.nodes_by_key.values() if n.is_unref)
        linked_total = len(self.nodes_by_key) - unref_total

        return {
            "anchor_key": self.anchor_key,
            "hub_threshold": hub_threshold,
            "hide_hub_edges": hide_hub_edges,
            "include_unref": include_unref,
            "max_in_degree": max(sub.in_degree_active.values(), default=0),
            "total_nodes": len(self.nodes_by_key),
            "total_linked": linked_total,
            "total_unref": unref_total,
            "mutual_cycles": [list(p) for p in sub.mutual_cycles],
            "nodes": nodes_payload,
            "edges": [e.to_dict() for e in sub.active_edges],
            "layers": sub.layers,
        }
