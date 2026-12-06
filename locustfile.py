"""
locustfile.py - workload model for SIS 4.

Mix (per 10 requests): 6 x list, 3 x detail, 1 x search.
Think time: uniform 0.5-1.5 s (mean 1.0 s).
Source of the mix: ASSUMED - there are no analytics for this toy system.
Browsing (list) is assumed to dominate, detail views follow some list views,
and search is a minority action.

Run (UI):       locust -f locustfile.py --host http://127.0.0.1:8000
Run (headless): python run_tests.py
"""
import random

from locust import HttpUser, between, task


class ShopUser(HttpUser):
    wait_time = between(0.5, 1.5)

    @task(6)
    def list_items(self):
        self.client.get("/items", name="GET /items")

    @task(3)
    def view_item(self):
        item_id = random.randint(1, 1000)
        self.client.get(f"/items/{item_id}", name="GET /items/[id]")

    @task(1)
    def search(self):
        q = random.choice(["phone", "laptop", "cable", "drill", "hammer"])
        self.client.get(f"/search?q={q}", name="GET /search")
