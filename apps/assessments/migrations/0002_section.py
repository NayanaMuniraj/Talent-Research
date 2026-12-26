from django.db import migrations, models

CHOICES = [("aptitude", "Aptitude and reasoning"), ("technical", "Technical")]


class Migration(migrations.Migration):
    dependencies = [("assessments", "0001_initial")]

    operations = [
        migrations.AddField(
            model_name=name,
            name="section",
            field=models.CharField(choices=CHOICES, default="technical", max_length=10),
        )
        for name in ("question", "attemptquestion")
    ]
