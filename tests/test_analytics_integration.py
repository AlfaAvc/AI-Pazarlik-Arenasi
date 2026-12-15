"""Entegrasyon testleri: price_graph, AnalysisEngine, achievements ve AST döngüsel import kontrolü."""

from __future__ import annotations

import ast
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from achievements import determine_title, evaluate_achievements
from analysis_engine import AnalysisEngine
from game_engine import GameEngine
from models import (
    AgentAction,
    AgentDecision,
    BuyerStrategy,
    Defect,
    DefectSeverity,
    Difficulty,
    EndingType,
    GameState,
    InspectionType,
    PlayerIntervention,
    PricePoint,
    SellerPersonality,
    TurnRecord,
)
try:
    from price_graph import extract_series
except ModuleNotFoundError as exc:
    if exc.name != "tkinter":
        raise
    import types

    _tk_stub = types.ModuleType("tkinter")
    _tk_stub.Frame = object  # type: ignore[attr-defined]
    sys.modules["tkinter"] = _tk_stub
    try:
        from price_graph import extract_series
    finally:
        sys.modules.pop("tkinter", None)
from product_data import get_product_template


class TestPriceGraphSeries(unittest.TestCase):
    def test_extract_series_matches_game_engine_price_history(self) -> None:
        engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.EASY,
            inspection_type=InspectionType.DETAILED,
            seller_personality=SellerPersonality.STUBBORN,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            forced_defect=None,
        )
        state = engine.run_auto_simulation()
        self.assertTrue(state.purchased)
        self.assertIsNotNone(state.final_price)

        series = extract_series(state.price_history, state.initial_price, state.final_price)

        expected_rounds = [p.round_number for p in state.price_history]
        expected_buyer_rounds = [p.round_number for p in state.price_history if p.buyer_offer is not None]
        expected_buyer_prices = [p.buyer_offer for p in state.price_history if p.buyer_offer is not None]
        expected_seller_rounds = [p.round_number for p in state.price_history if p.seller_offer is not None]
        expected_seller_prices = [p.seller_offer for p in state.price_history if p.seller_offer is not None]

        self.assertEqual(series["initial_price"], state.initial_price)
        self.assertEqual(series["rounds"], expected_rounds)
        self.assertEqual(series["buyer_rounds"], expected_buyer_rounds)
        self.assertEqual(series["buyer_prices"], expected_buyer_prices)
        self.assertEqual(series["seller_rounds"], expected_seller_rounds)
        self.assertEqual(series["seller_prices"], expected_seller_prices)
        self.assertEqual(series["deal_price"], state.final_price)
        self.assertEqual(series["deal_round"], state.negotiation_round)

    def test_extract_series_on_failed_run_and_unsorted_points(self) -> None:
        engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.MEDIUM,
            inspection_type=InspectionType.NONE,
            seller_personality=SellerPersonality.CUNNING,
            buyer_strategy=BuyerStrategy.AGGRESSIVE,
            seed=42,
            forced_defect=None,
        )
        state = engine.run_auto_simulation()
        self.assertFalse(state.purchased)
        self.assertIsNone(state.final_price)

        series = extract_series(state.price_history, state.initial_price, state.final_price)
        self.assertIsNone(series["deal_price"])
        self.assertIsNone(series["deal_round"])
        self.assertEqual(series["initial_price"], state.initial_price)
        self.assertEqual(series["rounds"], list(range(0, state.negotiation_round + 1)))

        # Sırasız noktalarda sıralama doğruluğu
        unsorted = [
            PricePoint(round_number=2, buyer_offer=20000, seller_offer=22000, deal_price=21000),
            PricePoint(round_number=0, buyer_offer=None, seller_offer=26000, deal_price=None),
            PricePoint(round_number=1, buyer_offer=19000, seller_offer=24000, deal_price=None),
        ]
        sorted_series = extract_series(unsorted, 26000, 21000)
        self.assertEqual(sorted_series["rounds"], [0, 1, 2])
        self.assertEqual(sorted_series["buyer_rounds"], [1, 2])
        self.assertEqual(sorted_series["buyer_prices"], [19000, 20000])
        self.assertEqual(sorted_series["seller_prices"], [26000, 24000, 22000])
        self.assertEqual(sorted_series["deal_round"], 2)
        self.assertEqual(sorted_series["deal_price"], 21000)


