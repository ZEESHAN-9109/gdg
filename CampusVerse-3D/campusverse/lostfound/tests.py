from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from campus.models import Building

from .models import Claim, ItemReport
from .services import find_matches, match_score

User = get_user_model()


class LostFoundClaimTests(TestCase):
    def setUp(self):
        self.lib = Building.objects.create(name="Library", slug="library", code="LB", kind="library")
        self.caf = Building.objects.create(name="Cafe", slug="cafe", code="CF", kind="cafeteria")
        self.finder = User.objects.create_user("finder", password="Pass@12345")
        self.owner = User.objects.create_user("owner", password="Pass@12345")
        today = timezone.localdate()
        self.found = ItemReport.objects.create(
            kind="found", item_name="Blue water bottle", category="accessories", building=self.lib, date=today,
            description="Steel bottle with NASA sticker", contact_info="finder@x.edu 99999", reporter=self.finder,
        )
        self.lost = ItemReport.objects.create(
            kind="lost", item_name="Blue Milton bottle", category="accessories", building=self.lib,
            date=today - timedelta(days=1), description="Blue steel bottle, NASA sticker", contact_info="owner@x.edu",
            reporter=self.owner,
        )

    def test_matching_score_ranks_similar_items(self):
        score, parts = match_score(self.lost, self.found)
        self.assertGreaterEqual(score, 70)
        self.assertEqual(parts["category"], 40)
        unrelated = ItemReport.objects.create(
            kind="found", item_name="Car keys", category="keys", building=self.caf, date=timezone.localdate(),
            description="Red keychain", contact_info="z@x.edu", reporter=self.finder,
        )
        matches = find_matches(self.lost, min_score=0)
        self.assertEqual(matches[0]["item"], self.found)
        self.assertLess(match_score(self.lost, unrelated)[0], score)

    def test_contact_hidden_until_claim_approved(self):
        self.client.login(username="owner", password="Pass@12345")
        r = self.client.get(reverse("lostfound:detail", args=[self.found.pk]))
        self.assertNotContains(r, "finder@x.edu")
        self.client.post(reverse("lostfound:claim", args=[self.found.pk]),
                         {"message": "Mine: NASA sticker and dent on cap side."})
        claim = Claim.objects.get(item=self.found, claimant=self.owner)
        self.assertEqual(claim.status, Claim.Status.PENDING)  # never auto-approved
        r = self.client.get(reverse("lostfound:detail", args=[self.found.pk]))
        self.assertNotContains(r, "finder@x.edu")

        # Only the reporter can review
        self.assertEqual(self.client.post(reverse("lostfound:claim_review", args=[claim.pk, "approve"])).status_code, 403)
        self.client.login(username="finder", password="Pass@12345")
        self.client.post(reverse("lostfound:claim_review", args=[claim.pk, "approve"]))
        claim.refresh_from_db()
        self.found.refresh_from_db()
        self.assertEqual(claim.status, Claim.Status.APPROVED)
        self.assertEqual(self.found.status, ItemReport.Status.CLAIMED)

        self.client.login(username="owner", password="Pass@12345")
        self.assertContains(self.client.get(reverse("lostfound:detail", args=[self.found.pk])), "finder@x.edu")

    def test_duplicate_and_self_claims_blocked(self):
        self.client.login(username="finder", password="Pass@12345")
        self.client.post(reverse("lostfound:claim", args=[self.found.pk]), {"message": "This is my own item really."})
        self.assertFalse(Claim.objects.exists())
        self.client.login(username="owner", password="Pass@12345")
        for _ in range(2):
            self.client.post(reverse("lostfound:claim", args=[self.found.pk]), {"message": "Mine: NASA sticker on it."})
        self.assertEqual(Claim.objects.count(), 1)

    def test_reject_and_mark_returned(self):
        claim = Claim.objects.create(item=self.found, claimant=self.owner, message="Proof proof proof proof")
        self.client.login(username="finder", password="Pass@12345")
        self.client.post(reverse("lostfound:claim_review", args=[claim.pk, "reject"]))
        claim.refresh_from_db()
        self.assertEqual(claim.status, Claim.Status.REJECTED)
        self.client.post(reverse("lostfound:returned", args=[self.found.pk]))
        self.found.refresh_from_db()
        self.assertEqual(self.found.status, ItemReport.Status.RETURNED)
