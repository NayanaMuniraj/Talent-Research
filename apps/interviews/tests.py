from datetime import timedelta

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.interviews.forms import SlotBatchForm


class PortalTests(TestCase):
    def test_pages_render_and_slots_are_created(self):
        call_command("seed_questions", verbosity=0)
        admin = User.objects.create_superuser("a@example.com", "Str0ng-pass!", first_name="A", last_name="B")
        self.client.force_login(admin)
        self.assertEqual(self.client.get(reverse("common:admin_dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("common:create_slots")).status_code, 200)
        day = timezone.localdate() + timedelta(days=1)
        form = SlotBatchForm({
            "from_date": day, "to_date": day, "weekdays": [day.weekday()], "start_time": "10:00",
            "end_time": "11:00", "duration_minutes": 30, "interviewer": "Ann", "min_experience": 0})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save(), 2)
        user = User.objects.create_user("c@example.com", "Str0ng-pass!", first_name="C", last_name="D")
        self.client.force_login(user)
        for name in ("candidates:profile", "candidates:profile_edit", "interviews:home"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

class ProjectRuleTests(TestCase):
    def test_projects_required_only_with_experience(self):
        user = User.objects.create_user("p@example.com", "Str0ng-pass!", first_name="P", last_name="Q")
        self.client.force_login(user)
        data = {"first_name": "P", "last_name": "Q", "experience_years": "2",
                "projects-TOTAL_FORMS": "0", "projects-INITIAL_FORMS": "0"}
        url = reverse("candidates:profile_edit")
        self.assertContains(self.client.post(url, data), "Add at least one project")
        self.assertEqual(self.client.post(url, data | {"experience_years": "0"}).status_code, 302)

class CandidatePagesTests(TestCase):
    def test_admin_sees_candidates_and_others_cannot(self):
        user = User.objects.create_user("x@example.com", "Str0ng-pass!", first_name="Xa", last_name="Y")
        url = reverse("common:candidates")
        detail = reverse("common:candidate_detail", args=[user.candidate_profile.pk])
        self.client.force_login(user)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_login(User.objects.create_superuser("z@example.com", "Str0ng-pass!", first_name="Z", last_name="Z"))
        self.assertContains(self.client.get(url), "x@example.com")
        self.assertContains(self.client.get(detail), "Test attempts")

class PanelPagesTests(TestCase):
    def test_panel_pages_stay_on_site(self):
        self.client.force_login(User.objects.create_superuser("s@example.com", "Str0ng-pass!", first_name="S", last_name="S"))
        for name in ("common:settings", "common:questions", "common:question_add"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
        self.assertNotContains(self.client.get(reverse("common:admin_dashboard")), 'href="/admin/')
        data = {"section": "aptitude", "experience_level": "any", "difficulty": "easy",
                "text": "1+1?", "options": "2\n3", "answer": 1}
        self.assertEqual(self.client.post(reverse("common:question_add"), data).status_code, 302)
