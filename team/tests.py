from rest_framework.test import APITestCase

from team.models import TeamMember


class PublicTeamTests(APITestCase):
    def test_only_published_members_in_order(self):
        TeamMember.objects.create(name="Zed", designation="Eng", is_published=True, order=1)
        TeamMember.objects.create(name="Amy", designation="Dir", is_published=True, order=0)
        TeamMember.objects.create(name="Hidden", designation="X")
        r = self.client.get("/api/v1/team/")
        self.assertEqual([m["name"] for m in r.json()], ["Amy", "Zed"])
        self.assertEqual(self.client.get("/api/v1/team/hidden/").status_code, 404)