class TestAnalysisEngineIntegration(unittest.TestCase):
    def test_analysis_statistics_on_purchased_run(self) -> None:
        engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.EASY,
            inspection_type=InspectionType.DETAILED,
            seller_personality=SellerPersonality.STUBBORN,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            forced_defect="smartphone_charging_port_loose",
        )
        state = engine.run_auto_simulation()
        analysis = engine.finalize_analysis()
        self.assertIsNotNone(analysis)
        self.assertIs(analysis, state.analysis)
        assert analysis is not None and state.final_price is not None

        expected_savings = state.initial_price - state.final_price
        expected_pct = round((expected_savings / state.initial_price) * 100.0, 2)

        self.assertEqual(analysis.initial_price, state.initial_price)
        self.assertEqual(analysis.final_price, state.final_price)
        self.assertEqual(analysis.total_savings, expected_savings)
        self.assertEqual(analysis.savings_percentage, expected_pct)
        self.assertEqual(analysis.remaining_budget, state.initial_budget - state.final_price)
        self.assertEqual(analysis.remaining_budget, state.buyer_budget)
        self.assertGreaterEqual(analysis.performance_score, 0)
        self.assertLessEqual(analysis.performance_score, 100)
        self.assertEqual(analysis.ending_type, EndingType.SMART_SHOPPING)
        self.assertTrue(analysis.defect_was_detected)
        self.assertIsNotNone(analysis.defect_revealed)
        self.assertTrue(analysis.best_decision.strip())
        self.assertTrue(analysis.biggest_mistake.strip())
        self.assertTrue(analysis.strategy_recommendation.strip())
        self.assertIn("Şarj Soketinde Gevşeklik", analysis.best_decision)

    def test_analysis_statistics_on_unsuccessful_run(self) -> None:
        engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.MEDIUM,
            inspection_type=InspectionType.NONE,
            seller_personality=SellerPersonality.STUBBORN,
            buyer_strategy=BuyerStrategy.AGGRESSIVE,
            seed=42,
            forced_defect=None,
        )
        state = engine.run_auto_simulation()
        analysis = AnalysisEngine().analyze(state)

        self.assertFalse(state.purchased)
        self.assertIsNone(analysis.final_price)
        self.assertEqual(analysis.total_savings, 0)
        self.assertEqual(analysis.savings_percentage, 0.0)
        self.assertEqual(analysis.remaining_budget, state.initial_budget)
        self.assertGreaterEqual(analysis.performance_score, 0)
        self.assertLessEqual(analysis.performance_score, 100)
        self.assertEqual(analysis.ending_type, EndingType.NEGOTIATION_CRISIS)
        self.assertTrue(analysis.best_decision.strip())
        self.assertTrue(analysis.biggest_mistake.strip())
        self.assertTrue(analysis.strategy_recommendation.strip())

    def test_analysis_compares_hidden_vs_detected_defect(self) -> None:
        hidden_eng = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.EASY,
            inspection_type=InspectionType.NONE,
            seller_personality=SellerPersonality.STUBBORN,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            forced_defect="smartphone_charging_port_loose",
        )
        detected_eng = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.EASY,
            inspection_type=InspectionType.DETAILED,
            seller_personality=SellerPersonality.STUBBORN,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            forced_defect="smartphone_charging_port_loose",
        )
        hidden_analysis = hidden_eng.run_auto_simulation().analysis
        detected_analysis = detected_eng.run_auto_simulation().analysis
        assert hidden_analysis is not None and detected_analysis is not None

        self.assertFalse(hidden_analysis.defect_was_detected)
        self.assertTrue(detected_analysis.defect_was_detected)
        self.assertGreater(detected_analysis.performance_score, hidden_analysis.performance_score)
        self.assertIn("gözden kaçtı", hidden_analysis.biggest_mistake)


