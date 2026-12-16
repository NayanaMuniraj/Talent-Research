from datetime import timedelta

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.assessments import services
from apps.assessments.models import Question
from apps.common.models import JobRole, Skill


@override_settings(TEST_QUESTION_COUNT=4)
class AssessmentFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            "c@example.com", "Str0ng-pass!", first_name="A", last_name="B"
        )
        skill = Skill.objects.create(name="Python")
        self.profile = self.user.candidate_profile
        self.profile.phone = "9999999999"
        self.profile.qualification = "bachelors"
        self.profile.target_role = JobRole.objects.create(name="Dev")
        self.profile.experience_years = 0
        self.profile.save()
        self.profile.skills.add(skill)
        for i in range(4):
            Question.objects.create(skill=skill, text=f"Q{i}", options=["a", "b", "c"], answer=2)

    def start(self):
        return services.start(services.schedule(self.profile, timezone.now()))

    def answers(self, attempt, correct):
        return {
            q.pk: q.answer if i < correct else q.answer % 3 + 1
            for i, q in enumerate(attempt.questions.all())
        }

    def test_75_percent_qualifies_and_shuffle_keeps_answer(self):
        attempt = self.start()
        self.assertTrue(all(q.options[q.answer - 1] == "b" for q in attempt.questions.all()))
        self.assertTrue(services.submit(attempt, self.answers(attempt, 3)).is_qualified)

    def test_fail_applies_cooloff(self):
        attempt = self.start()
        self.assertFalse(services.submit(attempt, self.answers(attempt, 2)).is_qualified)
        with self.assertRaises(services.AssessmentError):
            services.schedule(self.profile, timezone.now())

    def test_late_answers_are_ignored(self):
        attempt = self.start()
        attempt.deadline = timezone.now() - timedelta(minutes=5)
        attempt.save()
        self.assertEqual(services.submit(attempt, self.answers(attempt, 4)).score_pct, 0)

    def test_only_one_open_booking(self):
        services.schedule(self.profile, timezone.now())
        with self.assertRaises(services.AssessmentError):
            services.schedule(self.profile, timezone.now())

    def test_pages_render(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("assessments:home")).status_code, 200)
        attempt = self.start()
        response = self.client.get(reverse("assessments:take", args=[attempt.pk]))
        self.assertContains(response, "Submit test")
        response = self.client.post(reverse("assessments:take", args=[attempt.pk]), follow=True)
        self.assertContains(response, "Score")
