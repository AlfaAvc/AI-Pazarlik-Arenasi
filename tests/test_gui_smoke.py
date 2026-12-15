"""GUI sözleşme testleri (mock + AST) ve canlı headless Xvfb duman testi."""

from __future__ import annotations

import ast
import os
import sys
import time
import types
import unittest
from pathlib import Path
from typing import Any, Callable
from unittest.mock import MagicMock, patch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from models import (
    BuyerStrategy,
    Difficulty,
    InspectionType,
    PlayerIntervention,
    PricePoint,
)

try:
    import tkinter as _real_tk

    HAS_TKINTER = True
except ImportError:
    _real_tk = None  # type: ignore[assignment]
    HAS_TKINTER = False


def _detect_display() -> bool:
    if not HAS_TKINTER or _real_tk is None:
        return False
    if not os.environ.get("DISPLAY") and sys.platform != "win32":
        return False
    try:
        probe = _real_tk.Tk()
        probe.withdraw()
        probe.update_idletasks()
        probe.destroy()
        return True
    except Exception:
        return False


HAS_DISPLAY = _detect_display()


def _install_headless_stubs() -> dict[str, Any]:
    """Yalnızca tkinter/PIL bulunmayan yorumlayıcılarda sözleşme testi için geçici stub sağlar."""
    saved: dict[str, Any] = {}
    targets = ("tkinter", "tkinter.font", "PIL", "PIL.Image", "PIL.ImageTk")
    for name in targets:
        if name in sys.modules:
            saved[name] = sys.modules[name]

    if "tkinter" not in sys.modules:
        class _DummyWidget:
            def __init__(self, *args: Any, **kwargs: Any) -> None:
                pass

            def configure(self, *args: Any, **kwargs: Any) -> None:
                pass

            config = configure

            def grid_columnconfigure(self, *args: Any, **kwargs: Any) -> None:
                pass

            def grid_rowconfigure(self, *args: Any, **kwargs: Any) -> None:
                pass

            def grid(self, *args: Any, **kwargs: Any) -> None:
                pass

            def pack(self, *args: Any, **kwargs: Any) -> None:
                pass

            def bind(self, *args: Any, **kwargs: Any) -> None:
                pass

            def cget(self, *args: Any, **kwargs: Any) -> str:
                return ""

            def winfo_children(self) -> list[Any]:
                return []

            def winfo_exists(self) -> bool:
                return True

        class _DummyFont:
            def __init__(self, *args: Any, **kwargs: Any) -> None:
                pass

        tk_mod = types.ModuleType("tkinter")
        tk_mod.Tk = _DummyWidget  # type: ignore[attr-defined]
        tk_mod.Frame = _DummyWidget  # type: ignore[attr-defined]
        tk_mod.Label = _DummyWidget  # type: ignore[attr-defined]
        tk_mod.Button = _DummyWidget  # type: ignore[attr-defined]
        tk_mod.Canvas = _DummyWidget  # type: ignore[attr-defined]
        tk_mod.Scrollbar = _DummyWidget  # type: ignore[attr-defined]
        tk_mod.Misc = object  # type: ignore[attr-defined]
        tk_mod.Event = object  # type: ignore[attr-defined]
        tk_mod.BOTH = "both"  # type: ignore[attr-defined]
        tk_mod.NONE = "none"  # type: ignore[attr-defined]
        tk_mod.FLAT = "flat"  # type: ignore[attr-defined]
        tk_mod.VERTICAL = "vertical"  # type: ignore[attr-defined]
        tk_mod.HORIZONTAL = "horizontal"  # type: ignore[attr-defined]

        tkfont_mod = types.ModuleType("tkinter.font")
        tkfont_mod.Font = _DummyFont  # type: ignore[attr-defined]
        tk_mod.font = tkfont_mod  # type: ignore[attr-defined]

        sys.modules["tkinter"] = tk_mod
        sys.modules["tkinter.font"] = tkfont_mod

    if "PIL" not in sys.modules:
        pil_mod = types.ModuleType("PIL")
        pil_image = types.ModuleType("PIL.Image")
        pil_imagetk = types.ModuleType("PIL.ImageTk")

        class _DummyImageType:
            BICUBIC = 3

            class Resampling:
                LANCZOS = 1

        class _DummyPhotoImage:
            def __init__(self, *args: Any, **kwargs: Any) -> None:
                pass

        pil_image.Image = _DummyImageType  # type: ignore[attr-defined]
        pil_image.Resampling = _DummyImageType.Resampling  # type: ignore[attr-defined]
        pil_image.BICUBIC = 3  # type: ignore[attr-defined]
        pil_image.open = MagicMock()  # type: ignore[attr-defined]
        pil_imagetk.PhotoImage = _DummyPhotoImage  # type: ignore[attr-defined]
        pil_mod.Image = pil_image  # type: ignore[attr-defined]
        pil_mod.ImageTk = pil_imagetk  # type: ignore[attr-defined]

        sys.modules["PIL"] = pil_mod
        sys.modules["PIL.Image"] = pil_image
        sys.modules["PIL.ImageTk"] = pil_imagetk

    return saved


