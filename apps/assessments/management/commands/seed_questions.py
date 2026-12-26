"""Backup question bank: python manage.py seed_questions"""
from django.core.management.base import BaseCommand

from apps.assessments.models import Question, Section

# question | correct answer | three wrong answers
TECHNICAL = """Which structure is FIFO?|Queue|Stack|Tree|Graph
Which structure is LIFO?|Stack|Queue|Heap|Set
Binary search needs the data to be|Sorted|Unique|Numeric|Linked
Binary search time complexity?|O(log n)|O(n)|O(n log n)|O(1)
Average hash table lookup?|O(1)|O(n)|O(log n)|O(n^2)
Worst case of quicksort?|O(n^2)|O(n)|O(log n)|O(n log n)
SQL clause that filters groups?|HAVING|WHERE|ORDER BY|LIMIT
A primary key must be|Unique and not null|Nullable|A string|Repeated
JOIN returning only matching rows?|INNER JOIN|LEFT JOIN|FULL JOIN|CROSS JOIN
An index mainly speeds up|Reads|Inserts|Backups|Deletes of tables
The A in ACID stands for|Atomicity|Availability|Accuracy|Access
HTTP status for not found?|404|200|301|500
HTTP status for forbidden?|403|401|302|502
Which HTTP method is not idempotent?|POST|GET|PUT|DELETE
HTTPS uses which protocol for encryption?|TLS|FTP|SMTP|ARP
Default HTTPS port?|443|80|22|25
DNS translates|Names to IP addresses|IP to MAC|HTML to text|Ports to files
Which is a version control system?|Git|Nginx|Redis|Docker
Git command to record staged changes?|git commit|git push|git add|git fetch
Hiding internal state in a class is|Encapsulation|Inheritance|Recursion|Iteration
A subclass reusing parent behaviour is|Inheritance|Compilation|Hashing|Caching
A recursive function must have|A base case|A loop|A class|A global
Passwords should be stored as|Salted hashes|Plain text|Base64|Encrypted cookies
SQL injection is prevented by|Parameterised queries|Longer passwords|Caching|Indexes
A deadlock involves processes that|Wait on each other|Finish early|Use no locks|Share nothing
Which memory is volatile?|RAM|SSD|ROM|DVD
Binary of decimal 10?|1010|1001|1100|0110
A unit test checks|A small piece of code|Server uptime|UI colours|Network speed
JSON is a|Data format|Database|Language runtime|Protocol server
REST resources are identified by|URLs|Threads|Sockets only|Cookies"""


class Command(BaseCommand):
    help = "Load the backup question bank (safe to run twice)."

    def add(self, section, text, right, wrong):
        Question.objects.get_or_create(
            text=text, defaults={"section": section, "options": [right, *wrong], "answer": 1})

    def handle(self, *args, **options):
        for line in TECHNICAL.splitlines():
            text, right, *wrong = line.split("|")
            self.add(Section.TECHNICAL, text, right, wrong)
        for n in range(1, 11):
            a, b = 10 * n + 20, 5 * (n % 4 + 1)
            self.add(Section.APTITUDE, f"What is {b}% of {a * 10}?", str(a * b // 10),
                     [str(a * b // 10 + k) for k in (5, 10, 15)])
            self.add(Section.APTITUDE, f"Next number: {n}, {n + 3}, {n + 6}, {n + 9}, ?", str(n + 12),
                     [str(n + k) for k in (11, 13, 15)])
            self.add(Section.APTITUDE, f"A car covers {60 * n} km in {n + 1} hours at constant speed. Distance in {2 * (n + 1)} hours?",
                     f"{120 * n} km", [f"{120 * n + k} km" for k in (10, 20, 30)])
        self.stdout.write(self.style.SUCCESS("Backup question bank ready."))
