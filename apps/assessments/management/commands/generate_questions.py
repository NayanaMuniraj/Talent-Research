"""python manage.py generate_questions --skill Python --level fresher --count 30
python manage.py generate_questions --aptitude --count 40
Needs ANTHROPIC_API_KEY. If it fails, tests keep using the existing bank."""
import json
import os
import urllib.request

from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError

from apps.assessments.models import ExperienceLevel, Question, Section
from apps.common.models import Skill


class Command(BaseCommand):
    help = "Generate MCQs with Anthropic and add them to the question bank."

    def add_arguments(self, parser):
        target = parser.add_mutually_exclusive_group(required=True)
        target.add_argument("--skill")
        target.add_argument("--aptitude", action="store_true")
        parser.add_argument("--level", default="any", choices=ExperienceLevel.values)
        parser.add_argument("--count", type=int, default=20)

    def handle(self, *args, **options):
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise CommandError("Set ANTHROPIC_API_KEY.")
        topic = "aptitude and logical reasoning" if options["aptitude"] else options["skill"]
        skill = None if options["aptitude"] else Skill.objects.from_names([options["skill"]])[0]
        remaining, added = options["count"], 0
        while remaining > 0:
            size = min(remaining, 10)
            avoid = list(Question.objects.filter(skill=skill).order_by("-pk").values_list("text", flat=True)[:50])
            prompt = (
                f"Write {size} multiple-choice questions on {topic}, experience level {options['level']}. "
                "Reply with only a JSON array of objects with keys text, options (4 strings) and "
                f"answer (correct option number, 1-4). Do not repeat: {json.dumps(avoid)}")
            added += self.store(self.ask(key, prompt), skill, options)
            remaining -= size
        self.stdout.write(self.style.SUCCESS(f"Added {added} question(s)."))

    def ask(self, key, prompt):
        request = urllib.request.Request(
            "https://api.anthropic.com/v1/messages",
            data=json.dumps({
                "model": os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-6"),
                "max_tokens": 8000,
                "messages": [{"role": "user", "content": prompt}],
            }).encode(),
            headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                blocks = json.load(response)["content"]
            text = "".join(b.get("text", "") for b in blocks)
            return json.loads(text[text.index("["):text.rindex("]") + 1])
        except (OSError, ValueError, KeyError) as error:
            raise CommandError(f"Generation failed: {error}") from error

    def store(self, items, skill, options):
        added = 0
        for item in items:
            try:
                question = Question(
                    section=Section.APTITUDE if options["aptitude"] else Section.TECHNICAL,
                    skill=skill, experience_level=options["level"],
                    text=item["text"], options=item["options"], answer=int(item["answer"]))
                question.full_clean()
            except (KeyError, TypeError, ValueError, ValidationError):
                continue
            if not Question.objects.filter(text=question.text).exists():
                question.save()
                added += 1
        return added
