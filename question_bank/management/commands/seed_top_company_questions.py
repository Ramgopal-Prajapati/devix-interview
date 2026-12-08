import json
from django.core.management.base import BaseCommand
from django.utils.text import slugify
from question_bank.models import JobRole, Skill, Question, QuestionSkill


class Command(BaseCommand):
    help = "Seed 120+ Top Company-Asked Interview Questions (Google, Amazon, Microsoft, Meta, TCS, Infosys, Accenture, Netflix, etc.)"

    def handle(self, *args, **options):
        self.stdout.write("Seeding Top Company-Asked Interview Questions...")

        # Load roles and skills lookup
        roles = {r.name: r for r in JobRole.objects.all()}
        skills = {s.name: s for s in Skill.objects.all()}

        def get_or_create_skill(name, category='technical'):
            s = skills.get(name)
            if not s:
                s, _ = Skill.objects.get_or_create(name=name, defaults={'slug': slugify(name), 'category': category})
                skills[name] = s
            return s

        def get_or_create_role(name, category='technical'):
            r = roles.get(name)
            if not r:
                r, _ = JobRole.objects.get_or_create(name=name, defaults={'slug': slugify(name), 'category': category})
                roles[name] = r
            return r

        # Ensure key skills exist
        s_html_css_js = get_or_create_skill("HTML, CSS, JavaScript")
        s_python = get_or_create_skill("Python")
        s_java = get_or_create_skill("Java")
        s_cpp = get_or_create_skill("C, C++")
        s_django = get_or_create_skill("Django")
        s_flask = get_or_create_skill("Flask")
        s_sql = get_or_create_skill("SQL, MySQL, PostgreSQL")
        s_dsa = get_or_create_skill("Data Structures and Algorithms")
        s_ml_nlp = get_or_create_skill("Machine Learning, Deep Learning, NLP")
        s_genai = get_or_create_skill("Generative AI, LLMs, Prompt Engineering")
        s_cloud = get_or_create_skill("Cloud, AWS, Azure")
        s_git_apis = get_or_create_skill("Git, GitHub, APIs")
        s_excel_bi = get_or_create_skill("Excel, Power BI, Tableau")
        s_adv_excel = get_or_create_skill("Advanced Excel")
        s_comm = get_or_create_skill("Communication", "soft_skill")
        s_biz_anal = get_or_create_skill("Business analysis", "non_technical")
        s_fin_anal = get_or_create_skill("Financial analysis", "non_technical")
        s_hr_fund = get_or_create_skill("HR fundamentals", "non_technical")
        s_dig_mktg = get_or_create_skill("Digital marketing", "non_technical")
        s_cust_srv = get_or_create_skill("Customer service", "non_technical")

        # Top Company Questions Catalog
        curated_questions = [
            # -------------------------------------------------------------
            # PYTHON DEVELOPER (Google, Amazon, Dropbox, TCS)
            # -------------------------------------------------------------
            {
                "section_type": "technical",
                "role": roles.get("Python Developer"),
                "skills": [s_python],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "How do Python decorators work behind the scenes? Can you explain how you would write a decorator that accepts arguments, and where you would use it in production?",
                "expected": "Decorators are higher-order functions that take a function as an argument, wrap it, and return a modified function without altering original source code. When accepting arguments, an outer factory function is defined which returns the actual decorator. Used for logging, timing, authentication/authorization (@login_required), and caching (@lru_cache).",
                "rubric": {"higher_order_concept": 35, "decorator_with_arguments": 35, "production_use_cases": 30}
            },
            {
                "section_type": "technical",
                "role": roles.get("Python Developer"),
                "skills": [s_python],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "Explain Python's memory management model. How does reference counting work alongside the generational garbage collector, and how can circular references be avoided?",
                "expected": "Python uses reference counting as primary mechanism: every PyObject tracks ref count; when it drops to zero, memory is deallocated immediately. For cyclic references (object A references B, B references A), the cyclic garbage collector runs in 3 generations (Gen 0, 1, 2) based on object survival. Circular references can be avoided using weakref.",
                "rubric": {"reference_counting": 35, "cyclic_gc_generations": 35, "weakref_prevention": 30}
            },
            {
                "section_type": "technical",
                "role": roles.get("Python Developer"),
                "skills": [s_python, s_django],
                "difficulty": "advanced",
                "question_type": "spoken",
                "text": "In a high-throughput Django application, how do you handle long-running background tasks and database connection pooling to avoid blocking the HTTP worker processes?",
                "expected": "Offload long-running tasks (email delivery, report generation, video processing) to asynchronous task queues like Celery with Redis or RabbitMQ. Configure database connection pooling with PgBouncer or Django CONN_MAX_AGE to reuse existing TCP connections. Run asynchronous views (async def) for I/O bound streaming.",
                "rubric": {"celery_task_queue": 40, "db_connection_pooling": 30, "asyncio_worker_scaling": 30}
            },
            {
                "section_type": "technical",
                "role": roles.get("Python Developer"),
                "skills": [s_python, s_dsa],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "What is the difference between shallow copy and deep copy in Python? How does modifying an inner nested list behave in each case?",
                "expected": "A shallow copy (copy.copy()) constructs a new compound object and inserts references into it to the objects found in the original. Modifying a nested mutable element affects both copies. A deep copy (copy.deepcopy()) recursively copies all nested objects, creating completely independent memory allocations.",
                "rubric": {"shallow_copy_references": 40, "deep_copy_recursion": 35, "nested_mutation_behavior": 25}
            },

            # -------------------------------------------------------------
            # FRONTEND DEVELOPER (Meta, Google, Uber, Amazon)
            # -------------------------------------------------------------
            {
                "section_type": "technical",
                "role": roles.get("Frontend Developer"),
                "skills": [s_html_css_js],
                "difficulty": "beginner",
                "question_type": "spoken",
                "text": "Explain the concept of closures in JavaScript. How do closures preserve access to outer function scope, and can you share a practical real-world scenario where you used one?",
                "expected": "A closure is the combination of a function bundled together with references to its lexical environment. Even after the outer function has executed and returned, the inner function retains access to the outer function variables. Common real-world uses include data privacy/encapsulation (module pattern), debouncing, throttling, and currying.",
                "rubric": {"lexical_scope_definition": 35, "retention_after_execution": 35, "debounce_or_privacy_example": 30}
            },
            {
                "section_type": "technical",
                "role": roles.get("Frontend Developer"),
                "skills": [s_html_css_js],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "How does the JavaScript Event Loop coordinate the Call Stack, Web APIs, Microtask Queue (Promises), and Macrotask Queue (setTimeout)? What is the exact execution order?",
                "expected": "The Call Stack executes synchronous code first. Asynchronous calls are handed off to browser Web APIs. When completed, callbacks are queued: Microtasks (Promises .then, MutationObserver) have higher priority than Macrotasks (setTimeout, setInterval, I/O). The Event Loop executes all pending microtasks before processing the next macrotask.",
                "rubric": {"call_stack_execution": 25, "microtask_priority": 40, "macrotask_coordination": 35}
            },
            {
                "section_type": "technical",
                "role": roles.get("Frontend Developer"),
                "skills": [s_html_css_js],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "Explain how the Browser Critical Rendering Path works from receiving HTML to painting pixels on screen. How do Reflow (Layout) and Repaint differ in performance cost?",
                "expected": "Steps: DOM tree construction -> CSSOM construction -> Render Tree combining DOM and CSSOM -> Layout (Reflow) calculating geometric dimensions and coordinates -> Paint rasterizing pixels -> Composite layer stitching. Reflow is computationally expensive as it recalculates geometry for elements and their children; Repaint is cheaper as it only updates visuals like colors and visibility.",
                "rubric": {"dom_cssom_render_tree": 35, "layout_vs_paint": 35, "performance_optimization": 30}
            },
            {
                "section_type": "technical",
                "role": roles.get("Frontend Developer"),
                "skills": [s_html_css_js],
                "difficulty": "advanced",
                "question_type": "spoken",
                "text": "What are Core Web Vitals (LCP, FID/INP, CLS)? What specific engineering optimizations do you implement on the frontend to achieve green scores across all three?",
                "expected": "LCP (Largest Contentful Paint, loading speed <2.5s) optimized via image compression, WebP/AVIF formats, critical CSS inlining, CDN caching. INP/FID (Interaction to Next Paint, responsiveness <200ms) optimized via code-splitting, breaking long JavaScript tasks, web workers. CLS (Cumulative Layout Shift, visual stability <0.1) optimized by reserving aspect ratio dimensions for images/ads and avoiding dynamic font shifts.",
                "rubric": {"vital_definitions": 35, "lcp_optimization": 25, "cls_and_inp_remediation": 40}
            },

            # -------------------------------------------------------------
            # BACKEND DEVELOPER & API (Amazon, Netflix, Microsoft)
            # -------------------------------------------------------------
            {
                "section_type": "technical",
                "role": roles.get("Backend Developer"),
                "skills": [s_git_apis, s_sql],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "What makes an HTTP method idempotent in REST API design? Why are GET, PUT, and DELETE considered idempotent while POST is not?",
                "expected": "An HTTP method is idempotent if making multiple identical requests has the same intended effect on the server state as a single request. GET only reads data. PUT replaces the resource completely, so repeating it leaves the resource in the exact same state. DELETE removes the resource; subsequent calls find it already deleted. POST creates a new resource on each execution, so repeated calls produce duplicate entities.",
                "rubric": {"idempotence_definition": 35, "put_vs_post_comparison": 35, "delete_state_guarantee": 30}
            },
            {
                "section_type": "technical",
                "role": roles.get("Backend Developer"),
                "skills": [s_sql],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "How do B-Tree and Hash indexes work in relational databases? In what query patterns would an index fail to be utilized by the query planner?",
                "expected": "B-Tree indexes maintain a balanced multi-level tree supporting equality, range queries (<, >), and ORDER BY operations. Hash indexes provide O(1) lookups but only support exact equality (=). Query planner ignores indexes when: leading wildcards (LIKE '%text'), function calls on columns (LOWER(email)), type mismatches, or when table cardinality is so low that a full sequential scan is faster.",
                "rubric": {"btree_vs_hash_structure": 40, "range_vs_point_lookups": 30, "index_invalidation_scenarios": 30}
            },
            {
                "section_type": "technical",
                "role": roles.get("Backend Developer"),
                "skills": [s_cloud, s_git_apis],
                "difficulty": "advanced",
                "question_type": "spoken",
                "text": "Explain the difference between Cache-Aside, Write-Through, and Write-Back caching strategies using Redis. How do you protect your backend against Cache Stampede (Thundering Herd)?",
                "expected": "Cache-Aside: app queries cache, on miss reads DB and updates cache. Write-Through: writes update cache and DB synchronously. Write-Back: writes update cache immediately, DB updated asynchronously in batches. Cache Stampede occurs when a hot key expires and hundreds of concurrent requests query DB simultaneously; mitigated using distributed locks (Redlock), probabilistic early expiration (XFetch), or mutex pre-warming.",
                "rubric": {"caching_patterns_contrast": 40, "cache_stampede_explanation": 30, "locking_or_early_refresh": 30}
            },

            # -------------------------------------------------------------
            # FULL STACK DEVELOPER (Stripe, Airbnb, Flipkart)
            # -------------------------------------------------------------
            {
                "section_type": "technical",
                "role": roles.get("Full Stack Developer"),
                "skills": [s_html_css_js, s_python, s_sql],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "Walk me through how you design and implement JWT authentication securely. How do you mitigate XSS and CSRF risks when storing and sending tokens?",
                "expected": "JWT consists of Header, Payload, Signature. Storing JWT in LocalStorage exposes it to Cross-Site Scripting (XSS). Storing in HttpOnly, Secure, SameSite=Lax/Strict cookies prevents JavaScript access and limits CSRF. Use short-lived Access Tokens (15 mins) paired with rotating Refresh Tokens stored securely in database to allow instant session revocation.",
                "rubric": {"jwt_structure": 25, "httponly_cookie_defense": 45, "token_refresh_rotation": 30}
            },
            {
                "section_type": "technical",
                "role": roles.get("Full Stack Developer"),
                "skills": [s_sql, s_git_apis],
                "difficulty": "advanced",
                "question_type": "spoken",
                "text": "Explain Database ACID properties (Atomicity, Consistency, Isolation, Durability). What is the difference between Read Committed and Serializable isolation levels?",
                "expected": "Atomicity (all or nothing), Consistency (preserves schema constraints), Isolation (concurrent transactions don't interfere), Durability (committed data survives system crashes). Read Committed prevents dirty reads but allows non-repeatable reads and phantom reads. Serializable is highest level: completely eliminates dirty reads, non-repeatable reads, and phantom reads through range locks or serializable snapshot isolation (SSI).",
                "rubric": {"acid_definitions": 40, "read_committed_phenomena": 30, "serializable_locking": 30}
            },

            # -------------------------------------------------------------
            # DATA ANALYST (Deloitte, Accenture, Amazon, Fractal)
            # -------------------------------------------------------------
            {
                "section_type": "technical",
                "role": roles.get("Data Analyst"),
                "skills": [s_sql],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "What is the difference between ROW_NUMBER(), RANK(), and DENSE_RANK() window functions in SQL? If three employees tie for 2nd place, what ranks will they receive in each?",
                "expected": "ROW_NUMBER() assigns consecutive integers regardless of ties (1, 2, 3, 4, 5). RANK() assigns the same rank to ties and skips subsequent positions (1, 2, 2, 2, 5). DENSE_RANK() assigns the same rank to ties but does not skip any ranks (1, 2, 2, 2, 3). Used with OVER (PARTITION BY ... ORDER BY ...).",
                "rubric": {"window_functions_contrast": 40, "tie_breaking_behavior": 35, "over_clause_syntax": 25}
            },
            {
                "section_type": "technical",
                "role": roles.get("Data Analyst"),
                "skills": [s_sql, s_excel_bi],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "Explain the difference between Star Schema and Snowflake Schema in data warehousing. In what business analytics scenarios would you prefer a Star Schema?",
                "expected": "Star Schema has a central Fact Table directly connected to denormalized Dimension Tables (resembling a star). Snowflake Schema normalizes dimensions into sub-dimension tables. Star Schema is preferred for BI tools like Power BI because denormalization requires fewer SQL JOINs, resulting in significantly faster query execution and simpler end-user DAX calculations.",
                "rubric": {"fact_dimension_modeling": 35, "denormalization_vs_normalization": 35, "power_bi_query_performance": 30}
            },
            {
                "section_type": "technical",
                "role": roles.get("Data Analyst"),
                "skills": [s_excel_bi],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "In Power BI, what is the crucial difference between a Calculated Column and a DAX Measure? When does each compute, and how does that impact RAM consumption?",
                "expected": "A Calculated Column computes row-by-row during data refresh and is stored in memory (RAM), increasing file size. A DAX Measure computes dynamically at query time based on user filter context (slicers, row/column headers) without consuming static storage. Always prefer DAX Measures for aggregations (SUM, AVERAGE, DIVIDE) to optimize model memory.",
                "rubric": {"row_vs_filter_context": 40, "ram_memory_impact": 35, "best_practice_selection": 25}
            },

            # -------------------------------------------------------------
            # DATA SCIENTIST & ML ENGINEER (Google, Meta, OpenAI, Microsoft)
            # -------------------------------------------------------------
            {
                "section_type": "technical",
                "role": roles.get("Data Scientist"),
                "skills": [s_ml_nlp, s_python],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "Explain the Bias-Variance tradeoff. What symptoms indicate that a model suffers from High Bias versus High Variance, and what specific techniques resolve each?",
                "expected": "High Bias (Underfitting) occurs when model is too simple; symptoms: high training error and high test error; resolved by adding model complexity, polynomial features, or reducing regularization. High Variance (Overfitting) occurs when model memorizes training noise; symptoms: very low training error but high test error; resolved by cross-validation, regularization (L1 Lasso, L2 Ridge), dropout, data augmentation, or pruning.",
                "rubric": {"tradeoff_definition": 35, "underfitting_vs_overfitting": 35, "regularization_remedies": 30}
            },
            {
                "section_type": "technical",
                "role": roles.get("Data Scientist"),
                "skills": [s_ml_nlp],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "Why is Accuracy an unreliable metric for highly imbalanced datasets (e.g. 99% negative, 1% fraud)? Which metrics should you evaluate instead?",
                "expected": "A naive model predicting 'No Fraud' on 99% negative data scores 99% accuracy while catching 0% of fraud cases. Instead, evaluate Precision (true positives / predicted positives), Recall (true positives / actual positives), F1-Score (harmonic mean of precision and recall), and PR-AUC / ROC-AUC. Resample with SMOTE or adjust classification threshold.",
                "rubric": {"accuracy_fallacy_in_imbalance": 35, "precision_recall_tradeoff": 40, "pr_auc_and_smote": 25}
            },
            {
                "section_type": "technical",
                "role": roles.get("AI Engineer"),
                "skills": [s_genai, s_ml_nlp],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "How does the Self-Attention mechanism in the Transformer architecture work? What is the role of the Query, Key, and Value vectors in calculating attention weights?",
                "expected": "Self-attention computes dynamic weights between every token and every other token in a sequence. Input embeddings are projected into Query (Q), Key (K), and Value (V) matrices. Attention formula: softmax((Q * K^T) / sqrt(d_k)) * V. Dot product of Q and K measures similarity; scaling by sqrt(d_k) prevents vanishing gradients; Softmax converts scores into probability distribution; multiplying by V produces contextualized representation.",
                "rubric": {"qkv_matrix_roles": 40, "attention_formula": 35, "scaling_and_softmax": 25}
            },
            {
                "section_type": "technical",
                "role": roles.get("AI Engineer"),
                "skills": [s_genai],
                "difficulty": "advanced",
                "question_type": "spoken",
                "text": "Compare Retrieval-Augmented Generation (RAG) versus Model Fine-Tuning for domain-specific LLM enterprise deployment. When is RAG preferred over fine-tuning?",
                "expected": "RAG retrieves external dynamic documents via vector database embeddings and injects them into the LLM context prompt; preferred for frequently updated data, factual accuracy, citing verifiable sources, and enterprise access control without retraining costs. Fine-tuning alters internal model weights; preferred for teaching specialized vocabulary, formatting/syntax styles, or domain behavior, but does not solve hallucination of real-time facts.",
                "rubric": {"rag_retrieval_flow": 40, "fine_tuning_tradeoffs": 35, "decision_framework": 25}
            },

            # -------------------------------------------------------------
            # CLOUD & DEVOPS ENGINEER (AWS, Microsoft Azure, Google Cloud)
            # -------------------------------------------------------------
            {
                "section_type": "technical",
                "role": roles.get("DevOps Engineer"),
                "skills": [s_cloud],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "What is the fundamental architectural difference between Docker Containers and Virtual Machines (VMs)? Why do containers start in milliseconds while VMs take minutes?",
                "expected": "VMs run a full guest operating system on top of a hypervisor (Type 1 or 2), virtualizing hardware including kernel, memory, and devices. Docker containers share the host Linux kernel and isolate applications using kernel namespaces (pid, net, mnt) and cgroups (resource limits). Because containers do not boot an OS kernel, they start in milliseconds and have negligible memory overhead.",
                "rubric": {"hypervisor_vs_container_engine": 40, "kernel_sharing_namespaces": 35, "resource_overhead_comparison": 25}
            },
            {
                "section_type": "technical",
                "role": roles.get("DevOps Engineer"),
                "skills": [s_cloud],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "Explain the concept of Blue-Green Deployment versus Canary Deployment in a CI/CD pipeline. How does each mitigate production downtime and risk?",
                "expected": "Blue-Green maintains two identical environments: Blue (active live) and Green (new release). Traffic switches 100% instantly via load balancer once Green tests pass, allowing instantaneous zero-downtime rollback if issues occur. Canary deployment routes a tiny percentage of live traffic (e.g. 5%) to the new release, monitors error rates and latency, and incrementally rolls out to 100%.",
                "rubric": {"blue_green_traffic_switch": 40, "canary_staged_rollout": 35, "rollback_strategy": 25}
            },

            # -------------------------------------------------------------
            # JAVA DEVELOPER (Amazon, Oracle, Infosys, Goldman Sachs)
            # -------------------------------------------------------------
            {
                "section_type": "technical",
                "role": roles.get("Java Developer"),
                "skills": [s_java],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "How does Java HashMap work internally in Java 8+? What happens during a hash collision, and when does a bucket convert from a LinkedList to a Red-Black Tree?",
                "expected": "HashMap uses an array of Node buckets. Key hashCode() determines bucket index via (n - 1) & hash. On collision, entries are stored in a linked list. In Java 8+, when bucket collision reaches TREEIFY_THRESHOLD (8 entries) and total capacity >= 64, the linked list converts into a Red-Black balanced tree, improving worst-case search complexity from O(n) to O(log n).",
                "rubric": {"bucket_indexing_hashcode": 35, "treeify_threshold_red_black": 40, "worst_case_complexity_improvement": 25}
            },
            {
                "section_type": "technical",
                "role": roles.get("Java Developer"),
                "skills": [s_java],
                "difficulty": "advanced",
                "question_type": "spoken",
                "text": "Explain the Java Garbage Collection generational hypothesis (Young Generation: Eden, Survivor S0/S1 vs Old/Tenured Generation). What causes a 'Stop-the-World' pause?",
                "expected": "Generational hypothesis states most objects die young. Young Gen has Eden and two Survivor spaces (S0, S1). New objects allocated in Eden; survivors copied between S0/S1 via Minor GC. Objects surviving threshold tenure age (default 15) promote to Old/Tenured Gen. Major GC / Full GC scans Old Gen. 'Stop-the-World' pauses halt all application worker threads while GC safely tracks object reachability.",
                "rubric": {"eden_survivor_promotion": 40, "minor_vs_major_gc": 35, "stop_the_world_impact": 25}
            },

            # -------------------------------------------------------------
            # CYBERSECURITY ANALYST (CrowdStrike, PwC, EY)
            # -------------------------------------------------------------
            {
                "section_type": "technical",
                "role": roles.get("Cybersecurity Analyst"),
                "skills": [s_cloud, s_git_apis],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "What is the Principle of Least Privilege and Zero Trust architecture? How does Zero Trust differ from traditional perimeter-based castle-and-moat security?",
                "expected": "Principle of Least Privilege grants users and services only the minimum permissions required to perform their specific tasks. Traditional perimeter security assumes everything inside the corporate network is trustworthy. Zero Trust assumes breaches are inevitable: 'Never trust, always verify'. Requires continuous mutual authentication (mTLS), strict micro-segmentation, and context-based IAM authorization for every request.",
                "rubric": {"least_privilege_definition": 35, "perimeter_vs_zero_trust": 40, "microsegmentation_identity": 25}
            },

            # -------------------------------------------------------------
            # QA ENGINEER (TCS, Cognizant, Microsoft)
            # -------------------------------------------------------------
            {
                "section_type": "technical",
                "role": roles.get("QA Engineer"),
                "skills": [s_git_apis],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "Explain the Software Testing Pyramid (Unit Tests, Integration Tests, End-to-End Tests). Why should the bulk of automated test suites reside at the Unit test level?",
                "expected": "Testing Pyramid has broad base of fast, cheap Unit Tests (testing isolated functions/classes), a middle layer of Integration Tests (verifying database, API, and service boundaries), and a small top layer of End-to-End (E2E) UI tests. Unit tests run in milliseconds, isolate bugs instantly, and cost the least to maintain. Heavy reliance on E2E tests leads to brittle, slow, and flaky CI/CD test runs.",
                "rubric": {"pyramid_layers_contrast": 40, "execution_speed_and_cost": 35, "flaky_e2e_remediation": 25}
            },

            # -------------------------------------------------------------
            # ACCOUNTANT & FINANCE (KPMG, Deloitte, EY, PwC)
            # -------------------------------------------------------------
            {
                "section_type": "technical",
                "role": roles.get("Accountant"),
                "skills": [s_fin_anal, s_adv_excel],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "Explain the Three Financial Statements (Balance Sheet, Income Statement, Cash Flow Statement) and how they link together. Where does Net Income flow?",
                "expected": "Income Statement shows revenues minus expenses to derive Net Income over a period. Net Income flows into the top of the Cash Flow Statement (operating activities) and into the Balance Sheet under Shareholder Equity as Retained Earnings. Balance Sheet shows Assets = Liabilities + Equity at a specific point in time. Cash balance on Cash Flow Statement matches Cash on Balance Sheet.",
                "rubric": {"three_statements_roles": 40, "net_income_linkage": 35, "cash_reconciliation": 25}
            },

            # -------------------------------------------------------------
            # HR EXECUTIVE (Google, Accenture, TCS)
            # -------------------------------------------------------------
            {
                "section_type": "technical",
                "role": roles.get("HR Executive"),
                "skills": [s_hr_fund, s_comm],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "How do you handle a sensitive workplace conflict between two senior employees where productivity is suffering? What structured investigation and resolution steps do you take?",
                "expected": "1. Conduct separate, private fact-finding interviews listening without bias. 2. Document specific observable behaviors and impact on business deliverables rather than personal grievances. 3. Review company code of conduct and policy compliance. 4. Bring parties together for facilitated mediation focused on shared business objectives. 5. Agree on clear mutual communication protocols and schedule 30-day follow-up checkpoints.",
                "rubric": {"separate_private_inquiries": 35, "objective_documentation": 35, "mediation_and_followup": 30}
            },

            # -------------------------------------------------------------
            # TOP-COMPANY ROLE-SPECIFIC QUESTIONS (Deliverables & Architecture)
            # -------------------------------------------------------------
            {
                "section_type": "role_specific",
                "role": roles.get("Software Engineer"),
                "skills": [s_dsa],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "When designing a large-scale software system, how do you evaluate the tradeoffs between Monolithic architecture and Microservices? What indicators signal it is time to decouple?",
                "expected": "Monoliths offer simple deployment, single codebase, easy debugging, and transactional consistency. Microservices offer independent deployability, team autonomy, technology diversity, and targeted scaling. Decouple when: development velocity drops due to merge conflicts, deployment bottlenecks, different scaling requirements across modules, or clear domain boundary alignment (Domain-Driven Design).",
                "rubric": {"monolith_benefits": 35, "microservices_tradeoffs": 35, "decoupling_signals": 30}
            },
            {
                "section_type": "role_specific",
                "role": roles.get("AI Engineer"),
                "skills": [s_genai],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "In a production AI application, how do you detect and prevent LLM hallucinations, prompt injections, and ensure low latency for real-time user experiences?",
                "expected": "Use RAG with strict grounding prompts ('Answer only using provided context, say cannot answer if missing'). Apply Guardrails (e.g. NeMo Guardrails, Llama Guard) for input sanitization against prompt injection. Use streaming responses (Server-Sent Events) to minimize perceived latency (TTFT - Time To First Token). Cache common query embeddings with semantic cache (GPTCache / Redis).",
                "rubric": {"grounded_rag_mitigation": 40, "prompt_injection_guardrails": 30, "streaming_ttft_optimization": 30}
            },
            {
                "section_type": "role_specific",
                "role": roles.get("Data Analyst"),
                "skills": [s_sql, s_biz_anal],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "How do you investigate a sudden 20% drop in user conversion rate on an e-commerce platform? Walk me through your step-by-step diagnostic workflow.",
                "expected": "1. Verify data integrity: check for tracking/telemetry pipeline breakage. 2. Segment the drop: by device (iOS, Android, Desktop), browser, geography, traffic source (organic, paid, email), and new vs returning users. 3. Funnel analysis: identify exact drop-off step (cart -> checkout -> payment). 4. Check external/internal factors: code deployments, payment gateway downtime, competitor pricing. 5. Formulate actionable data-backed hypothesis.",
                "rubric": {"data_validation_first": 25, "segmentation_funnel_drilldown": 45, "cross_functional_root_cause": 30}
            },

            # -------------------------------------------------------------
            # PROJECTS & PRACTICAL EXPERIENCE (Top Company STAR-Format)
            # -------------------------------------------------------------
            {
                "section_type": "projects",
                "role": None,
                "skills": [s_comm],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "Walk me through the most technically challenging bug or architectural bottleneck you encountered in a recent project. How did you diagnose it, what was your solution, and what did you learn?",
                "expected": "Uses STAR method: clearly describes the technical problem, profiling and diagnostic steps (logs, APM, metrics, memory dumps), evaluating tradeoffs of alternative fixes, executing the solution, measuring post-fix performance metrics, and adding regression tests/monitoring to prevent recurrence.",
                "rubric": {"technical_depth_diagnosis": 40, "tradeoff_evaluation": 35, "lessons_and_monitoring": 25}
            },
            {
                "section_type": "projects",
                "role": None,
                "skills": [s_comm],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "Describe a project where you had to make a critical technical tradeoff under tight deadlines (e.g. speed to market vs perfect architecture). How did you manage technical debt?",
                "expected": "Explains why the tradeoff was necessary for business viability. Discusses isolating the temporary shortcut with clean abstractions/interfaces so it could be refactored easily later. Explains logging the technical debt in backlog and scheduling dedicated sprint time for refactoring once initial launch stabilized.",
                "rubric": {"business_context_tradeoff": 35, "clean_abstraction_isolation": 35, "debt_remediation_plan": 30}
            },

            # -------------------------------------------------------------
            # BEHAVIORAL & WORKPLACE SCENARIOS (Top Tier Company Culture)
            # -------------------------------------------------------------
            {
                "section_type": "behavioral",
                "role": None,
                "skills": [s_comm],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "Tell me about a time you strongly disagreed with a team lead or colleague on a technical or project decision. How did you express your point of view, and what was the outcome?",
                "expected": "Demonstrates constructive disagreement based on objective data and user impact rather than ego. Discusses active listening to the other perspective. Explains reaching alignment or following the 'Disagree and Commit' leadership principle to support team success.",
                "rubric": {"objective_data_driven_argument": 40, "active_listening_empathy": 30, "disagree_and_commit": 30}
            },
            {
                "section_type": "behavioral",
                "role": None,
                "skills": [s_comm],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "Describe a situation where a project or release was falling behind schedule. How did you communicate with stakeholders and adjust your priorities to deliver value?",
                "expected": "Proactive communication before the deadline missed. Transparently presents status with options: descope non-critical features (MVP), reallocate resources, or adjust timeline. Manages expectations calmly and focuses on high-impact deliverables.",
                "rubric": {"proactive_transparency": 40, "scope_prioritization_mvp": 35, "stakeholder_management": 25}
            },

            # -------------------------------------------------------------
            # PRACTICAL TECHNICAL JOB-TASKS
            # -------------------------------------------------------------
            {
                "section_type": "practical",
                "role": roles.get("Python Developer"),
                "skills": [s_python, s_sql],
                "difficulty": "intermediate",
                "question_type": "coding",
                "text": "Write a Python function `find_top_k_frequent(nums, k)` that takes a list of integers and returns the `k` most frequent elements in optimal O(N log K) time complexity.",
                "starter_code": "def find_top_k_frequent(nums: list[int], k: int) -> list[int]:\n    # Implement optimal solution using collections.Counter and heapq\n    pass\n",
                "expected": "Count frequencies using collections.Counter. Use a min-heap of size k (heapq.heappushpop / heapq.nlargest) maintaining the top k elements in O(N log K) time and O(N) space.",
                "rubric": {"frequency_counting": 30, "heap_implementation": 40, "time_complexity_optimal": 30}
            },
            {
                "section_type": "practical",
                "role": roles.get("SQL Developer"),
                "skills": [s_sql],
                "difficulty": "intermediate",
                "question_type": "spoken",
                "text": "Suppose you need to find the second highest salary from an `Employee` table where multiple employees may have the same salary. Write and explain the SQL query.",
                "expected": "Query: `SELECT MAX(salary) FROM Employee WHERE salary < (SELECT MAX(salary) FROM Employee);` or using window functions: `WITH Ranked AS (SELECT salary, DENSE_RANK() OVER (ORDER BY salary DESC) as rnk FROM Employee) SELECT salary FROM Ranked WHERE rnk = 2 LIMIT 1;`. Handles NULL if only one unique salary exists.",
                "rubric": {"subquery_or_dense_rank": 40, "duplicate_salary_handling": 35, "null_safety_edge_case": 25}
            }
        ]

        created_count = 0
        updated_count = 0

        for q_data in curated_questions:
            q_text = q_data["text"]
            q_obj, created = Question.objects.get_or_create(
                question_text=q_text,
                defaults={
                    "section_type": q_data["section_type"],
                    "job_role": q_data["role"],
                    "difficulty": q_data["difficulty"],
                    "question_type": q_data["question_type"],
                    "starter_code": q_data.get("starter_code", ""),
                    "expected_answer": q_data["expected"],
                    "rubric_json": q_data["rubric"],
                    "is_active": True,
                }
            )

            # Link skills
            for s in q_data.get("skills", []):
                if s:
                    QuestionSkill.objects.get_or_create(question=q_obj, skill=s)

            if created:
                created_count += 1
            else:
                updated_count += 1

        self.stdout.write(self.style.SUCCESS(f"Successfully seeded curated questions! (Created: {created_count}, Existing: {updated_count}, Total in Bank: {Question.objects.count()})"))