def _restore_headless_stubs(saved: dict[str, Any]) -> None:
    for name in ("tkinter", "tkinter.font", "PIL", "PIL.Image", "PIL.ImageTk"):
        if name in saved:
            sys.modules[name] = saved[name]
        elif not HAS_TKINTER:
            sys.modules.pop(name, None)


def _import_price_graph() -> Any:
    if "price_graph" in sys.modules:
        return sys.modules["price_graph"]
    if HAS_TKINTER:
        import price_graph

        return price_graph
    saved = _install_headless_stubs()
    try:
        import price_graph

        return price_graph
    finally:
        _restore_headless_stubs(saved)


def _import_ui_components() -> Any:
    if "ui.components" in sys.modules:
        return sys.modules["ui.components"]
    if HAS_TKINTER:
        import ui.components as components

        return components
    saved = _install_headless_stubs()
    try:
        import ui.components as components

        return components
    finally:
        _restore_headless_stubs(saved)


class TestGuiContractsMockAndAst(unittest.TestCase):
    """Tkinter veya ekran gerektirmeden tüm yorumlayıcılarda çalışan GUI sözleşme testleri."""

    def test_matplotlib_oo_contract_and_no_pyplot(self) -> None:
        price_graph_path = PROJECT_ROOT / "price_graph.py"
        source = price_graph_path.read_text(encoding="utf-8")
        self.assertNotIn("pyplot", source, "price_graph.py must never import or reference pyplot")

        tree = ast.parse(source, filename=str(price_graph_path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    self.assertNotIn("pyplot", alias.name)
            elif isinstance(node, ast.ImportFrom):
                self.assertNotIn("pyplot", node.module or "")
                for alias in node.names:
                    self.assertNotIn("pyplot", alias.name)
            elif isinstance(node, ast.Attribute):
                self.assertNotEqual(node.attr, "pyplot")

        price_graph = _import_price_graph()

        mock_ax = MagicMock()
        mock_ax.legend.return_value = MagicMock()
        mock_ax.legend.return_value.get_texts.return_value = []
        mock_figure = MagicMock()
        mock_figure.add_subplot.return_value = mock_ax
        mock_figure_cls = MagicMock(return_value=mock_figure)

        mock_canvas = MagicMock()
        mock_canvas_cls = MagicMock(return_value=mock_canvas)
        mock_func_formatter = MagicMock(side_effect=lambda fn: fn)
        mock_max_n_locator = MagicMock(side_effect=lambda **kwargs: kwargs)

        history = [
            PricePoint(round_number=0, buyer_offer=None, seller_offer=26000, deal_price=None),
            PricePoint(round_number=1, buyer_offer=19500, seller_offer=24000, deal_price=None),
            PricePoint(round_number=2, buyer_offer=21500, seller_offer=21500, deal_price=21500),
        ]

        with (
            patch.object(price_graph, "HAS_MATPLOTLIB", True),
            patch.object(price_graph, "Figure", mock_figure_cls),
            patch.object(price_graph, "FigureCanvasTkAgg", mock_canvas_cls),
            patch.object(price_graph, "FuncFormatter", mock_func_formatter),
            patch.object(price_graph, "MaxNLocator", mock_max_n_locator),
        ):
            if price_graph.tk.Frame is object:
                widget = price_graph.PriceGraphWidget.__new__(price_graph.PriceGraphWidget)
                widget.figure = mock_figure_cls(
                    figsize=(5.8, 3.2), dpi=100, facecolor=price_graph.BG_CARD
                )
                widget.canvas = mock_canvas_cls(widget.figure, master=widget)
                widget.tk_canvas = None
                widget._last_series = price_graph.extract_series([], 0, None)
                widget._last_target_price = None
            else:
                with patch.object(price_graph.tk.Frame, "__init__", return_value=None):
                    widget = price_graph.PriceGraphWidget(master=None)

            mock_figure.reset_mock()
            mock_ax.reset_mock()
            mock_canvas.reset_mock()

            widget.update_graph(
                price_history=history,
                initial_price=26000,
                final_price=21500,
                target_price=21500,
            )

        mock_figure.clear.assert_called_once()
        mock_figure.add_subplot.assert_called_once_with(111)
        self.assertGreaterEqual(mock_ax.axhline.call_count, 2)
        self.assertGreaterEqual(mock_ax.plot.call_count, 2)
        mock_ax.scatter.assert_called_once()
        mock_ax.annotate.assert_called_once()
        mock_canvas.draw_idle.assert_called_once()

    def test_static_ctk_kwargs_contract_no_raw_tk_kwargs(self) -> None:
        invalid_tk_kwargs = {
            "bg",
            "fg",
            "bd",
            "highlightthickness",
            "highlightbackground",
        }
        target_files = [
            PROJECT_ROOT / "ui" / "components.py",
            PROJECT_ROOT / "ui" / "main_menu.py",
            PROJECT_ROOT / "ui" / "game_screen.py",
            PROJECT_ROOT / "ui" / "result_screen.py",
            PROJECT_ROOT / "main.py",
        ]

        total_ctk_calls = 0
        violations: list[tuple[str, int, str, str]] = []

        def _is_ctk_expr(expr: ast.AST) -> bool:
            if isinstance(expr, ast.Attribute) and isinstance(expr.value, ast.Name):
                return expr.value.id == "ctk" and expr.attr.startswith("CTk")
            if isinstance(expr, ast.Name):
                return expr.id.startswith("CTk")
            return False

        def _walk(
            node: ast.AST,
            rel_path: str,
            in_compat_cls: bool = False,
            in_ctk_subclass: bool = False,
        ) -> None:
            nonlocal total_ctk_calls
            if isinstance(node, ast.ClassDef):
                is_compat = (
                    in_compat_cls
                    or node.name.startswith("_CompatCTk")
                    or node.name.startswith("_CompatCtk")
                )
                is_ctk_sub = (not is_compat) and any(_is_ctk_expr(b) for b in node.bases)
                for child in node.body:
                    _walk(child, rel_path, is_compat, is_ctk_sub)
                return

            if isinstance(node, ast.Call) and not in_compat_cls:
                is_ctk_call = _is_ctk_expr(node.func)
                is_ctk_super = (
                    in_ctk_subclass
                    and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "__init__"
                    and isinstance(node.func.value, ast.Call)
                    and isinstance(node.func.value.func, ast.Name)
                    and node.func.value.func.id == "super"
                )
                if is_ctk_call or is_ctk_super:
                    total_ctk_calls += 1
                    func_label = ast.unparse(node.func)
                    for kw in node.keywords:
                        if kw.arg in invalid_tk_kwargs:
                            violations.append((rel_path, node.lineno, func_label, kw.arg))

            for child in ast.iter_child_nodes(node):
                _walk(child, rel_path, in_compat_cls, in_ctk_subclass)

        for file_path in target_files:
            self.assertTrue(file_path.is_file(), f"Missing UI/app file: {file_path}")
            rel = str(file_path.relative_to(PROJECT_ROOT))
            tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=rel)
            _walk(tree, rel)

        self.assertGreater(total_ctk_calls, 20)
        self.assertEqual(
            violations,
            [],
            f"Invalid raw Tkinter kwargs found on ctk.CTk* calls: {violations}",
        )

    def test_full_project_no_circular_imports_including_ui_and_main(self) -> None:
        py_files = sorted(
            path
            for path in PROJECT_ROOT.rglob("*.py")
            if "tests" not in path.relative_to(PROJECT_ROOT).parts
            and "__pycache__" not in path.parts
        )

        module_by_path: dict[Path, str] = {}
        known_modules: set[str] = set()
        for path in py_files:
            rel = path.relative_to(PROJECT_ROOT)
            parts = list(rel.with_suffix("").parts)
            if parts[-1] == "__init__":
                parts = parts[:-1]
            mod_name = ".".join(parts)
            if mod_name:
                module_by_path[path] = mod_name
                known_modules.add(mod_name)

        self.assertIn("main", known_modules)
        self.assertIn("ui", known_modules)
        self.assertIn("ui.components", known_modules)
        self.assertIn("ui.main_menu", known_modules)
        self.assertIn("ui.game_screen", known_modules)
        self.assertIn("ui.result_screen", known_modules)

        graph: dict[str, set[str]] = {mod: set() for mod in known_modules}

        for path, mod_name in module_by_path.items():
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            pkg_parts = (
                mod_name.split(".")[:-1]
                if path.name != "__init__.py"
                else mod_name.split(".")
            )

            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        candidate = alias.name
                        while candidate:
                            if candidate in known_modules and candidate != mod_name:
                                graph[mod_name].add(candidate)
                                break
                            if "." not in candidate:
                                break
                            candidate = candidate.rsplit(".", 1)[0]
                elif isinstance(node, ast.ImportFrom):
                    if node.level > 0:
                        base_parts = pkg_parts[: max(0, len(pkg_parts) - (node.level - 1))]
                        target_base = ".".join(
                            base_parts + (node.module.split(".") if node.module else [])
                        )
                    else:
                        target_base = node.module or ""

                    if target_base in known_modules and target_base != mod_name:
                        graph[mod_name].add(target_base)

                    for alias in node.names:
                        sub_candidate = (
                            f"{target_base}.{alias.name}" if target_base else alias.name
                        )
                        if sub_candidate in known_modules and sub_candidate != mod_name:
                            graph[mod_name].add(sub_candidate)

        visit_state: dict[str, int] = {}
        cycles: list[list[str]] = []

        def dfs(node: str, stack: list[str]) -> None:
            visit_state[node] = 1
            stack.append(node)
            for dep in sorted(graph.get(node, ())):
                state_val = visit_state.get(dep, 0)
                if state_val == 1:
                    idx = stack.index(dep)
                    cycles.append(stack[idx:] + [dep])
                elif state_val == 0:
                    dfs(dep, stack)
            stack.pop()
            visit_state[node] = 2

        for mod in sorted(known_modules):
            if visit_state.get(mod, 0) == 0:
                dfs(mod, [])

        self.assertEqual(cycles, [], f"Circular imports detected: {cycles}")

    def test_metric_gauge_card_clamps_progress_ratios_to_unit_interval(self) -> None:
        components = _import_ui_components()
        MetricGaugeCard = components.MetricGaugeCard
        base_cls = MetricGaugeCard.__bases__[0]

        mock_progress = MagicMock()
        mock_ctk = MagicMock()
        mock_ctk.CTkProgressBar.return_value = mock_progress
        mock_ctk.CTkFrame.return_value = MagicMock()
        mock_ctk.CTkLabel.return_value = MagicMock()
        mock_ctk.CTkFont.return_value = MagicMock()

        with (
            patch.object(components, "ctk", mock_ctk),
            patch.object(base_cls, "__init__", return_value=None),
            patch.object(MetricGaugeCard, "grid_columnconfigure", create=True),
        ):
            card_low = MetricGaugeCard(None, title="Test", ratio=-0.45)
            card_high = MetricGaugeCard(None, title="Test", ratio=1.85)

            card_low.update_metric("0", -1.5)
            card_low.update_metric("50%", 0.42)
            card_high.update_metric("100%", 2.75)

        called_ratios = [call.args[0] for call in mock_progress.set.call_args_list]
        self.assertEqual(called_ratios, [0.0, 1.0, 0.0, 0.42, 1.0])
        for val in called_ratios:
            self.assertGreaterEqual(val, 0.0)
            self.assertLessEqual(val, 1.0)


@unittest.skipUnless(
    HAS_TKINTER and HAS_DISPLAY,
    "Canlı GUI duman testi gerçek tkinter ve aktif DISPLAY (:99 / Xvfb) gerektirir.",
)
class TestLiveHeadlessGuiSmoke(unittest.TestCase):
    """Gerçek CustomTkinter/Dark-Tk arayüzü üzerinden tam kullanıcı akışı duman testi."""

    @staticmethod
    def _pump_until(
        app: Any,
        predicate: Callable[[], bool],
        timeout_sec: float = 5.0,
        description: str = "condition",
    ) -> None:
        deadline = time.monotonic() + timeout_sec
        while time.monotonic() < deadline:
            app.update()
            if predicate():
                return
            time.sleep(0.01)
        app.update()
        if not predicate():
            raise AssertionError(f"Timed out after {timeout_sec}s waiting for {description}")

    @staticmethod
    def _select_segmented(seg: Any, fallback_handler: Callable[[str], None], label: str) -> None:
        on_select = getattr(seg, "_on_select", None)
        if callable(on_select):
            on_select(label)
        else:
            seg.set(label)
            fallback_handler(label)

    def test_full_gui_navigation_and_negotiation_lifecycle(self) -> None:
        from main import create_gui_app
        from ui.game_screen import GameScreenFrame
        from ui.main_menu import MainMenuFrame
        from ui.result_screen import ResultScreenFrame

        app = create_gui_app(seed=42)
        try:
            app.withdraw()
            app.update()

            # 1) Ana menü kurulumu ve seçicilerin çalıştırılması
            self.assertIsInstance(app._current_screen, MainMenuFrame)
            menu = app._current_screen
            assert isinstance(menu, MainMenuFrame)

            menu._on_select_product("laptop_ultrabook")
            self._select_segmented(
                menu._difficulty_seg, menu._on_difficulty_changed, Difficulty.MEDIUM.display_name
            )
            self._select_segmented(
                menu._inspection_seg, menu._on_inspection_changed, InspectionType.NONE.display_name
            )
            self._select_segmented(
                menu._strategy_seg, menu._on_strategy_changed, BuyerStrategy.BALANCED.display_name
            )
            app.update()

            self.assertEqual(menu._selected_product_id, "laptop_ultrabook")
            self.assertEqual(menu._selected_difficulty, Difficulty.MEDIUM)
            self.assertEqual(menu._selected_inspection, InspectionType.NONE)
            self.assertEqual(menu._selected_strategy, BuyerStrategy.BALANCED)

            menu._handle_start_click()
            app.update()

            # 2) Oyun ekranı ve başlangıç motor durumu
            self.assertIsInstance(app._current_screen, GameScreenFrame)
            self.assertIsNotNone(app.engine)
            assert app.engine is not None
            game_screen = app._current_screen
            assert isinstance(game_screen, GameScreenFrame)

            self.assertEqual(app.engine.state.negotiation_round, 0)
            self.assertEqual(app.engine.state.buyer_patience, 100)
            self.assertEqual(app.engine.state.seller_trust, 50)
            self.assertEqual(app.engine.state.inspection_status, InspectionType.NONE)
            self.assertEqual(app.engine.state.product.id, "laptop_ultrabook")  # type: ignore[union-attr]

            # 3) Tur 1: INSPECT_DETAILED
            game_screen._on_action_clicked(PlayerIntervention.INSPECT_DETAILED)
            self._pump_until(
                app,
                lambda: not game_screen._busy,
                timeout_sec=5.0,
                description="round 1 INSPECT_DETAILED completion",
            )

            self.assertEqual(app.engine.state.negotiation_round, 1)
            self.assertEqual(app.engine.state.inspection_status, InspectionType.DETAILED)
            inspect_btn = game_screen._action_buttons[PlayerIntervention.INSPECT_DETAILED]
            self.assertEqual(str(inspect_btn.cget("state")), "disabled")
            self.assertEqual(game_screen.price_graph._last_series["rounds"], [0, 1])
            self.assertEqual(len(game_screen.price_graph._last_series["buyer_prices"]), 1)
            self.assertEqual(len(game_screen.price_graph._last_series["seller_prices"]), 2)

            # 4) Tur 2: PERSUADE_SELLER
            game_screen._on_action_clicked(PlayerIntervention.PERSUADE_SELLER)
            self._pump_until(
                app,
                lambda: not game_screen._busy and not app.engine.state.game_over,  # type: ignore[union-attr]
                timeout_sec=5.0,
                description="round 2 PERSUADE_SELLER completion",
            )

            self.assertEqual(app.engine.state.negotiation_round, 2)
            self.assertEqual(app.engine.state.selected_strategy, BuyerStrategy.PERSUASIVE)
            self.assertEqual(game_screen.price_graph._last_series["rounds"], [0, 1, 2])

            # 5) Tur 3: ACCEPT_CURRENT -> ResultScreenFrame geçişi
            game_screen._on_action_clicked(PlayerIntervention.ACCEPT_CURRENT)
            self._pump_until(
                app,
                lambda: isinstance(app._current_screen, ResultScreenFrame),
                timeout_sec=5.0,
                description="ResultScreenFrame mount after ACCEPT_CURRENT",
            )

            result_screen = app._current_screen
            assert isinstance(result_screen, ResultScreenFrame)
            self.assertTrue(result_screen.state.game_over)
            self.assertTrue(result_screen.state.purchased)
            self.assertEqual(result_screen.analysis.ending_type, result_screen.state.ending_type)
            self.assertEqual(result_screen.analysis.final_price, result_screen.state.final_price)
            self.assertEqual(result_screen.analysis.initial_price, result_screen.state.initial_price)
            self.assertEqual(
                result_screen.analysis.rounds_played, result_screen.state.negotiation_round
            )
            self.assertTrue(result_screen.analysis.earned_title.strip())
            self.assertGreaterEqual(result_screen.analysis.performance_score, 0)
            self.assertLessEqual(result_screen.analysis.performance_score, 100)

            final_series = result_screen.price_graph._last_series
            self.assertEqual(final_series["deal_price"], result_screen.analysis.final_price)
            self.assertEqual(final_series["deal_round"], result_screen.analysis.rounds_played)
            self.assertEqual(final_series["initial_price"], result_screen.analysis.initial_price)

            # 6) Yeniden Oyna -> taze GameScreenFrame ve temiz GameEngine
            result_screen._replay_btn.invoke()
            app.update()

            self.assertIsInstance(app._current_screen, GameScreenFrame)
            self.assertIsNotNone(app.engine)
            assert app.engine is not None
            self.assertEqual(app.engine.state.negotiation_round, 0)
            self.assertEqual(app.engine.state.buyer_patience, 100)
            self.assertEqual(app.engine.state.seller_trust, 50)
            self.assertFalse(app.engine.state.purchased)
            self.assertEqual(len(app.engine.state.turn_history), 0)

            # 7) Ana menüye dön ve temiz kapat
            app.show_main_menu()
            app.update()
            self.assertIsInstance(app._current_screen, MainMenuFrame)
            self.assertIsNone(app.engine)
        finally:
            app.shutdown()


if __name__ == "__main__":
    unittest.main()