class TestAchievementsAndTitles(unittest.TestCase):
    def test_all_six_titles_reachable_via_determine_title(self) -> None:
        product = get_product_template("smartphone_pro14")
        defect = product.possible_defects[-1]

        cases: list[tuple[str, GameState, float]] = [
            (
                "Negotiation Master",
                GameState(
                    buyer_budget=5000,
                    initial_budget=26500,
                    initial_price=26000,
                    final_price=21500,
                    purchased=True,
                    ending_type=EndingType.PERFECT_BARGAIN,
                    inspection_status=InspectionType.DETAILED,
                    buyer_patience=80,
                    seller_trust=70,
                    negotiation_round=4,
                ),
                17.31,
            ),
            (
                "Smart Buyer",
                GameState(
                    buyer_budget=26500,
                    initial_budget=26500,
                    initial_price=26000,
                    purchased=False,
                    walked_away=True,
                    detected_defects=[defect],
                    ending_type=EndingType.SMART_SHOPPING,
                    inspection_status=InspectionType.DETAILED,
                    buyer_patience=70,
                    seller_trust=45,
                    negotiation_round=3,
                ),
                0.0,
            ),
            (
                "Budget Protector",
                GameState(
                    buyer_budget=4000,
                    initial_budget=26500,
                    initial_price=26000,
                    final_price=22500,
                    purchased=True,
                    ending_type=EndingType.WIN_WIN,
                    inspection_status=InspectionType.DETAILED,
                    buyer_patience=70,
                    seller_trust=60,
                    negotiation_round=3,
                ),
                13.46,
            ),
            (
                "Patient Trader",
                GameState(
                    buyer_budget=2500,
                    initial_budget=26500,
                    initial_price=26000,
                    final_price=24000,
                    purchased=True,
                    ending_type=EndingType.WIN_WIN,
                    inspection_status=InspectionType.DETAILED,
                    buyer_patience=65,
                    seller_trust=60,
                    negotiation_round=5,
                ),
                7.69,
            ),
            (
                "Risky Shopper",
                GameState(
                    buyer_budget=5000,
                    initial_budget=26500,
                    initial_price=26000,
                    final_price=21500,
                    purchased=True,
                    ending_type=EndingType.HIDDEN_DEFECT,
                    inspection_status=InspectionType.NONE,
                    buyer_patience=70,
                    seller_trust=60,
                    negotiation_round=4,
                ),
                17.31,
            ),
            (
                "Poor Negotiator",
                GameState(
                    buyer_budget=26500,
                    initial_budget=26500,
                    initial_price=26000,
                    purchased=False,
                    ending_type=EndingType.NO_AGREEMENT,
                    inspection_status=InspectionType.NONE,
                    buyer_patience=20,
                    seller_trust=30,
                    negotiation_round=10,
                ),
                0.0,
            ),
        ]

        seen_titles: set[str] = set()
        for expected_title, state, savings_pct in cases:
            actual = determine_title(state, savings_pct)
            self.assertEqual(actual, expected_title)
            seen_titles.add(actual)

        self.assertEqual(
            seen_titles,
            {
                "Negotiation Master",
                "Smart Buyer",
                "Budget Protector",
                "Patient Trader",
                "Risky Shopper",
                "Poor Negotiator",
            },
        )

        # Makul (%8) tasarruflu, kötü sonla bitmeyen ama kalan bütçe oranı %10'un altında olan
        # kısa bir satın alma "Poor Negotiator" yerine adil biçimde "Budget Protector" almalı
        fair_low_remaining_win = GameState(
            buyer_budget=2500,  # 2500 / 26500 ~= %9.4 (< %14)
            initial_budget=26500,
            initial_price=26000,
            final_price=24000,
            purchased=True,
            ending_type=EndingType.WIN_WIN,
            inspection_status=InspectionType.DETAILED,
            buyer_patience=70,
            seller_trust=60,
            negotiation_round=3,  # < 4 olduğundan Patient Trader tetiklenmez
        )
        self.assertEqual(determine_title(fair_low_remaining_win, 7.69), "Budget Protector")

    def test_evaluate_achievements_no_purchase_badges_on_failed_runs(self) -> None:
        purchase_badge_ids = {
            "first_deal",
            "bargain_hunter",
            "master_bargain",
            "budget_guardian",
            "hard_mode_victor",
            "clean_win_win",
        }

        # 1) Gerçek NEGOTIATION_CRISIS ve NO_AGREEMENT oyunları
        for personality, strategy in (
            (SellerPersonality.STUBBORN, BuyerStrategy.AGGRESSIVE),
            (SellerPersonality.CUNNING, BuyerStrategy.AGGRESSIVE),
        ):
            engine = GameEngine(
                product_id="smartphone_pro14",
                difficulty=Difficulty.HARD,
                inspection_type=InspectionType.NONE,
                seller_personality=personality,
                buyer_strategy=strategy,
                seed=42,
                forced_defect=None,
            )
            state = engine.run_auto_simulation()
            self.assertFalse(state.purchased)
            assert state.analysis is not None
            badge_ids = {a.id for a in state.analysis.achievements}
            self.assertTrue(
                badge_ids.isdisjoint(purchase_badge_ids),
                f"Purchase badges leaked on failed run: {badge_ids & purchase_badge_ids}",
            )
            # Yapay yüksek tasarruf yüzdesi verilse bile satın alma olmadan rozet açılmamalı
            forced_eval = evaluate_achievements(state, 35.0)
            self.assertTrue({a.id for a in forced_eval}.isdisjoint(purchase_badge_ids))

        # 2) SMART_SHOPPING çekilme senaryosunda smart_walkaway açılır ama satın alma rozetleri açılmaz
        walk_engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.MEDIUM,
            inspection_type=InspectionType.DETAILED,
            seller_personality=SellerPersonality.CUNNING,
            buyer_strategy=BuyerStrategy.AGGRESSIVE,
            seed=42,
            forced_defect="smartphone_charging_port_loose",
        )
        walk_state = walk_engine.run_auto_simulation()
        self.assertFalse(walk_state.purchased)
        self.assertEqual(walk_state.ending_type, EndingType.SMART_SHOPPING)
        assert walk_state.analysis is not None
        walk_badge_ids = {a.id for a in walk_state.analysis.achievements}
        self.assertIn("smart_walkaway", walk_badge_ids)
        self.assertIn("defect_detective", walk_badge_ids)
        self.assertIn("thorough_inspector", walk_badge_ids)
        self.assertTrue(walk_badge_ids.isdisjoint(purchase_badge_ids))

        # HARD modda bilinçli çekilme bile hard_mode_victor veya satın alma rozeti vermemeli
        hard_walk_engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.HARD,
            inspection_type=InspectionType.DETAILED,
            seller_personality=SellerPersonality.STUBBORN,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            forced_defect="smartphone_charging_port_loose",
        )
        hard_walk_engine.step_round()
        hard_walk_engine.step_round(intervention=PlayerIntervention.WALK_AWAY)
        hard_walk_state = hard_walk_engine.state
        self.assertFalse(hard_walk_state.purchased)
        self.assertEqual(hard_walk_state.ending_type, EndingType.SMART_SHOPPING)
        assert hard_walk_state.analysis is not None
        hard_walk_ids = {a.id for a in hard_walk_state.analysis.achievements}
        self.assertIn("smart_walkaway", hard_walk_ids)
        self.assertTrue(hard_walk_ids.isdisjoint(purchase_badge_ids))

    def test_evaluate_achievements_real_successful_runs(self) -> None:
        # Gerçek HARD zaferi -> hard_mode_victor + first_deal + thorough_inspector
        hard_win_engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.HARD,
            inspection_type=InspectionType.DETAILED,
            seller_personality=SellerPersonality.HELPFUL,
            buyer_strategy=BuyerStrategy.PERSUASIVE,
            seed=42,
            forced_defect=None,
        )
        state = hard_win_engine.run_auto_simulation()
        self.assertTrue(state.purchased)
        assert state.analysis is not None
        ids = {a.id for a in state.analysis.achievements}
        self.assertIn("first_deal", ids)
        self.assertIn("thorough_inspector", ids)
        self.assertIn("hard_mode_victor", ids)
        self.assertIn("persuasion_pro", ids)

        # WIN_WIN güven + sabır dengesi -> clean_win_win kontrolü
        defect = Defect(
            code="test_def",
            name="Test",
            description="Test",
            severity=DefectSeverity.LOW,
            fair_discount_ratio=0.1,
            quick_hint="Hint",
        )
        clean_state = GameState(
            buyer_budget=4000,
            initial_budget=26500,
            initial_price=26000,
            final_price=22500,
            purchased=True,
            ending_type=EndingType.WIN_WIN,
            seller_trust=72,
            buyer_patience=65,
            negotiation_round=4,
            inspection_status=InspectionType.DETAILED,
            detected_defects=[defect],
            turn_history=[
                TurnRecord(
                    round_number=1,
                    player_intervention=PlayerIntervention.PERSUADE_SELLER,
                    buyer_decision=AgentDecision(
                        agent="buyer",
                        action=AgentAction.PERSUADE,
                        price=20000,
                        strategy="persuasive",
                        reason="Test",
                        message="Test",
                    ),
                    seller_decision=None,
                    buyer_offer=20000,
                    seller_offer=23000,
                    buyer_patience_after=65,
                    seller_trust_after=72,
                )
            ],
        )
        clean_ids = {a.id for a in evaluate_achievements(clean_state, 13.46)}
        self.assertIn("clean_win_win", clean_ids)
        self.assertIn("trust_builder", clean_ids)
        self.assertIn("patience_keeper", clean_ids)
        self.assertIn("bargain_hunter", clean_ids)
        self.assertIn("budget_guardian", clean_ids)


