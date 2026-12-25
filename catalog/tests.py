from rest_framework.test import APITestCase

from catalog.models import Category, Product


class PublicCatalogTests(APITestCase):
    def setUp(self):
        self.cat = Category.objects.create(name="CVD Systems")
        self.live = Product.objects.create(category=self.cat, name="Live", sku="L-1", base_price=100, is_published=True)
        self.draft = Product.objects.create(category=self.cat, name="Draft", sku="D-1", base_price=100)

    def test_only_published_products_are_listed(self):
        r = self.client.get("/api/v1/products/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual([p["sku"] for p in r.json()["results"]], ["L-1"])

    def test_unpublished_detail_is_404_and_published_is_public(self):
        self.assertEqual(self.client.get(f"/api/v1/products/{self.draft.slug}/").status_code, 404)
        r = self.client.get(f"/api/v1/products/{self.live.slug}/", HTTP_AUTHORIZATION="Bearer stale")
        self.assertEqual(r.status_code, 200)

    def test_products_in_inactive_category_are_hidden(self):
        self.cat.is_active = False
        self.cat.save()
        self.assertEqual(self.client.get("/api/v1/products/").json()["results"], [])

    def test_catalog_is_read_only(self):
        self.assertEqual(self.client.post("/api/v1/products/", {}, format="json").status_code, 405)
