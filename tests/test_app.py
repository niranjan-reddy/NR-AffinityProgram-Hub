import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

from app import AppAPI, now


def registration(username):
    return {"username": username, "password": "password123", "name": username,
            "email": username + "@example.com", "phone": "123", "address": "Address",
            "country": "India", "postal_code": "123", "age": 30}


class AppTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.api = AppAPI(Path(self.temp.name))

    def test_provider_catalog_is_structured_and_independent(self):
        result = self.api.provider_catalog()
        self.assertTrue(result["ok"])
        self.assertTrue({"Supermarkets", "Airlines", "Cruises", "Hotels", "Holidays", "Restaurants"}.issubset(result["categories"]))
        self.assertEqual(len(result["countries"]), 195)
        self.assertEqual(len(set(result["countries"])), 195)
        self.assertEqual(result["countries"], sorted(result["countries"], key=str.casefold))
        self.assertEqual(result["preferred_countries"], ["Germany", "India", "United Arab Emirates", "Malaysia", "Japan", "China", "United States", "United Kingdom", "France", "Russia", "Israel", "Brazil"])
        self.assertTrue(set(result["preferred_countries"]).issubset(result["countries"]))
        providers = result["providers"]
        self.assertIn({"category": "Airlines", "country": "India", "provider": "Air India - Maharaja Club"}, providers)
        self.assertIn({"category": "Supermarkets", "country": "United Kingdom", "provider": "Tesco - Clubcard"}, providers)
        providers.clear()
        self.assertTrue(self.api.provider_catalog()["providers"])

    def test_account_isolation_and_card_crud(self):
        api = self.api
        self.assertFalse(api.list_cards()["ok"])
        self.assertTrue(api.register(registration("alice"))["ok"])
        card = {"category": "Airlines", "country": "India", "provider": "Example", "number": "123", "expiry": "2027-01-01", "points": 12, "expiring_points": 2}
        self.assertTrue(api.save_card(card)["ok"])
        card_id = api.list_cards()["cards"][0]["id"]
        self.assertTrue(api.logout()["ok"])
        self.assertTrue(api.register(registration("bob"))["ok"])
        self.assertEqual(api.list_cards()["cards"], [])
        self.assertFalse(api.save_card({**card, "id": card_id})["ok"])
        self.assertFalse(api.delete_card(card_id)["ok"])
        api.logout()
        self.assertFalse(api.login({"username": "alice", "password": "incorrect"})["ok"])
        self.assertTrue(api.login({"username": "alice", "password": "password123"})["ok"])
        self.assertTrue(api.save_card({**card, "id": card_id, "points": 42})["ok"])
        self.assertEqual(api.list_cards()["cards"][0]["points"], 42)
        self.assertTrue(api.delete_card(card_id)["ok"])

    def test_session_restore_renewal_and_expiry(self):
        self.assertTrue(self.api.register(registration("alice"))["ok"])
        with self.api.connect() as db:
            db.execute("UPDATE sessions SET expires=?", ((now() + timedelta(days=1)).isoformat(),))
        reopened = AppAPI(self.temp.name)
        self.assertTrue(reopened.session()["ok"])
        with reopened.connect() as db:
            expiry = db.execute("SELECT expires FROM sessions").fetchone()[0]
            self.assertGreater(expiry, (now() + timedelta(days=8)).isoformat())
            db.execute("UPDATE sessions SET expires=?", ((now() - timedelta(seconds=1)).isoformat(),))
        self.assertFalse(reopened.session()["ok"])
        self.assertFalse(reopened.list_cards()["ok"])

    def test_invalid_inputs(self):
        self.assertFalse(self.api.register({})["ok"])
        self.assertTrue(self.api.register(registration("alice"))["ok"])
        self.assertFalse(self.api.register(registration("alice"))["ok"])
        self.assertFalse(self.api.save_card({"category": "Airlines", "country": "India", "provider": "Example", "number": "123", "expiry": "invalid"})["ok"])


if __name__ == "__main__":
    unittest.main()