class TestAstCircularImports(unittest.TestCase):
    def test_no_circular_imports_across_project_modules(self) -> None:
        py_files = sorted(
            path
            for path in PROJECT_ROOT.rglob("*.py")
            if "tests" not in path.relative_to(PROJECT_ROOT).parts
            and "__pycache__" not in path.parts
        )
        self.assertGreaterEqual(len(py_files), 10)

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

        graph: dict[str, set[str]] = {mod: set() for mod in known_modules}

        for path, mod_name in module_by_path.items():
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=str(path))
            pkg_parts = mod_name.split(".")[:-1] if path.name != "__init__.py" else mod_name.split(".")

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
                        sub_candidate = f"{target_base}.{alias.name}" if target_base else alias.name
                        if sub_candidate in known_modules and sub_candidate != mod_name:
                            graph[mod_name].add(sub_candidate)

        # DFS ile tüm proje grafında döngü (cycle) olmadığını doğrula
        state: dict[str, int] = {}  # 0=ziyaret edilmedi, 1=aktif yığın, 2=tamamlandı
        cycles: list[list[str]] = []

        def dfs(node: str, stack: list[str]) -> None:
            state[node] = 1
            stack.append(node)
            for dep in sorted(graph.get(node, ())):
                dep_state = state.get(dep, 0)
                if dep_state == 1:
                    cycle_start = stack.index(dep)
                    cycles.append(stack[cycle_start:] + [dep])
                elif dep_state == 0:
                    dfs(dep, stack)
            stack.pop()
            state[node] = 2

        for mod in sorted(known_modules):
            if state.get(mod, 0) == 0:
                dfs(mod, [])

        self.assertEqual(cycles, [], f"Circular imports detected: {cycles}")


if __name__ == "__main__":
    unittest.main()
