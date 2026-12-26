from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import User
from team.models import TeamMember


class ConsoleTests(TestCase):
    def setUp(self):
        self.root = User.objects.create_superuser("root@x.com", "Str0ng-pass-123")
        self.customer = User.objects.create_user("c@x.com", "Str0ng-pass-123")
        self.api = APIClient()
        self.api.force_authenticate(self.root)

    def test_only_superusers(self):
        self.api.force_authenticate(self.customer)
        self.assertEqual(self.api.get("/api/v1/manage/").status_code, 403)
        self.api.force_authenticate(None)
        self.assertEqual(self.api.get("/api/v1/manage/").status_code, 401)

    def test_every_section_lists_and_opens(self):
        for row in self.api.get("/api/v1/manage/").data:
            base = f"/api/v1/manage/{row['app']}/{row['model']}/"
            listing = self.api.get(base)
            self.assertEqual(listing.status_code, 200, base)
            if listing.data["can_add"]:
                self.assertEqual(self.api.get(base + "new/").status_code, 200, base)
            for item in listing.data["rows"][:1]:
                self.assertEqual(self.api.get(f"{base}{item['pk']}/").status_code, 200, base)

    def test_create_update_delete(self):
        base = "/api/v1/manage/team/teammember/"
        data = {"name": "Asha", "slug": "asha", "designation": "Engineer", "order": "1", "is_published": "on"}
        made = self.api.post(base + "new/", data, format="multipart")
        self.assertEqual(made.status_code, 201, made.data)
        url = f"{base}{made.data['pk']}/"
        self.assertEqual(self.api.post(url, {**data, "name": "Asha R"}, format="multipart").status_code, 200)
        self.assertEqual(TeamMember.objects.get().name, "Asha R")
        self.assertEqual(self.api.delete(url).status_code, 204)

    def test_superuser_protected(self):
        url = f"/api/v1/manage/accounts/user/{self.root.pk}/"
        self.assertEqual(self.api.delete(url).status_code, 403)
        self.assertEqual(self.api.post(url + "password/", {}, format="json").status_code, 403)
