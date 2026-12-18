"""Tests de LogListModel y LogFilterProxyModel."""

from __future__ import annotations

import pytest

from iotl.ui.log_model import LogFilterProxyModel, LogListModel, classify_log

pytestmark = pytest.mark.ui


class TestLogModel:
    def test_classify_categories(self) -> None:
        assert classify_log("[ERROR CARGA] foo.ins:1: err") == "load_error"
        assert classify_log("[Tick 1] ERROR (ictus) Uruk línea 4: div/0") == "runtime_error"
        assert classify_log("[Tick 2] Hobbit murió (sin vida)") == "death"
        assert classify_log("[Tick 2] Uruk rugió: 'hi'") == "action"
        assert classify_log("[Info] Listo") == "info"

    def test_filter_by_category_and_search(self) -> None:
        model = LogListModel(max_entries=100)
        proxy = LogFilterProxyModel()
        proxy.setSourceModel(model)

        model.append_lines(
            [
                "[ERROR CARGA] bad.ins:1: fallo",
                "[Tick 1] ERROR (ictus) X línea 2: div 0",
                "[Tick 1] Hobbit murió de vejez",
                "[Tick 1] Uruk rugió: 'meat'",
            ]
        )
        assert proxy.rowCount() == 4

        proxy.set_category_filter("errors")
        assert proxy.rowCount() == 2

        proxy.set_search_text("ictus")
        assert proxy.rowCount() == 1

        proxy.set_category_filter("all")
        proxy.set_search_text("")
        assert proxy.rowCount() == 4

        model.clear()
        assert proxy.rowCount() == 0
