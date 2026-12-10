"""
Tests for the task and purchase order endpoints.
"""
import pytest

from main import purchase_orders, tasks


@pytest.fixture(autouse=True)
def empty_stores():
    """Both stores are in memory and shared across tests."""
    tasks.clear()
    purchase_orders.clear()


class TestTasks:
    """Test suite for task endpoints."""

    def test_create_toggle_and_delete_task(self, client):
        created = client.post("/api/tasks", json={"title": "Count stock", "priority": "high", "dueDate": "2026-01-15"})
        assert created.status_code == 201
        task_id = created.json()["id"]
        assert created.json()["status"] == "pending"

        assert client.patch(f"/api/tasks/{task_id}").json()["status"] == "completed"
        assert client.delete(f"/api/tasks/{task_id}").status_code == 204
        assert client.get("/api/tasks").json() == []

    def test_unknown_task_returns_404(self, client):
        assert client.patch("/api/tasks/missing").status_code == 404
        assert client.delete("/api/tasks/missing").status_code == 404


class TestPurchaseOrders:
    """Test suite for purchase order endpoints."""

    payload = {
        "backlog_item_id": "1",
        "supplier_name": "Acme Supply",
        "quantity": 350,
        "unit_cost": 12.4,
        "expected_delivery_date": "2026-01-15",
    }

    def test_create_purchase_order_flags_backlog_item(self, client):
        assert client.post("/api/purchase-orders", json=self.payload).status_code == 201
        assert client.get("/api/purchase-orders/1").json()["supplier_name"] == "Acme Supply"
        item = next(item for item in client.get("/api/backlog").json() if item["id"] == "1")
        assert item["has_purchase_order"] is True

    def test_duplicate_and_unknown_backlog_items_are_rejected(self, client):
        client.post("/api/purchase-orders", json=self.payload)
        assert client.post("/api/purchase-orders", json=self.payload).status_code == 409
        unknown = {**self.payload, "backlog_item_id": "missing"}
        assert client.post("/api/purchase-orders", json=unknown).status_code == 404
