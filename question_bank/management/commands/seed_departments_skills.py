from django.core.management.base import BaseCommand
from django.utils.text import slugify
from question_bank.models import JobRole, Skill
from ai_engine.models import PlatformSetting


class Command(BaseCommand):
    help = "Populate comprehensive Tech & Non-Tech Departments, Job Roles, Skills, and Role-Skill mappings."

    def handle(self, *args, **options):
        self.stdout.write("Seeding Tech & Non-Tech Departments, Roles, and Skills...")

        # Ensure Gemini model default is up-to-date
        current_model = PlatformSetting.get_setting("GEMINI_MODEL", "")
        if not current_model or "1.5" in current_model or "2.0" in current_model or "2.5" in current_model:
            PlatformSetting.set_setting(
                "GEMINI_MODEL",
                "gemini-3.8-flash",
                "Current Google Gemini Model identifier"
            )

        # 1. Comprehensive Skills Catalog
        # (name, category, department)
        skills_catalog = [
            # Technical: Software & Web Engineering
            ("HTML, CSS, JavaScript", "technical", "Software & Web Engineering"),
            ("TypeScript", "technical", "Software & Web Engineering"),
            ("React.js & Next.js", "technical", "Software & Web Engineering"),
            ("Angular & RxJS", "technical", "Software & Web Engineering"),
            ("Vue.js & Nuxt", "technical", "Software & Web Engineering"),
            ("Tailwind CSS & UI Architecture", "technical", "Software & Web Engineering"),
            ("Python", "technical", "Software & Web Engineering"),
            ("Django", "technical", "Software & Web Engineering"),
            ("FastAPI", "technical", "Software & Web Engineering"),
            ("Flask", "technical", "Software & Web Engineering"),
            ("Node.js & Express.js", "technical", "Software & Web Engineering"),
            ("Java", "technical", "Software & Web Engineering"),
            ("Spring Boot & Microservices", "technical", "Software & Web Engineering"),
            ("C, C++", "technical", "Software & Web Engineering"),
            ("C# & .NET Core", "technical", "Software & Web Engineering"),
            ("PHP & Laravel", "technical", "Software & Web Engineering"),
            ("Go (Golang)", "technical", "Software & Web Engineering"),
            ("REST & GraphQL APIs", "technical", "Software & Web Engineering"),
            ("Data Structures and Algorithms", "technical", "Software & Web Engineering"),
            ("System Design & Scalability", "technical", "Software & Web Engineering"),
            ("Git, GitHub, APIs", "technical", "Software & Web Engineering"),

            # Technical: Data, AI & Analytics
            ("SQL, MySQL, PostgreSQL", "technical", "Data, AI & Analytics"),
            ("MongoDB", "technical", "Data, AI & Analytics"),
            ("Redis & Caching", "technical", "Data, AI & Analytics"),
            ("Pandas, NumPy, Matplotlib", "technical", "Data, AI & Analytics"),
            ("Excel, Power BI, Tableau", "technical", "Data, AI & Analytics"),
            ("DAX & Data Modeling", "technical", "Data, AI & Analytics"),
            ("Machine Learning, Deep Learning, NLP", "technical", "Data, AI & Analytics"),
            ("PyTorch & TensorFlow", "technical", "Data, AI & Analytics"),
            ("Scikit-Learn & Feature Engineering", "technical", "Data, AI & Analytics"),
            ("Generative AI, LLMs, Prompt Engineering", "technical", "Data, AI & Analytics"),
            ("RAG Pipelines & Vector Databases", "technical", "Data, AI & Analytics"),
            ("Apache Spark & Airflow", "technical", "Data, AI & Analytics"),
            ("ETL & Data Warehousing", "technical", "Data, AI & Analytics"),
            ("Statistics & Probability", "technical", "Data, AI & Analytics"),

            # Technical: Cloud, DevOps & Infrastructure
            ("Cloud, AWS, Azure", "technical", "Cloud, DevOps & Infrastructure"),
            ("Google Cloud Platform (GCP)", "technical", "Cloud, DevOps & Infrastructure"),
            ("Docker & Kubernetes", "technical", "Cloud, DevOps & Infrastructure"),
            ("Terraform & Infrastructure as Code", "technical", "Cloud, DevOps & Infrastructure"),
            ("CI/CD (GitHub Actions, Jenkins)", "technical", "Cloud, DevOps & Infrastructure"),
            ("Linux & Shell Scripting", "technical", "Cloud, DevOps & Infrastructure"),
            ("Networking (TCP/IP, DNS, HTTP)", "technical", "Cloud, DevOps & Infrastructure"),
            ("Monitoring (Prometheus, Grafana)", "technical", "Cloud, DevOps & Infrastructure"),

            # Technical: Databases & Cybersecurity
            ("Query Optimization & Indexing", "technical", "Databases & Cybersecurity"),
            ("PL/SQL & Stored Procedures", "technical", "Databases & Cybersecurity"),
            ("Network Security & Firewalls", "technical", "Databases & Cybersecurity"),
            ("OWASP Top 10 & AppSec", "technical", "Databases & Cybersecurity"),
            ("Vulnerability Assessment & Pentesting", "technical", "Databases & Cybersecurity"),
            ("SIEM & Incident Response", "technical", "Databases & Cybersecurity"),
            ("IAM, OAuth2 & Cryptography", "technical", "Databases & Cybersecurity"),

            # Technical: QA, Mobile & UI/UX
            ("Manual Testing & Test Case Design", "technical", "QA, Mobile & UI/UX"),
            ("Selenium, Playwright & Cypress", "technical", "QA, Mobile & UI/UX"),
            ("PyTest, JUnit & Automated QA", "technical", "QA, Mobile & UI/UX"),
            ("API Testing (Postman) & JMeter", "technical", "QA, Mobile & UI/UX"),
            ("Android (Kotlin / Java)", "technical", "QA, Mobile & UI/UX"),
            ("iOS (Swift / SwiftUI)", "technical", "QA, Mobile & UI/UX"),
            ("Flutter & Dart", "technical", "QA, Mobile & UI/UX"),
            ("React Native", "technical", "QA, Mobile & UI/UX"),
            ("Figma, Wireframing & Prototyping", "technical", "QA, Mobile & UI/UX"),
            ("UI/UX Research & Accessibility (a11y)", "technical", "QA, Mobile & UI/UX"),

            # Non-Technical: Finance, Accounting & Banking
            ("Tally and accounting", "non_technical", "Finance, Accounting & Banking"),
            ("GST fundamentals", "non_technical", "Finance, Accounting & Banking"),
            ("Income Tax, TDS & Compliance", "non_technical", "Finance, Accounting & Banking"),
            ("Balance Sheet & P&L Reconciliation", "non_technical", "Finance, Accounting & Banking"),
            ("Financial analysis", "non_technical", "Finance, Accounting & Banking"),
            ("Banking operations", "non_technical", "Finance, Accounting & Banking"),
            ("KYC, AML & Loan Underwriting", "non_technical", "Finance, Accounting & Banking"),
            ("Auditing & Risk Management", "non_technical", "Finance, Accounting & Banking"),
            ("Payroll & Statutory Compliance", "non_technical", "Finance, Accounting & Banking"),

            # Non-Technical: Office Admin & Data Operations
            ("Advanced Excel", "non_technical", "Office Admin & Data Operations"),
            ("High-Speed Data Entry & Verification", "non_technical", "Office Admin & Data Operations"),
            ("MIS Reporting & Pivot Dashboards", "non_technical", "Office Admin & Data Operations"),
            ("MS Office & Google Workspace", "non_technical", "Office Admin & Data Operations"),
            ("Office Administration & Scheduling", "non_technical", "Office Admin & Data Operations"),

            # Non-Technical: Human Resources & Talent
            ("HR fundamentals", "non_technical", "Human Resources & Talent"),
            ("Talent Acquisition & Sourcing", "non_technical", "Human Resources & Talent"),
            ("Candidate Screening & Interviewing", "non_technical", "Human Resources & Talent"),
            ("Employee Onboarding & Engagement", "non_technical", "Human Resources & Talent"),
            ("Performance Appraisal & OKRs", "non_technical", "Human Resources & Talent"),
            ("Conflict Resolution & Labor Policies", "non_technical", "Human Resources & Talent"),

            # Non-Technical: Sales, Marketing & Growth
            ("Sales", "non_technical", "Sales, Marketing & Growth"),
            ("B2B & B2C Consultative Pitching", "non_technical", "Sales, Marketing & Growth"),
            ("Lead Generation & Cold Outreach", "non_technical", "Sales, Marketing & Growth"),
            ("Negotiation & Objection Handling", "non_technical", "Sales, Marketing & Growth"),
            ("CRM Management (Salesforce, HubSpot)", "non_technical", "Sales, Marketing & Growth"),
            ("Digital marketing", "non_technical", "Sales, Marketing & Growth"),
            ("SEO, SEM & Google Ads", "non_technical", "Sales, Marketing & Growth"),
            ("Social Media & Content Strategy", "non_technical", "Sales, Marketing & Growth"),
            ("Google Analytics & Conversion Funnels", "non_technical", "Sales, Marketing & Growth"),

            # Non-Technical: Management, Strategy & Operations
            ("Business analysis", "non_technical", "Management, Strategy & Operations"),
            ("Requirement Gathering & BRD/FRD", "non_technical", "Management, Strategy & Operations"),
            ("Product Management & Roadmapping", "non_technical", "Management, Strategy & Operations"),
            ("Agile, Scrum & Kanban", "non_technical", "Management, Strategy & Operations"),
            ("Stakeholder & Vendor Management", "non_technical", "Management, Strategy & Operations"),
            ("Supply Chain & Inventory Control", "non_technical", "Management, Strategy & Operations"),
            ("Operations & Process Optimization", "non_technical", "Management, Strategy & Operations"),

            # Non-Technical: Customer Support & Education
            ("Communication", "soft_skill", "Customer Support & Education"),
            ("Customer service", "non_technical", "Customer Support & Education"),
            ("Ticket Resolution & SLA Compliance", "non_technical", "Customer Support & Education"),
            ("Teaching and presentation", "non_technical", "Customer Support & Education"),
            ("Curriculum & Lesson Planning", "non_technical", "Customer Support & Education"),
            ("Leadership & Team Collaboration", "soft_skill", "Management, Strategy & Operations"),
            ("Problem Solving & Critical Thinking", "soft_skill", "Management, Strategy & Operations"),
        ]

        skill_objs = {}
        for name, cat, dept in skills_catalog:
            obj, created = Skill.objects.get_or_create(
                name=name,
                defaults={
                    "slug": slugify(name),
                    "category": cat,
                    "department": dept,
                    "description": f"Core interview competency in {name} ({dept}).",
                    "is_active": True,
                }
            )
            if not created:
                changed = False
                if obj.department != dept:
                    obj.department = dept
                    changed = True
                if not obj.is_active:
                    obj.is_active = True
                    changed = True
                if changed:
                    obj.save()
            skill_objs[name] = obj

        # 2. Comprehensive Departments & Job Roles + Skill Mappings
        # Each entry: (role_name, category, department, icon_class, description, [skill_names])
        roles_catalog = [
            # --- TECHNICAL DEPARTMENTS ---
            # Dept 1: Software & Web Engineering
            (
                "Software Engineer", "technical", "Software & Web Engineering", "fa-solid fa-code",
                "Core software engineering, algorithms, clean architecture, APIs, and scalable system design.",
                ["Data Structures and Algorithms", "System Design & Scalability", "Python", "Java", "SQL, MySQL, PostgreSQL", "Git, GitHub, APIs", "REST & GraphQL APIs", "Docker & Kubernetes"]
            ),
            (
                "Frontend Developer", "technical", "Software & Web Engineering", "fa-solid fa-palette",
                "Responsive web interfaces, state management, browser performance, and modern JavaScript frameworks.",
                ["HTML, CSS, JavaScript", "TypeScript", "React.js & Next.js", "Tailwind CSS & UI Architecture", "Angular & RxJS", "Vue.js & Nuxt", "REST & GraphQL APIs", "Git, GitHub, APIs", "UI/UX Research & Accessibility (a11y)"]
            ),
            (
                "Backend Developer", "technical", "Software & Web Engineering", "fa-solid fa-server",
                "Server-side architecture, REST/GraphQL APIs, concurrency, caching, databases, and microservices.",
                ["Python", "Django", "FastAPI", "Node.js & Express.js", "Java", "Spring Boot & Microservices", "SQL, MySQL, PostgreSQL", "Redis & Caching", "REST & GraphQL APIs", "Docker & Kubernetes", "System Design & Scalability", "Git, GitHub, APIs"]
            ),
            (
                "Full Stack Developer", "technical", "Software & Web Engineering", "fa-solid fa-layer-group",
                "End-to-end engineering across frontend UI, backend APIs, relational/NoSQL databases, and cloud deployments.",
                ["HTML, CSS, JavaScript", "TypeScript", "React.js & Next.js", "Python", "Django", "Node.js & Express.js", "SQL, MySQL, PostgreSQL", "MongoDB", "REST & GraphQL APIs", "Docker & Kubernetes", "Cloud, AWS, Azure", "Git, GitHub, APIs"]
            ),
            (
                "Python Developer", "technical", "Software & Web Engineering", "fa-brands fa-python",
                "Python internals, OOP, async programming, Django/FastAPI/Flask services, and backend data workflows.",
                ["Python", "Django", "FastAPI", "Flask", "SQL, MySQL, PostgreSQL", "Redis & Caching", "REST & GraphQL APIs", "Data Structures and Algorithms", "PyTest, JUnit & Automated QA", "Git, GitHub, APIs"]
            ),
            (
                "Java Developer", "technical", "Software & Web Engineering", "fa-brands fa-java",
                "Enterprise Java applications, Spring Boot microservices, JVM tuning, concurrency, and SQL systems.",
                ["Java", "Spring Boot & Microservices", "Data Structures and Algorithms", "SQL, MySQL, PostgreSQL", "REST & GraphQL APIs", "Docker & Kubernetes", "System Design & Scalability", "Git, GitHub, APIs"]
            ),
            (
                "C++ Developer", "technical", "Software & Web Engineering", "fa-solid fa-laptop-code",
                "High-performance systems programming, memory management, STL, multithreading, and algorithms.",
                ["C, C++", "Data Structures and Algorithms", "System Design & Scalability", "Linux & Shell Scripting", "Networking (TCP/IP, DNS, HTTP)", "Git, GitHub, APIs"]
            ),
            (
                "Node.js & TypeScript Developer", "technical", "Software & Web Engineering", "fa-brands fa-node-js",
                "Event-driven backend services using Node.js, TypeScript, Express/NestJS, MongoDB, and Redis.",
                ["HTML, CSS, JavaScript", "TypeScript", "Node.js & Express.js", "MongoDB", "SQL, MySQL, PostgreSQL", "Redis & Caching", "REST & GraphQL APIs", "Docker & Kubernetes", "Git, GitHub, APIs"]
            ),
            (
                "PHP & Laravel Developer", "technical", "Software & Web Engineering", "fa-brands fa-php",
                "Modern PHP applications, Laravel MVC architecture, Eloquent ORM, queues, and RESTful APIs.",
                ["PHP & Laravel", "HTML, CSS, JavaScript", "SQL, MySQL, PostgreSQL", "Redis & Caching", "REST & GraphQL APIs", "Git, GitHub, APIs"]
            ),
            (
                ".NET / C# Developer", "technical", "Software & Web Engineering", "fa-solid fa-window-maximize",
                "Enterprise web and API development with C#, ASP.NET Core, Entity Framework, and Azure cloud.",
                ["C# & .NET Core", "SQL, MySQL, PostgreSQL", "REST & GraphQL APIs", "Cloud, AWS, Azure", "Docker & Kubernetes", "Git, GitHub, APIs"]
            ),

            # Dept 2: Data, AI & Analytics
            (
                "Data Analyst", "technical", "Data, AI & Analytics", "fa-solid fa-chart-line",
                "Transforming business datasets into actionable insights using SQL, Excel, Python, Power BI, and Tableau.",
                ["SQL, MySQL, PostgreSQL", "Excel, Power BI, Tableau", "DAX & Data Modeling", "Python", "Pandas, NumPy, Matplotlib", "Statistics & Probability", "ETL & Data Warehousing", "Communication"]
            ),
            (
                "Data Scientist", "technical", "Data, AI & Analytics", "fa-solid fa-flask",
                "Statistical modeling, A/B experimentation, predictive ML algorithms, and production data science.",
                ["Python", "Pandas, NumPy, Matplotlib", "Scikit-Learn & Feature Engineering", "Machine Learning, Deep Learning, NLP", "SQL, MySQL, PostgreSQL", "Statistics & Probability", "PyTorch & TensorFlow"]
            ),
            (
                "Machine Learning Engineer", "technical", "Data, AI & Analytics", "fa-solid fa-brain",
                "Training, optimizing, and serving scalable machine learning and deep learning models in production.",
                ["Python", "PyTorch & TensorFlow", "Machine Learning, Deep Learning, NLP", "Scikit-Learn & Feature Engineering", "FastAPI", "Docker & Kubernetes", "Apache Spark & Airflow", "Cloud, AWS, Azure"]
            ),
            (
                "AI Engineer", "technical", "Data, AI & Analytics", "fa-solid fa-robot",
                "Building generative AI apps, LLM agents, RAG architectures, prompt engineering, and AI APIs.",
                ["Python", "Generative AI, LLMs, Prompt Engineering", "RAG Pipelines & Vector Databases", "Machine Learning, Deep Learning, NLP", "FastAPI", "REST & GraphQL APIs", "Docker & Kubernetes"]
            ),
            (
                "Power BI Developer", "technical", "Data, AI & Analytics", "fa-solid fa-chart-pie",
                "Enterprise data modeling, complex DAX calculations, Power Query ETL, and executive dashboards.",
                ["Excel, Power BI, Tableau", "DAX & Data Modeling", "SQL, MySQL, PostgreSQL", "ETL & Data Warehousing", "Advanced Excel", "Business analysis"]
            ),
            (
                "Data Engineer", "technical", "Data, AI & Analytics", "fa-solid fa-diagram-project",
                "Distributed batch and streaming pipelines, data lakes, Spark, Airflow, and cloud data warehouses.",
                ["Python", "SQL, MySQL, PostgreSQL", "Apache Spark & Airflow", "ETL & Data Warehousing", "Cloud, AWS, Azure", "Docker & Kubernetes", "MongoDB"]
            ),

            # Dept 3: Cloud, DevOps & Infrastructure
            (
                "Cloud Engineer", "technical", "Cloud, DevOps & Infrastructure", "fa-solid fa-cloud",
                "Cloud architecture across AWS, Azure, and GCP, serverless systems, IAM security, and IaC.",
                ["Cloud, AWS, Azure", "Google Cloud Platform (GCP)", "Terraform & Infrastructure as Code", "Docker & Kubernetes", "Linux & Shell Scripting", "Networking (TCP/IP, DNS, HTTP)", "IAM, OAuth2 & Cryptography"]
            ),
            (
                "DevOps Engineer", "technical", "Cloud, DevOps & Infrastructure", "fa-solid fa-gears",
                "CI/CD automation, Kubernetes orchestration, Infrastructure as Code, observability, and release reliability.",
                ["Docker & Kubernetes", "CI/CD (GitHub Actions, Jenkins)", "Terraform & Infrastructure as Code", "Cloud, AWS, Azure", "Linux & Shell Scripting", "Monitoring (Prometheus, Grafana)", "Git, GitHub, APIs"]
            ),
            (
                "Site Reliability Engineer (SRE)", "technical", "Cloud, DevOps & Infrastructure", "fa-solid fa-heart-pulse",
                "High availability, SLOs/SLIs, incident response, chaos engineering, and large-scale observability.",
                ["Linux & Shell Scripting", "Docker & Kubernetes", "Monitoring (Prometheus, Grafana)", "Cloud, AWS, Azure", "Networking (TCP/IP, DNS, HTTP)", "System Design & Scalability", "Python"]
            ),
            (
                "Network & Systems Engineer", "technical", "Cloud, DevOps & Infrastructure", "fa-solid fa-network-wired",
                "Enterprise networking, routing/switching, DNS, load balancing, Linux administration, and uptime.",
                ["Networking (TCP/IP, DNS, HTTP)", "Linux & Shell Scripting", "Network Security & Firewalls", "Cloud, AWS, Azure", "Monitoring (Prometheus, Grafana)"]
            ),

            # Dept 4: Databases & Cybersecurity
            (
                "Database Developer", "technical", "Databases & Cybersecurity", "fa-solid fa-database",
                "Database schema normalization, query execution tuning, indexing strategies, and stored procedures.",
                ["SQL, MySQL, PostgreSQL", "Query Optimization & Indexing", "PL/SQL & Stored Procedures", "MongoDB", "Redis & Caching", "ETL & Data Warehousing"]
            ),
            (
                "SQL Developer", "technical", "Databases & Cybersecurity", "fa-solid fa-table",
                "Complex analytical SQL, window functions, query plan optimization, and relational data pipelines.",
                ["SQL, MySQL, PostgreSQL", "Query Optimization & Indexing", "PL/SQL & Stored Procedures", "ETL & Data Warehousing", "Excel, Power BI, Tableau"]
            ),
            (
                "Cybersecurity Analyst", "technical", "Databases & Cybersecurity", "fa-solid fa-shield-halved",
                "Threat hunting, SIEM monitoring, OWASP AppSec, vulnerability audits, and security incident response.",
                ["Network Security & Firewalls", "OWASP Top 10 & AppSec", "Vulnerability Assessment & Pentesting", "SIEM & Incident Response", "IAM, OAuth2 & Cryptography", "Linux & Shell Scripting", "Networking (TCP/IP, DNS, HTTP)"]
            ),

            # Dept 5: QA, Mobile & UI/UX
            (
                "QA Engineer", "technical", "QA, Mobile & UI/UX", "fa-solid fa-bug",
                "Manual and automated testing frameworks, Playwright/Selenium, API validation, and regression suites.",
                ["Manual Testing & Test Case Design", "Selenium, Playwright & Cypress", "PyTest, JUnit & Automated QA", "API Testing (Postman) & JMeter", "SQL, MySQL, PostgreSQL", "Git, GitHub, APIs"]
            ),
            (
                "Mobile Application Developer", "technical", "QA, Mobile & UI/UX", "fa-solid fa-mobile-screen",
                "Cross-platform and native iOS/Android mobile apps, offline caching, animations, and API sync.",
                ["Flutter & Dart", "React Native", "Android (Kotlin / Java)", "iOS (Swift / SwiftUI)", "REST & GraphQL APIs", "Git, GitHub, APIs", "UI/UX Research & Accessibility (a11y)"]
            ),
            (
                "UI/UX Designer", "technical", "QA, Mobile & UI/UX", "fa-solid fa-pen-ruler",
                "User research, wireframing, interactive Figma prototypes, design systems, and WCAG accessibility.",
                ["Figma, Wireframing & Prototyping", "UI/UX Research & Accessibility (a11y)", "HTML, CSS, JavaScript", "Tailwind CSS & UI Architecture", "Communication"]
            ),

            # --- NON-TECHNICAL DEPARTMENTS ---
            # Dept 6: Finance, Accounting & Banking
            (
                "Accountant", "non_technical", "Finance, Accounting & Banking", "fa-solid fa-book-bookmark",
                "Financial accounting, balance sheet finalization, GST/TDS compliance, ledgers, and audit readiness.",
                ["Tally and accounting", "GST fundamentals", "Income Tax, TDS & Compliance", "Balance Sheet & P&L Reconciliation", "Financial analysis", "Auditing & Risk Management", "Advanced Excel"]
            ),
            (
                "Tally Operator", "non_technical", "Finance, Accounting & Banking", "fa-solid fa-calculator",
                "Voucher entries, day-to-day ledger reconciliation, GST billing, inventory, and reports in Tally Prime.",
                ["Tally and accounting", "GST fundamentals", "Balance Sheet & P&L Reconciliation", "Advanced Excel", "High-Speed Data Entry & Verification"]
            ),
            (
                "Finance Executive", "non_technical", "Finance, Accounting & Banking", "fa-solid fa-coins",
                "Corporate cash flow forecasting, financial modeling, variance reporting, and treasury management.",
                ["Financial analysis", "Balance Sheet & P&L Reconciliation", "Auditing & Risk Management", "Advanced Excel", "Income Tax, TDS & Compliance", "Business analysis"]
            ),
            (
                "Banking Associate", "non_technical", "Finance, Accounting & Banking", "fa-solid fa-building-columns",
                "Retail & corporate banking operations, KYC/AML checks, credit/loan underwriting, and customer advisory.",
                ["Banking operations", "KYC, AML & Loan Underwriting", "Financial analysis", "Customer service", "Communication", "Sales"]
            ),

            # Dept 7: Office Admin & Data Operations
            (
                "Data Entry Operator", "non_technical", "Office Admin & Data Operations", "fa-solid fa-keyboard",
                "High-accuracy data capture, spreadsheet cleansing, document digitization, and quality checks.",
                ["High-Speed Data Entry & Verification", "Advanced Excel", "MS Office & Google Workspace", "MIS Reporting & Pivot Dashboards", "Communication"]
            ),
            (
                "Excel Operator", "non_technical", "Office Admin & Data Operations", "fa-solid fa-file-excel",
                "Advanced Excel formulas (XLOOKUP, INDEX/MATCH), pivot dashboards, macros, and data reconciliation.",
                ["Advanced Excel", "MIS Reporting & Pivot Dashboards", "High-Speed Data Entry & Verification", "MS Office & Google Workspace", "Business analysis"]
            ),
            (
                "MIS Executive", "non_technical", "Office Admin & Data Operations", "fa-solid fa-table-columns",
                "Automated daily/weekly management information dashboards, KPI trackers, and cross-team reporting.",
                ["MIS Reporting & Pivot Dashboards", "Advanced Excel", "Excel, Power BI, Tableau", "SQL, MySQL, PostgreSQL", "Communication"]
            ),
            (
                "Office Administrator", "non_technical", "Office Admin & Data Operations", "fa-solid fa-building-user",
                "Executive scheduling, vendor coordination, office operations, inventory, and administrative compliance.",
                ["Office Administration & Scheduling", "MS Office & Google Workspace", "Communication", "Stakeholder & Vendor Management", "Advanced Excel"]
            ),

            # Dept 8: Human Resources & Talent
            (
                "HR Executive", "non_technical", "Human Resources & Talent", "fa-solid fa-users",
                "End-to-end recruitment, employee onboarding, attendance/payroll operations, and HR policy compliance.",
                ["HR fundamentals", "Talent Acquisition & Sourcing", "Candidate Screening & Interviewing", "Employee Onboarding & Engagement", "Payroll & Statutory Compliance", "Conflict Resolution & Labor Policies", "Communication"]
            ),
            (
                "Technical Recruiter", "non_technical", "Human Resources & Talent", "fa-solid fa-user-check",
                "Sourcing engineering talent, Boolean search, candidate screening, offer negotiation, and ATS pipelines.",
                ["Talent Acquisition & Sourcing", "Candidate Screening & Interviewing", "HR fundamentals", "Communication", "Negotiation & Objection Handling"]
            ),

            # Dept 9: Sales, Marketing & Growth
            (
                "Digital Marketing Executive", "non_technical", "Sales, Marketing & Growth", "fa-solid fa-bullhorn",
                "SEO, Google Ads, paid social campaigns, funnel optimization, Google Analytics, and growth marketing.",
                ["Digital marketing", "SEO, SEM & Google Ads", "Social Media & Content Strategy", "Google Analytics & Conversion Funnels", "Communication"]
            ),
            (
                "Sales Executive", "non_technical", "Sales, Marketing & Growth", "fa-solid fa-handshake",
                "Consultative selling, lead qualification, objection handling, pipeline tracking in CRM, and closing.",
                ["Sales", "B2B & B2C Consultative Pitching", "Lead Generation & Cold Outreach", "Negotiation & Objection Handling", "CRM Management (Salesforce, HubSpot)", "Communication"]
            ),
            (
                "Business Development Executive", "non_technical", "Sales, Marketing & Growth", "fa-solid fa-chart-simple",
                "B2B partnerships, enterprise outreach, market research, commercial proposals, and account expansion.",
                ["B2B & B2C Consultative Pitching", "Lead Generation & Cold Outreach", "Sales", "Negotiation & Objection Handling", "Business analysis", "CRM Management (Salesforce, HubSpot)", "Communication"]
            ),

            # Dept 10: Management, Strategy & Operations
            (
                "Business Analyst", "non_technical", "Management, Strategy & Operations", "fa-solid fa-briefcase",
                "Stakeholder workshops, BRD/FRD documentation, process modeling, SQL/Excel analysis, and Agile specs.",
                ["Business analysis", "Requirement Gathering & BRD/FRD", "Agile, Scrum & Kanban", "Stakeholder & Vendor Management", "Advanced Excel", "SQL, MySQL, PostgreSQL", "Communication"]
            ),
            (
                "Product Manager", "mixed", "Management, Strategy & Operations", "fa-solid fa-compass",
                "Product vision, user research, prioritization frameworks, roadmapping, KPIs, and engineering alignment.",
                ["Product Management & Roadmapping", "Requirement Gathering & BRD/FRD", "Agile, Scrum & Kanban", "Business analysis", "Stakeholder & Vendor Management", "Google Analytics & Conversion Funnels", "Leadership & Team Collaboration"]
            ),
            (
                "Operations Executive", "non_technical", "Management, Strategy & Operations", "fa-solid fa-dolly",
                "Supply chain coordination, SLA tracking, logistics optimization, vendor workflows, and inventory control.",
                ["Operations & Process Optimization", "Supply Chain & Inventory Control", "Stakeholder & Vendor Management", "MIS Reporting & Pivot Dashboards", "Advanced Excel", "Problem Solving & Critical Thinking"]
            ),
            (
                "Project Coordinator / Scrum Master", "non_technical", "Management, Strategy & Operations", "fa-solid fa-list-check",
                "Sprint ceremonies, blocker removal, cross-functional timelines, risk logs, and stakeholder updates.",
                ["Agile, Scrum & Kanban", "Stakeholder & Vendor Management", "Leadership & Team Collaboration", "Communication", "Requirement Gathering & BRD/FRD"]
            ),

            # Dept 11: Customer Support & Education
            (
                "Customer Support Executive", "non_technical", "Customer Support & Education", "fa-solid fa-headset",
                "Omnichannel ticket resolution, empathetic communication, SLA adherence, and escalation handling.",
                ["Customer service", "Ticket Resolution & SLA Compliance", "Communication", "Conflict Resolution & Labor Policies", "CRM Management (Salesforce, HubSpot)"]
            ),
            (
                "Teacher", "non_technical", "Customer Support & Education", "fa-solid fa-chalkboard-user",
                "Curriculum delivery, classroom engagement, student evaluation, inclusive pedagogy, and communication.",
                ["Teaching and presentation", "Curriculum & Lesson Planning", "Communication", "Leadership & Team Collaboration", "Problem Solving & Critical Thinking"]
            ),
            (
                "Trainer", "non_technical", "Customer Support & Education", "fa-solid fa-person-chalkboard",
                "Corporate upskilling, interactive workshop facilitation, training needs analysis, and coaching.",
                ["Teaching and presentation", "Curriculum & Lesson Planning", "Communication", "Leadership & Team Collaboration", "HR fundamentals"]
            ),
        ]

        role_count = 0
        for name, cat, dept, icon, desc, mapped_skill_names in roles_catalog:
            role, created = JobRole.objects.get_or_create(
                name=name,
                defaults={
                    "slug": slugify(name),
                    "category": cat,
                    "department": dept,
                    "icon_class": icon,
                    "description": desc,
                    "is_active": True,
                }
            )
            if not created:
                role.category = cat
                role.department = dept
                role.icon_class = icon
                if not role.description:
                    role.description = desc
                role.is_active = True
                role.save()

            # Map all skills for this role
            skills_to_link = [skill_objs[s] for s in mapped_skill_names if s in skill_objs]
            if skills_to_link:
                role.skills.add(*skills_to_link)
            role_count += 1

        self.stdout.write(self.style.SUCCESS(
            f"[OK] Seeded {role_count} Job Roles across Tech & Non-Tech Departments and {len(skill_objs)} mapped Skills!"
        ))
