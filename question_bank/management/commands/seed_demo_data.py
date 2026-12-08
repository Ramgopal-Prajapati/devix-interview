from django.core.management.base import BaseCommand
from django.utils.text import slugify
from question_bank.models import JobRole, Skill, Question, QuestionSkill
from courses.models import Course, Lesson
from core.models import PlatformTestimonial
from ai_engine.models import PlatformSetting


class Command(BaseCommand):
    help = "Seed comprehensive initial dataset: Job Roles, Skills, Question Bank, Courses, Testimonials, and Platform Settings."

    def handle(self, *args, **options):
        self.stdout.write("Starting DeviX Platform Data Seeding...")

        # 1. Platform Settings
        PlatformSetting.set_setting("ACTIVE_AI_PROVIDER", "GEMINI", "Currently active LLM Provider (GEMINI, HUGGINGFACE, OLLAMA, RULE_BASED)")
        PlatformSetting.set_setting("GEMINI_MODEL", "gemini-1.5-flash", "Gemini Model identifier")
        PlatformSetting.set_setting("ENABLE_VOICE", "True", "Enable browser voice speech recognition & synthesis")
        PlatformSetting.set_setting("ENABLE_FALLBACK", "True", "Fallback automatically to Rule-Based engine if LLM provider fails")
        PlatformSetting.set_setting("REPETITION_THRESHOLD", "0.75", "Semantic similarity threshold for deprioritizing previously seen questions")
        self.stdout.write(self.style.SUCCESS("[OK] Platform Settings initialized."))

        # 2. Roles
        technical_roles = [
            ("Software Engineer", "Core software development, design patterns, scalable architectures, algorithms and systems design.", "fa-solid fa-code"),
            ("Frontend Developer", "Building responsive, modern, performant web interfaces with HTML, CSS, JavaScript, and modern frameworks.", "fa-solid fa-palette"),
            ("Backend Developer", "Server-side logic, database architecture, API design, security, scalability, and background queues.", "fa-solid fa-server"),
            ("Full Stack Developer", "End-to-end web engineering covering frontend, backend APIs, relational & NoSQL databases, and cloud deployment.", "fa-solid fa-layer-group"),
            ("Python Developer", "Python architecture, OOP, Django/Flask frameworks, API development, scripting, and data pipelines.", "fa-brands fa-python"),
            ("Java Developer", "Enterprise Java applications, Spring Boot, microservices, multithreading, JVM optimization.", "fa-brands fa-java"),
            ("C++ Developer", "High performance systems, memory management, algorithms, STL, low-level OS interfaces.", "fa-solid fa-laptop-code"),
            ("Data Analyst", "Transforming raw data into actionable insights using SQL, Excel, Python, Power BI, and Tableau dashboards.", "fa-solid fa-chart-line"),
            ("Data Scientist", "Statistical modeling, exploratory data analysis, predictive modeling, machine learning algorithms and visualizations.", "fa-solid fa-flask"),
            ("Machine Learning Engineer", "Developing and deploying production ML models, deep learning pipelines, TensorFlow, PyTorch, and MLOps.", "fa-solid fa-brain"),
            ("AI Engineer", "Building generative AI applications, LLM agents, RAG pipelines, prompt engineering, and API integrations.", "fa-solid fa-robot"),
            ("Cloud Engineer", "Cloud infrastructure design, AWS, Azure, Google Cloud, Terraform, serverless architecture.", "fa-solid fa-cloud"),
            ("DevOps Engineer", "CI/CD pipelines, containerization (Docker, Kubernetes), monitoring, automated provisioning and infrastructure as code.", "fa-solid fa-gears"),
            ("Cybersecurity Analyst", "Threat assessment, network security, vulnerability scanning, security audits, and incident response.", "fa-solid fa-shield-halved"),
            ("Database Developer", "Relational database schema modeling, query optimization, indexing strategies, stored procedures, and triggers.", "fa-solid fa-database"),
            ("Power BI Developer", "Data modeling, DAX calculations, interactive reporting, dashboards, and enterprise ETL workflows.", "fa-solid fa-chart-pie"),
            ("QA Engineer", "Automated and manual software testing, test cases, Cypress, Selenium, performance and regression testing.", "fa-solid fa-bug"),
            ("SQL Developer", "Advanced SQL queries, complex joins, window functions, query execution plan tuning, and ETL transformations.", "fa-solid fa-table"),
            ("Mobile Application Developer", "Cross-platform and native mobile applications, state management, API synchronization, responsive mobile UX.", "fa-solid fa-mobile-screen"),
        ]

        non_technical_roles = [
            ("Data Entry Operator", "Accurate high-speed data capture, verification, spreadsheet management, and document formatting.", "fa-solid fa-keyboard"),
            ("Tally Operator", "Daily accounting entries, vouchers, ledger maintenance, GST entries, and financial report generation in Tally.", "fa-solid fa-calculator"),
            ("Accountant", "Balance sheet preparation, ledger reconciliation, tax compliance, profit & loss analysis, and audit preparation.", "fa-solid fa-book-bookmark"),
            ("Excel Operator", "Data consolidation, advanced formulas (VLOOKUP, XLOOKUP, INDEX/MATCH), pivot tables, and conditional formatting.", "fa-solid fa-file-excel"),
            ("Business Analyst", "Requirement gathering, process mapping, user stories, stakeholder communication, and functional specifications.", "fa-solid fa-briefcase"),
            ("HR Executive", "Talent acquisition, screening, employee onboarding, attendance, workplace policies, and HR operations.", "fa-solid fa-users"),
            ("Digital Marketing Executive", "SEO, SEM, social media campaigns, Google Analytics, content strategy, email marketing, and conversion funnels.", "fa-solid fa-bullhorn"),
            ("Sales Executive", "Lead generation, client prospecting, consultative pitching, objection handling, CRM tracking, and deal closure.", "fa-solid fa-handshake"),
            ("Customer Support Executive", "Customer inquiry handling, ticket resolution, empathy in communication, conflict management, and SLA compliance.", "fa-solid fa-headset"),
            ("Teacher", "Curriculum planning, student engagement, classroom management, pedagogical instruction, and learning assessment.", "fa-solid fa-chalkboard-user"),
            ("Trainer", "Corporate skills training, workshop facilitation, interactive coaching, capability building, and progress evaluation.", "fa-solid fa-person-chalkboard"),
            ("Operations Executive", "Workflow optimization, supply chain coordination, inventory oversight, quality checks, and operational KPIs.", "fa-solid fa-dolly"),
            ("Finance Executive", "Cash flow forecasting, investment evaluation, risk mitigation, budgetary variance analysis, and reporting.", "fa-solid fa-coins"),
            ("Banking Associate", "Retail banking transactions, KYC documentation, account maintenance, customer loan advisory, and compliance.", "fa-solid fa-building-columns"),
            ("Business Development Executive", "Market research, B2B partnerships, strategic sales outreach, proposal formulation, and relationship building.", "fa-solid fa-chart-simple"),
        ]

        role_objs = {}
        for name, desc, icon in technical_roles:
            role, _ = JobRole.objects.get_or_create(
                name=name,
                defaults={'slug': slugify(name), 'category': 'technical', 'description': desc, 'icon_class': icon}
            )
            role_objs[name] = role

        for name, desc, icon in non_technical_roles:
            role, _ = JobRole.objects.get_or_create(
                name=name,
                defaults={'slug': slugify(name), 'category': 'non_technical', 'description': desc, 'icon_class': icon}
            )
            role_objs[name] = role

        self.stdout.write(self.style.SUCCESS(f"[OK] {len(role_objs)} Job Roles created/updated."))

        # 3. Skills
        technical_skills = [
            "HTML, CSS, JavaScript",
            "Python",
            "Java",
            "C, C++",
            "Django",
            "Flask",
            "SQL, MySQL, PostgreSQL",
            "MongoDB",
            "Excel, Power BI, Tableau",
            "Pandas, NumPy, Matplotlib",
            "Machine Learning, Deep Learning, NLP",
            "Generative AI, LLMs, Prompt Engineering",
            "Cloud, AWS, Azure",
            "Git, GitHub, APIs",
            "Data Structures and Algorithms",
        ]

        non_technical_skills = [
            "Advanced Excel",
            "Tally and accounting",
            "GST fundamentals",
            "Communication",
            "Sales",
            "Customer service",
            "Business analysis",
            "HR fundamentals",
            "Teaching and presentation",
            "Financial analysis",
            "Banking operations",
            "Digital marketing",
        ]

        skill_objs = {}
        for s in technical_skills:
            obj, _ = Skill.objects.get_or_create(
                name=s,
                defaults={'slug': slugify(s), 'category': 'technical', 'description': f"Core mastery in {s}"}
            )
            skill_objs[s] = obj

        for s in non_technical_skills:
            obj, _ = Skill.objects.get_or_create(
                name=s,
                defaults={'slug': slugify(s), 'category': 'non_technical', 'description': f"Domain knowledge in {s}"}
            )
            skill_objs[s] = obj

        # Map skills to roles
        python_role = role_objs.get("Python Developer")
        if python_role:
            python_role.skills.add(skill_objs["Python"], skill_objs["Django"], skill_objs["SQL, MySQL, PostgreSQL"], skill_objs["Git, GitHub, APIs"])

        software_eng = role_objs.get("Software Engineer")
        if software_eng:
            software_eng.skills.add(skill_objs["Data Structures and Algorithms"], skill_objs["Python"], skill_objs["Git, GitHub, APIs"], skill_objs["SQL, MySQL, PostgreSQL"])

        accountant_role = role_objs.get("Accountant")
        if accountant_role:
            accountant_role.skills.add(skill_objs["Tally and accounting"], skill_objs["GST fundamentals"], skill_objs["Advanced Excel"], skill_objs["Financial analysis"])

        self.stdout.write(self.style.SUCCESS(f"[OK] {len(skill_objs)} Skills created/mapped."))

        # 4. Question Bank
        questions_data = [
            # HR & Introduction
            {
                "section_type": "hr",
                "role": None,
                "skills": ["Communication"],
                "difficulty": "beginner",
                "question_type": "spoken",
                "text": "Please tell me about yourself, highlighting your educational background, key skills, and your core career aspirations.",
                "expected": "A structured introduction using the Present-Past-Future model: current role/studies, academic milestones, key technical or professional achievements, and why this interview aligns with future career goals.",
                "rubric": {"clarity": 25, "relevance": 25, "structure": 25, "confidence": 25}
            },
            {
                "section_type": "hr",
                "role": None,
                "skills": ["Communication"],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "What do you consider your greatest professional strength, and what is one area you are currently striving to improve?",
                "expected": "Mentions a concrete strength backed by an example (e.g., analytical problem-solving or persistence), and an authentic growth area along with proactive actionable steps being taken to improve.",
                "rubric": {"self_awareness": 30, "example_quality": 35, "growth_mindset": 35}
            },
            {
                "section_type": "hr",
                "role": None,
                "skills": ["Communication"],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "Why are you interested in pursuing this specific job role, and what motivated you to prepare for it?",
                "expected": "Demonstrates clear understanding of role duties, personal passion, alignment with skill sets, and realistic long-term career direction.",
                "rubric": {"role_awareness": 35, "motivation": 35, "articulation": 30}
            },
            {
                "section_type": "hr",
                "role": None,
                "skills": ["Communication"],
                "difficulty": "advanced",
                "question_type": "spoken",
                "text": "Where do you envision yourself five years from now in your professional journey?",
                "expected": "Articulates realistic milestones: mastering core domain competencies, taking technical or team leadership responsibility, and adding business value.",
                "rubric": {"vision": 35, "ambition": 30, "practicality": 35}
            },
            {
                "section_type": "hr",
                "role": None,
                "skills": ["Communication"],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "Describe a difficult situation or project roadblock you encountered in the past and explain how you overcame it.",
                "expected": "Follows the STAR format (Situation, Task, Action, Result). Emphasizes personal problem solving, adaptability, collaboration, and post-resolution learnings.",
                "rubric": {"star_structure": 35, "action_orientation": 35, "outcome": 30}
            },

            # Technical - Python
            {
                "section_type": "technical",
                "role": role_objs.get("Python Developer"),
                "skills": ["Python"],
                "difficulty": "beginner",
                "question_type": "spoken",
                "text": "Explain the key differences between a Python List and a Tuple. In what scenarios would you choose a tuple over a list?",
                "expected": "Lists are mutable, defined with brackets [], dynamic sizing. Tuples are immutable, defined with parentheses (), consume less memory, can serve as dictionary keys, and protect data against accidental modification.",
                "rubric": {"mutability": 35, "memory_performance": 30, "practical_use_case": 35}
            },
            {
                "section_type": "technical",
                "role": role_objs.get("Python Developer"),
                "skills": ["Python"],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "How do Python generators work, what is the role of the yield keyword, and how does lazy evaluation improve memory efficiency?",
                "expected": "Generators produce items on demand using yield without storing the entire sequence in memory. They maintain state between iterations, providing O(1) memory consumption for streaming large datasets.",
                "rubric": {"yield_semantics": 35, "state_retention": 35, "memory_benefit": 30}
            },
            {
                "section_type": "technical",
                "role": role_objs.get("Python Developer"),
                "skills": ["Python"],
                "difficulty": "advanced",
                "question_type": "spoken",
                "text": "Explain how Python's Global Interpreter Lock (GIL) impacts multithreading versus multiprocessing in CPU-bound vs I/O-bound applications.",
                "expected": "GIL allows only one native thread to execute Python bytecode at a time. For I/O-bound tasks, multithreading or asyncio is effective because threads release the GIL while waiting. For CPU-bound tasks, multiprocessing or C-extensions are required to utilize multiple CPU cores.",
                "rubric": {"gil_definition": 30, "io_bound_impact": 35, "cpu_bound_workarounds": 35}
            },

            # Technical - Django
            {
                "section_type": "technical",
                "role": role_objs.get("Python Developer"),
                "skills": ["Django"],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "Explain the request-response lifecycle in Django from the moment an HTTP request reaches the WSGI/ASGI server until a response is sent back.",
                "expected": "Request flows through WSGI/ASGI -> Security & Session Middleware -> URL resolver (urls.py) -> View logic (CBV or FBV) -> ORM database queries -> Template rendering / JSON serialization -> Response middleware -> Client.",
                "rubric": {"lifecycle_sequence": 40, "middleware_understanding": 30, "orm_integration": 30}
            },
            {
                "section_type": "technical",
                "role": role_objs.get("Python Developer"),
                "skills": ["Django"],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "What is the N+1 queries problem in Django ORM and how do select_related and prefetch_related solve it?",
                "expected": "N+1 happens when accessing foreign keys in a loop triggers separate queries per item. select_related does SQL JOIN for single-valued relationships (ForeignKey, OneToOne). prefetch_related does a separate SQL query with IN clause for multi-valued relationships (ManyToMany).",
                "rubric": {"n_plus_one_explanation": 35, "select_related_join": 35, "prefetch_related_logic": 30}
            },

            # Technical - SQL & Database
            {
                "section_type": "technical",
                "role": role_objs.get("SQL Developer"),
                "skills": ["SQL, MySQL, PostgreSQL"],
                "difficulty": "beginner",
                "question_type": "spoken",
                "text": "What is the difference between WHERE and HAVING clauses in SQL?",
                "expected": "WHERE filters rows before any grouping or aggregation takes place. HAVING filters groups after GROUP BY aggregation has been computed.",
                "rubric": {"where_timing": 40, "having_aggregation": 40, "examples": 20}
            },
            {
                "section_type": "technical",
                "role": role_objs.get("SQL Developer"),
                "skills": ["SQL, MySQL, PostgreSQL"],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "Explain Database Normalization up to Third Normal Form (3NF). Why is normalization important and when might denormalization be justified?",
                "expected": "1NF: Atomic values, unique rows. 2NF: 1NF + no partial dependency on composite key. 3NF: 2NF + no transitive dependency. Prevents update/insert/delete anomalies. Denormalization is justified in read-heavy analytics or data warehouses to reduce costly JOIN operations.",
                "rubric": {"1nf_2nf_3nf_accuracy": 50, "anomaly_prevention": 25, "denormalization_tradeoffs": 25}
            },

            # Practical Coding
            {
                "section_type": "practical",
                "role": role_objs.get("Python Developer"),
                "skills": ["Python", "Data Structures and Algorithms"],
                "difficulty": "beginner",
                "question_type": "coding",
                "text": "Write a Python function `two_sum(nums, target)` that returns the indices of the two numbers such that they add up to target. Optimize for O(n) time complexity.",
                "starter_code": "def two_sum(nums, target):\n    # Return [index1, index2]\n    seen = {}\n    for i, num in enumerate(nums):\n        complement = target - num\n        if complement in seen:\n            return [seen[complement], i]\n        seen[num] = i\n    return []\n",
                "expected": "A hash map solution storing complement values and their corresponding indices, achieving O(N) time and O(N) space complexity.",
                "rubric": {"hashmap_logic": 40, "edge_cases": 30, "time_complexity": 30}
            },
            {
                "section_type": "practical",
                "role": role_objs.get("SQL Developer"),
                "skills": ["SQL, MySQL, PostgreSQL"],
                "difficulty": "intermediate",
                "question_type": "practical_task",
                "text": "Given an `employees` table with columns (id, name, department_id, salary), write an SQL query using a window function to find the second highest salary in each department.",
                "starter_code": "SELECT department_id, name, salary\nFROM (\n    SELECT department_id, name, salary,\n           DENSE_RANK() OVER (PARTITION BY department_id ORDER BY salary DESC) as rank\n    FROM employees\n) ranked\nWHERE rank = 2;",
                "expected": "Using DENSE_RANK() or ROW_NUMBER() over PARTITION BY department_id ORDER BY salary DESC wrapped in a subquery or CTE filtering where rank = 2.",
                "rubric": {"window_function_syntax": 40, "partitioning": 35, "filtering": 25}
            },

            # Non-Technical / Accounting
            {
                "section_type": "technical",
                "role": role_objs.get("Accountant"),
                "skills": ["Tally and accounting", "GST fundamentals"],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "Explain the Golden Rules of Accounting for Personal, Real, and Nominal accounts with a practical transaction example for each.",
                "expected": "Personal: Debit the receiver, Credit the giver. Real: Debit what comes in, Credit what goes out. Nominal: Debit all expenses/losses, Credit all incomes/gains. Practical examples provided for each rule.",
                "rubric": {"rules_definition": 50, "real_examples": 30, "accounting_accuracy": 20}
            },
            {
                "section_type": "practical",
                "role": role_objs.get("Accountant"),
                "skills": ["Advanced Excel"],
                "difficulty": "intermediate",
                "question_type": "practical_task",
                "text": "Explain how you would use INDEX and MATCH instead of VLOOKUP in Excel to look up values to the left of the search column, and handle missing values with IFERROR.",
                "starter_code": "=IFERROR(INDEX(return_range, MATCH(lookup_value, lookup_range, 0)), \"Not Found\")",
                "expected": "MATCH identifies the row position of lookup_value in lookup_range; INDEX retrieves the cell value at that position from return_range. It is dynamic, does not break with inserted columns, and looks up both left and right.",
                "rubric": {"index_match_logic": 40, "left_lookup_explanation": 30, "error_handling": 30}
            },

            # Project Questions
            {
                "section_type": "projects",
                "role": None,
                "skills": ["Git, GitHub, APIs"],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "Tell me about a major technical project you built. What was the central problem it addressed, what architecture did you choose, and what was your specific individual contribution?",
                "expected": "Clearly articulates the problem statement, user personas, architectural tiers (frontend, backend, DB, integrations), and separates personal contributions from team deliverables.",
                "rubric": {"problem_clarity": 25, "architecture": 30, "personal_impact": 25, "engineering_decisions": 20}
            },
            {
                "section_type": "projects",
                "role": None,
                "skills": ["Git, GitHub, APIs"],
                "difficulty": "advanced",
                "question_type": "spoken",
                "text": "In your most significant project, what was the toughest bug, performance bottleneck, or design challenge you faced, and how did you diagnose and resolve it?",
                "expected": "Identifies a realistic technical challenge (e.g. database query latency, race condition, caching inconsistency, or third-party API timeout) and describes systematic diagnostic steps (profiling, logs, tests) and the resolution.",
                "rubric": {"troubleshooting_depth": 40, "root_cause_analysis": 35, "preventative_action": 25}
            },

            # Behavioral & Situational
            {
                "section_type": "behavioral",
                "role": None,
                "skills": ["Communication"],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "Imagine you are working against a tight project deadline, but you discover a critical issue or missing requirement 24 hours before release. How would you handle this situation?",
                "expected": "Does not hide the problem. Immediately assesses severity, drafts risk analysis and mitigation options, alerts team leads and stakeholders with solutions (e.g., hotfix, scope trim, or controlled delay), and communicates transparently.",
                "rubric": {"transparency": 35, "crisis_management": 35, "stakeholder_communication": 30}
            },
            {
                "section_type": "behavioral",
                "role": None,
                "skills": ["Communication"],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "Describe how you resolve technical disagreements with a peer or team member when you have differing viewpoints on an implementation strategy.",
                "expected": "Maintains professional respect, focuses on data and architectural principles rather than ego, creates proof-of-concept benchmarks if needed, consults team leads, and commits once a team decision is reached.",
                "rubric": {"empathy_and_respect": 35, "objective_evaluation": 35, "disagree_and_commit": 30}
            },
        ]

        created_questions = 0
        for qd in questions_data:
            q, created = Question.objects.get_or_create(
                question_text=qd["text"],
                defaults={
                    "section_type": qd["section_type"],
                    "job_role": qd.get("role"),
                    "difficulty": qd["difficulty"],
                    "question_type": qd["question_type"],
                    "starter_code": qd.get("starter_code", ""),
                    "expected_answer": qd["expected"],
                    "rubric_json": qd.get("rubric", {}),
                    "is_active": True,
                }
            )
            if created:
                created_questions += 1
                for s_name in qd.get("skills", []):
                    s_obj = skill_objs.get(s_name)
                    if s_obj:
                        QuestionSkill.objects.get_or_create(question=q, skill=s_obj, is_primary=True)

        self.stdout.write(self.style.SUCCESS(f"[OK] Question bank seeded ({created_questions} new questions)."))

        # 5. Courses
        courses_data = [
            {
                "title": "Mastering Modern Python & Backend Architecture",
                "category": "technical",
                "difficulty": "Intermediate",
                "price": 0.00,
                "is_free": True,
                "desc": "A complete guide to writing clean, maintainable, production-ready Python code with advanced OOP, data structures, generators, decorators, and REST API design.",
                "instructor": "DeviX Technical Academy",
                "duration": 4.5,
                "lessons": [
                    ("Python Data Structures & Memory Model", "Deep dive into mutability, reference counting, hash tables, list slicing, and performance optimization.", 25),
                    ("Functional Programming & Decorators", "Higher-order functions, closures, custom decorators, and generator pipelines.", 30),
                    ("Object-Oriented Architecture & Design Patterns", "SOLID principles, abstract classes, dataclasses, context managers, and factory patterns.", 35),
                    ("RESTful API Development with Django REST Framework", "Serializers, ViewSets, authentication filters, permissions, and query optimization.", 40),
                ]
            },
            {
                "title": "SQL Mastery: From Fundamentals to Complex Joins & Optimization",
                "category": "technical",
                "difficulty": "Beginner",
                "price": 0.00,
                "is_free": True,
                "desc": "Master relational database management, schema design, subqueries, CTEs, window functions, and query plan indexing strategies.",
                "instructor": "DeviX Data Guild",
                "duration": 3.0,
                "lessons": [
                    ("Relational Database Fundamentals & Schemas", "Primary keys, foreign keys, constraints, normalization rules, and ER diagrams.", 20),
                    ("Joins & Aggregations", "INNER, LEFT, RIGHT, FULL OUTER joins, GROUP BY, HAVING, and aggregate functions.", 25),
                    ("Window Functions & Analytics", "ROW_NUMBER, RANK, DENSE_RANK, LAG, LEAD, and PARTITION BY clauses.", 30),
                    ("Indexing Strategies & Query Optimization", "B-tree indexes, execution plans, analyzing slow queries, and avoiding table scans.", 35),
                ]
            },
            {
                "title": "Full Stack Interview Accelerator (Frontend + Backend)",
                "category": "career_prep",
                "difficulty": "Advanced",
                "price": 49.00,
                "is_free": False,
                "desc": "Intensive hands-on preparation for senior full stack engineering interviews covering system design, cloud deployments, and coding assessments.",
                "instructor": "Senior Tech Leads at DeviX",
                "duration": 8.0,
                "lessons": [
                    ("System Architecture & Microservices", "Decoupling systems, message brokers, caching strategies with Redis, and DB replication.", 45),
                    ("Advanced Frontend State & Performance", "Virtual DOM, bundle splitting, memory leak prevention, and responsive web accessibility.", 40),
                    ("Authentication, OAuth2 & Security Hardening", "JWT vs Session tokens, CORS, CSRF, rate limiting, and OWASP Top 10 prevention.", 45),
                    ("Mock Engineering System Design Interview", "Step-by-step walkthrough of designing scalable real-time chat and e-commerce platforms.", 50),
                ]
            },
            {
                "title": "Business Accounting & Financial Statement Analysis",
                "category": "non_technical",
                "difficulty": "Beginner",
                "price": 0.00,
                "is_free": True,
                "desc": "Learn practical corporate bookkeeping, Tally voucher entry, GST compliance, and balance sheet reconciliation.",
                "instructor": "DeviX Commerce Faculty",
                "duration": 3.5,
                "lessons": [
                    ("Accounting Principles & Double-Entry Bookkeeping", "Journal entries, ledgers, trial balance, and the three golden rules.", 25),
                    ("Tally Prime Practical Setup", "Company creation, ledger group mapping, voucher entry, and invoicing.", 30),
                    ("GST Fundamentals & Compliance", "CGST, SGST, IGST calculations, tax invoices, and return filings.", 30),
                ]
            }
        ]

        for cdata in courses_data:
            course, _ = Course.objects.get_or_create(
                title=cdata["title"],
                defaults={
                    "slug": slugify(cdata["title"]),
                    "category": cdata["category"],
                    "difficulty": cdata["difficulty"],
                    "price": cdata["price"],
                    "is_free": cdata["is_free"],
                    "is_published": True,
                    "description": cdata["desc"],
                    "instructor": cdata["instructor"],
                    "duration_hours": cdata["duration"],
                }
            )
            for order, (ltitle, lcontent, ldur) in enumerate(cdata["lessons"], start=1):
                Lesson.objects.get_or_create(
                    course=course,
                    order=order,
                    defaults={
                        "title": ltitle,
                        "slug": slugify(ltitle),
                        "content": lcontent,
                        "duration_minutes": ldur,
                        "is_preview": order == 1,
                    }
                )

        self.stdout.write(self.style.SUCCESS("[OK] Courses and Lessons catalog seeded."))

        # 6. Genuine Platform Testimonials
        testimonials_data = [
            ("Aakash Sharma", "Software Engineer at CloudTech", "NIT Kurukshetra", "DeviX gave me the realistic interview simulations I desperately needed. The live voice interaction and personalized question follow-ups felt authentic and prepared me for my actual tech rounds.", 5),
            ("Priya Nair", "Full Stack Trainee", "SRM University", "The feedback breakdown after each answer is incredible. It doesn't just give a random score—it highlights exact missing concepts and tells you how to answer better.", 5),
            ("Rahul Verma", "Junior Data Analyst", "Delhi University", "Practicing SQL and Python scenarios with DeviX gave me the confidence to ace my live hiring test. Best AI interview prep tool hands down.", 5),
            ("Simran Kaur", "HR Associate", "Symbiosis Institute", "The non-technical questions and behavioral evaluations test real workplace situations. I recommend DeviX to all college graduates.", 5)
        ]

        for name, role_tit, comp, content, rating in testimonials_data:
            PlatformTestimonial.objects.get_or_create(
                name=name,
                defaults={
                    "role_or_title": role_tit,
                    "company_or_college": comp,
                    "content": content,
                    "rating": rating,
                    "is_featured": True,
                }
            )

        self.stdout.write(self.style.SUCCESS("[OK] Genuine Platform Testimonials seeded."))
        self.stdout.write(self.style.SUCCESS("DeviX Initial Database Seeding Completed Successfully!"))
