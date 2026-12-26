from datetime import timedelta
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.assessments import services
from apps.assessments.models import Question
from apps.common.models import JobRole, Skill
from apps.interviews import services as flow
from apps.interviews.models import Slot


@override_settings(TEST_QUESTION_COUNT=5, TEST_APTITUDE_COUNT=2)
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
        for i in range(5):
            section = "aptitude" if i < 2 else "technical"
            Question.objects.create(
                section=section, skill=None if i < 2 else skill,
                text=f"Q{i}", options=["a", "b", "c"], answer=2,
            )

        self.profile.city = "Pune"
        self.profile.resume = self.profile.documents.create(doc_type="resume", file="r.pdf", original_name="r.pdf")
        self.profile.save()

    def paid_round(self):
        with patch.dict("os.environ", {"PAYMENT_MODE": "demo"}):
            order = flow.create_order(self.profile)
        flow.fulfil(order.order_id, "demo")
        item = flow.open_round(self.profile)
        when = timezone.now() + timedelta(days=1)
        slot = Slot.objects.create(starts_at=when, ends_at=when + timedelta(minutes=30), interviewer="Ann")
        flow.book(item, slot.pk)
        return item

    def start(self):
        return services.begin(self.paid_round())

    def answers(self, attempt, correct):
        return {
            q.pk: q.answer if i < correct else q.answer % 3 + 1
            for i, q in enumerate(attempt.questions.all())
        }

    def test_60_marks_qualifies_and_shuffle_keeps_answer(self):
        attempt = self.start()
        self.assertTrue(all(q.options[q.answer - 1] == "b" for q in attempt.questions.all()))
        self.assertTrue(services.submit(attempt, self.answers(attempt, 3)).is_qualified)

    def test_three_fails_close_the_round(self):
        item = self.paid_round()
        for _ in range(3):
            services.submit(services.begin(item), {})
            item.refresh_from_db()
        self.assertTrue(item.closed)
        self.assertIsNone(flow.open_round(self.profile))

    def test_pass_and_pages(self):
        item = self.paid_round()
        self.client.force_login(self.user)
        self.assertContains(self.client.get(reverse("interviews:home")), "Start test")
        attempt = services.begin(item)
        self.assertContains(self.client.get(reverse("assessments:take", args=[attempt.pk])), "Submit test")
        services.submit(attempt, self.answers(attempt, 5))
        self.assertContains(self.client.get(reverse("interviews:home")), "Test cleared")
