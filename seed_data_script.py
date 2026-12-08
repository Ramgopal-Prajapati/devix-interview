import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'devix_project.settings')
django.setup()

from question_bank.models import JobRole
from interviews.models import DemoInterview
from quizzes.models import QuizCategory, Quiz, QuizQuestion, QuizChoice


def seed_demo_interviews():
    print("--- Seeding Demo Interviews ---")
    demos_data = [
        {
            "title": "Google Coding & Algorithm Technical Mock Interview",
            "youtube_url": "https://www.youtube.com/watch?v=rw4s4M3hFfs",
            "role_slug": "software-engineer",
            "role_name": "Software Engineer / Backend Lead",
            "difficulty": "Intermediate",
            "duration_minutes": 45,
            "interviewer_name": "Clément Mihailescu (Ex-Google / AlgoExpert)",
            "candidate_level": "L4 / L5 Software Engineer",
            "company_context": "Google / FAANG Technical Round",
            "description": "Real-time mock coding interview covering data structures, algorithmic problem solving, time and space complexity analysis, and edge case verification.",
            "key_takeaways": [
                "Clarify requirements and edge cases before jumping into code",
                "Communicate algorithmic logic out loud before typing implementation",
                "State Big-O time and memory complexities precisely",
                "Dry-run with sample inputs to catch off-by-one errors"
            ],
            "sample_questions": [
                "Given a graph of dependencies, find an order to compile all modules.",
                "What is the worst-case time complexity of Depth-First Search vs Breadth-First Search?",
                "How do you detect cycles in a directed graph?"
            ],
            "is_featured": True,
            "views_count": 3240
        },
        {
            "title": "Official Google Career Engineering Interview Demonstration",
            "youtube_url": "https://www.youtube.com/watch?v=XKu_SEDAykw",
            "role_slug": "software-engineer",
            "role_name": "Full Stack / Systems Engineer",
            "difficulty": "Intermediate",
            "duration_minutes": 25,
            "interviewer_name": "Google Staff Engineering Panel",
            "candidate_level": "Mid-to-Senior Engineer",
            "company_context": "Google Official Recruiting",
            "description": "Official video demonstration by Google showing what interviewers look for: thought clarity, problem decomposition, collaborative problem solving, and technical reasoning.",
            "key_takeaways": [
                "Structure your approach from naive solution to optimal solution",
                "Ask intelligent clarifying questions about scale and edge constraints",
                "Collaborate actively with the interviewer as a teammate",
                "Keep your code clean, modular, and idiomatic"
            ],
            "sample_questions": [
                "How would you design a function to find duplicate files across millions of files efficiently?",
                "What hashing algorithms minimize collisions in distributed file storage?"
            ],
            "is_featured": True,
            "views_count": 4890
        },
        {
            "title": "Meta (Facebook) Onsite Software Engineer Full Mock Interview",
            "youtube_url": "https://www.youtube.com/watch?v=DhyMliwS5HA",
            "role_slug": "frontend-developer",
            "role_name": "Senior Software Engineer (Frontend / Full Stack)",
            "difficulty": "Advanced",
            "duration_minutes": 38,
            "interviewer_name": "Meta Senior Staff Engineer",
            "candidate_level": "Senior Engineer (E5 / E6)",
            "company_context": "Meta Technical Onsite Loop",
            "description": "Full Meta onsite technical mock interview session. Covers coding speed, algorithmic optimization under tight time pressure, and clean modular code writing.",
            "key_takeaways": [
                "Pace yourself to solve 2 questions within 45 minutes",
                "Use standard data structures (hash maps, heaps) to achieve O(1) or O(log N) lookups",
                "Validate null inputs and large integer bounds",
                "Write clean unit tests or input traces on the whiteboard"
            ],
            "sample_questions": [
                "Implement an LRU Cache with O(1) get and put operations.",
                "How would you make your cache thread-safe in a multi-threaded web server?"
            ],
            "is_featured": False,
            "views_count": 2180
        },
        {
            "title": "Meta Product & Architecture Interview: Metric Analysis & Tradeoffs",
            "youtube_url": "https://www.youtube.com/watch?v=YgIIFAmzNbA",
            "role_slug": "backend-developer",
            "role_name": "Product Engineer / Technical Lead",
            "difficulty": "Intermediate",
            "duration_minutes": 30,
            "interviewer_name": "Stephen Cognetta (Ex-Google / Aced)",
            "candidate_level": "Tech Lead & Product Engineer",
            "company_context": "Meta Product Track",
            "description": "Watch a comprehensive technical and product analytics interview. The candidate investigates a sudden drop in user metrics and defines architectural root-cause debugging steps.",
            "key_takeaways": [
                "Isolate internal vs external metric drivers (app release bugs, network outages, seasonality)",
                "Segment data by geography, OS version, and client app build",
                "Define clear telemetry metrics and observability dashboards"
            ],
            "sample_questions": [
                "Instagram Stories viewership dropped by 12% week-over-week. How do you diagnose the cause?",
                "How would you design an A/B test pipeline to measure engagement without skewing control groups?"
            ],
            "is_featured": False,
            "views_count": 1950
        },
        {
            "title": "Core Algorithms & Data Structures for Coding Interviews",
            "youtube_url": "https://www.youtube.com/watch?v=r1MXwyiGi_U",
            "role_slug": "software-engineer",
            "role_name": "Software Engineer / Algorithms",
            "difficulty": "Beginner",
            "duration_minutes": 20,
            "interviewer_name": "NeetCode / Senior Staff Reviewer",
            "candidate_level": "Fresher to Mid-Level",
            "company_context": "Top Tech Coding Screen",
            "description": "Comprehensive masterclass on the top 10 fundamental algorithmic patterns tested in software engineering interviews: two pointers, sliding window, binary search, and dynamic programming.",
            "key_takeaways": [
                "Identify algorithmic patterns within the first 2 minutes of reading the problem",
                "Use Two-Pointer technique on sorted arrays to reduce O(N^2) to O(N)",
                "Apply Sliding Window for substring and subarray optimization"
            ],
            "sample_questions": [
                "Find the maximum sum subarray of size K using sliding window.",
                "Explain how Binary Search works on a rotated sorted array."
            ],
            "is_featured": False,
            "views_count": 3820
        }
    ]

    for item in demos_data:
        role = JobRole.objects.filter(slug=item.pop("role_slug")).first()
        title = item["title"]
        demo, created = DemoInterview.objects.update_or_create(
            title=title,
            defaults={
                **item,
                "role": role,
            }
        )
        status = "Created" if created else "Updated"
        print(f"  [{status}] Demo Interview: {demo.title} (ID: {demo.id})")


def seed_quizzes():
    print("\n--- Seeding Quizzes & Knowledge Checks ---")

    categories_data = [
        {
            "name": "Python & Backend Systems",
            "slug": "python-backend",
            "description": "Core Python internals, memory model, concurrency (asyncio/threads), and Django ORM architectural patterns.",
            "icon_class": "fa-brands fa-python",
            "color_hex": "#38bdf8",
            "order": 1,
            "quizzes": [
                {
                    "title": "Python Internals & Concurrency Essentials",
                    "description": "Test your mastery of Python's GIL, memory management, generator semantics, and asynchronous event loops.",
                    "difficulty": "Intermediate",
                    "time_limit_minutes": 10,
                    "passing_percentage": 70,
                    "questions": [
                        {
                            "question_text": "Under CPython, what is the primary consequence of the Global Interpreter Lock (GIL)?",
                            "code_snippet": "",
                            "explanation": "CPython's GIL prevents multiple native threads from executing Python bytecodes simultaneously. Consequently, CPU-bound multi-threaded programs do not achieve true multi-core parallelism and may even execute slower due to context switching overhead. For CPU-bound tasks, multiprocessing or C-extensions are recommended.",
                            "choices": [
                                ("It prevents multi-threaded CPU-bound programs from achieving parallel speedup across multiple CPU cores.", True),
                                ("It prevents I/O-bound operations like file reads and network calls from running concurrently.", False),
                                ("It automatically makes all Python data structures thread-safe without requiring locks or mutexes.", False),
                                ("It compiles Python bytecode into machine code at runtime like a JIT compiler.", False),
                            ]
                        },
                        {
                            "question_text": "What will be the output of executing the following Python snippet?",
                            "code_snippet": "def generate_multiples():\n    for i in range(3):\n        yield i * 2\n\ngen = generate_multiples()\nprint(list(gen))\nprint(list(gen))",
                            "explanation": "Generators in Python produce values lazily on-the-fly and maintain their execution state. Once a generator has yielded all its values, calling list() on it a second time results in an empty list `[]` because the generator has been exhausted.",
                            "choices": [
                                ("[0, 2, 4] followed by []", True),
                                ("[0, 2, 4] followed by [0, 2, 4]", False),
                                ("[0, 2, 4] followed by a StopIteration Exception", False),
                                ("A TypeError: 'generator' object cannot be converted to list", False),
                            ]
                        },
                        {
                            "question_text": "In Django ORM, how does `select_related` differ fundamentally from `prefetch_related`?",
                            "code_snippet": "# Query A: Book.objects.select_related('author')\n# Query B: Author.objects.prefetch_related('books')",
                            "explanation": "`select_related` works by creating a single SQL query with a JOIN clause, suitable for single-valued relationships (ForeignKey, OneToOneField). `prefetch_related` executes separate SQL queries (e.g. using `IN (...)`) and performs Python-side relationship joining in memory, which is necessary for many-to-many and reverse ForeignKey relationships.",
                            "choices": [
                                ("select_related performs a SQL JOIN in a single query; prefetch_related executes a separate query and joins objects in Python memory.", True),
                                ("prefetch_related performs a SQL JOIN; select_related executes asynchronous background queries.", False),
                                ("select_related only caches queries in Redis, while prefetch_related writes directly to the local database.", False),
                                ("There is no functional difference; they are syntactic aliases of each other.", False),
                            ]
                        },
                        {
                            "question_text": "What does Python's `asyncio.gather(*tasks)` do when multiple coroutines are passed to it?",
                            "code_snippet": "results = await asyncio.gather(fetch_users(), fetch_orders(), fetch_logs())",
                            "explanation": "`asyncio.gather()` schedules all passed coroutines or futures concurrently on the event loop and returns an aggregated list of their return values in the exact order the awaitables were passed, once all of them have completed.",
                            "choices": [
                                ("It runs the awaitables concurrently on the event loop and returns an ordered list of their results.", True),
                                ("It runs each coroutine sequentially in blocking order, waiting for each to finish before starting the next.", False),
                                ("It spawns a new operating system process for each coroutine to bypass the GIL.", False),
                                ("It runs only the fastest coroutine and cancels all remaining coroutines.", False),
                            ]
                        },
                        {
                            "question_text": "What is the key danger of using a mutable default argument in a Python function definition?",
                            "code_snippet": "def append_item(val, items=[]):\n    items.append(val)\n    return items",
                            "explanation": "Default parameter values in Python are evaluated once when the function definition is executed, not each time the function is called. If you modify a mutable default object (like a list or dict), that same mutated instance is shared across all future function invocations. The safe pattern is `items=None` followed by `if items is None: items = []`.",
                            "choices": [
                                ("The mutable default object is created once at function definition time and mutated across subsequent calls.", True),
                                ("It raises a SyntaxError at compile time because Python prohibits mutable defaults.", False),
                                ("It leads to automatic garbage collection failure and an immediate memory leak.", False),
                                ("It forces the function to run synchronously in multi-threaded contexts.", False),
                            ]
                        }
                    ]
                }
            ]
        },
        {
            "name": "JavaScript & React Frontend",
            "slug": "react-frontend",
            "description": "Modern ECMAScript, event loop mechanics, closures, React Fiber reconciliation, and rendering optimization.",
            "icon_class": "fa-brands fa-react",
            "color_hex": "#06b6d4",
            "order": 2,
            "quizzes": [
                {
                    "title": "React Architecture & Performance Diagnostics",
                    "description": "Assess your understanding of hooks, dependency arrays, reconciliation algorithms, and rendering lifecycle.",
                    "difficulty": "Intermediate",
                    "time_limit_minutes": 10,
                    "passing_percentage": 70,
                    "questions": [
                        {
                            "question_text": "What is the primary purpose of the `key` prop when rendering a dynamic list in React?",
                            "code_snippet": "{items.map(item => <ListItem key={item.id} data={item} />)}",
                            "explanation": "React's Virtual DOM reconciliation uses the `key` prop to identify which items in a list have been changed, added, or removed between renders. Using stable and unique keys enables React to reuse existing DOM nodes rather than re-creating them from scratch. Using array indices can lead to incorrect state retention when list order changes.",
                            "choices": [
                                ("To give React a stable identity for each element so its reconciler can track additions, moves, and removals efficiently.", True),
                                ("To assign a unique CSS class name to each element automatically for styling.", False),
                                ("To pass data directly to parent components without triggering re-renders.", False),
                                ("To enable automatic local storage caching for the rendered items.", False),
                            ]
                        },
                        {
                            "question_text": "What is the output order logged to the console in this JavaScript snippet?",
                            "code_snippet": "console.log('1');\nsetTimeout(() => console.log('2'), 0);\nPromise.resolve().then(() => console.log('3'));\nconsole.log('4');",
                            "explanation": "Synchronous code runs first: '1', then '4'. Next, the event loop empties the microtask queue (Promise callbacks) before processing the macrotask queue (setTimeout callbacks). Therefore, '3' (microtask) executes before '2' (macrotask). Result: 1, 4, 3, 2.",
                            "choices": [
                                ("1, 4, 3, 2", True),
                                ("1, 2, 3, 4", False),
                                ("1, 4, 2, 3", False),
                                ("1, 3, 4, 2", False),
                            ]
                        },
                        {
                            "question_text": "When does `useCallback(fn, deps)` provide a real performance optimization in React?",
                            "code_snippet": "const handleClick = useCallback(() => {\n  doAction(id);\n}, [id]);",
                            "explanation": "`useCallback` does not make functions faster to create; it caches the function reference across renders. Its true performance benefit occurs when passing this memoized callback reference to a memoized child component (`React.memo`) to prevent unnecessary child re-renders, or when the callback is a dependency in another hook's dependency array.",
                            "choices": [
                                ("When passing the callback to a child component wrapped in React.memo to prevent unnecessary child re-renders.", True),
                                ("It makes the JavaScript function execute twice as fast by compiling it ahead of time.", False),
                                ("It automatically runs the function in a Web Worker on a separate background thread.", False),
                                ("It guarantees that the component will never re-render under any circumstances.", False),
                            ]
                        },
                        {
                            "question_text": "What is a 'stale closure' in the context of React's `useEffect` or callbacks?",
                            "code_snippet": "useEffect(() => {\n  const timer = setInterval(() => {\n    setCount(count + 1);\n  }, 1000);\n  return () => clearInterval(timer);\n}, []); // empty deps array",
                            "explanation": "A stale closure occurs when a callback or effect captures a state variable from an earlier render and never gets updated because the variable wasn't included in the dependency array. In this example, `count` remains 0 inside the interval closure, so `setCount(0 + 1)` continually sets count to 1. Using functional update `setCount(prev => prev + 1)` resolves it cleanly.",
                            "choices": [
                                ("When an effect closure captures variables from an initial render because they were omitted from the dependency array.", True),
                                ("When the browser runs out of memory due to unclosed database connections in Node.js.", False),
                                ("When a React component unmounts before its CSS stylesheet has loaded.", False),
                                ("When multiple components share the same variable name in different scopes.", False),
                            ]
                        },
                        {
                            "question_text": "Which Core Web Vital measures visual stability by tracking unexpected layout shifts during page load?",
                            "code_snippet": "",
                            "explanation": "Cumulative Layout Shift (CLS) measures visual stability by scoring unexpected shifts of layout elements while the user is viewing the page. Largest Contentful Paint (LCP) measures loading speed, and Interaction to Next Paint (INP) measures responsiveness.",
                            "choices": [
                                ("CLS (Cumulative Layout Shift)", True),
                                ("LCP (Largest Contentful Paint)", False),
                                ("INP (Interaction to Next Paint)", False),
                                ("TTFB (Time to First Byte)", False),
                            ]
                        }
                    ]
                }
            ]
        },
        {
            "name": "SQL & Relational Databases",
            "slug": "sql-databases",
            "description": "ACID guarantees, indexing strategies (B-Tree vs Hash), normalization, joins, and execution plan profiling.",
            "icon_class": "fa-solid fa-database",
            "color_hex": "#8b5cf6",
            "order": 3,
            "quizzes": [
                {
                    "title": "SQL Indexing, Isolation Levels & Query Optimization",
                    "description": "Demonstrate your knowledge of B-Tree indexing, transaction isolation anomalies, and query execution plans.",
                    "difficulty": "Intermediate",
                    "time_limit_minutes": 10,
                    "passing_percentage": 70,
                    "questions": [
                        {
                            "question_text": "Given a composite index on `(last_name, first_name, department_id)`, which query CANNOT take full advantage of the index?",
                            "code_snippet": "CREATE INDEX idx_emp_name ON employees(last_name, first_name, department_id);",
                            "explanation": "Composite B-Tree indexes follow the Leftmost Prefix Rule. A query can use the index if its filtering conditions match the leading columns of the index in order. A query filtering only on `first_name` and `department_id` skips the leading `last_name` column and cannot utilize the composite index efficiently.",
                            "choices": [
                                ("SELECT * FROM employees WHERE first_name = 'Sarah' AND department_id = 4;", True),
                                ("SELECT * FROM employees WHERE last_name = 'Smith';", False),
                                ("SELECT * FROM employees WHERE last_name = 'Smith' AND first_name = 'Sarah';", False),
                                ("SELECT * FROM employees WHERE last_name = 'Smith' AND department_id = 4;", False),
                            ]
                        },
                        {
                            "question_text": "In SQL transaction isolation, what anomaly is prevented by `REPEATABLE READ` that is possible under `READ COMMITTED`?",
                            "code_snippet": "",
                            "explanation": "Under `READ COMMITTED`, a transaction reading the same row twice may see different values if another transaction modified and committed changes in between (Non-Repeatable Read). `REPEATABLE READ` prevents Non-Repeatable Reads by ensuring rows read by a transaction cannot be modified by others until the transaction finishes.",
                            "choices": [
                                ("Non-Repeatable Reads (reading different values for the same row within the same transaction).", True),
                                ("Dirty Reads (reading uncommitted data from another active transaction).", False),
                                ("Deadlocks between competing transactions.", False),
                                ("Disk corruption caused by hardware outages.", False),
                            ]
                        },
                        {
                            "question_text": "What does a `Seq Scan` (or Full Table Scan) in an `EXPLAIN ANALYZE` output indicate?",
                            "code_snippet": "EXPLAIN ANALYZE SELECT * FROM orders WHERE customer_id = 9482;",
                            "explanation": "A sequential scan means the database engine is reading every single page and row in the table from disk/cache because no applicable index exists, or because the query planner estimated that scanning the table was cheaper than using an index (e.g. for very small tables or low-selectivity filters).",
                            "choices": [
                                ("The database engine reads every page and row of the table sequentially from start to finish.", True),
                                ("The query used a clustered B-Tree index to perform a direct O(log N) lookup.", False),
                                ("The query was cached in memory and executed without touching disk storage.", False),
                                ("A network timeout occurred between the database client and server.", False),
                            ]
                        },
                        {
                            "question_text": "What is the difference between `DELETE FROM table;` and `TRUNCATE TABLE table;`?",
                            "code_snippet": "",
                            "explanation": "`DELETE` is a DML command that removes rows one by one, logs each row deletion in the transaction log, and fires ON DELETE triggers. `TRUNCATE` is a DDL command that deallocates data pages in bulk, does not fire row triggers, is significantly faster, and resets identity/auto-increment counters in most RDBMSs.",
                            "choices": [
                                ("TRUNCATE deallocates data pages directly, does not fire row triggers, and is much faster than DELETE.", True),
                                ("DELETE completely deletes the table definition from the database schema.", False),
                                ("TRUNCATE can be filtered with a WHERE clause, whereas DELETE cannot.", False),
                                ("DELETE does not write to the transaction log, making it faster than TRUNCATE.", False),
                            ]
                        },
                        {
                            "question_text": "What does the ACID property 'Atomicity' guarantee in database transactions?",
                            "code_snippet": "",
                            "explanation": "Atomicity ensures that all operations within a transaction are treated as a single indivisible unit: either all modifications succeed and are committed, or if any operation fails, the entire transaction is rolled back leaving the database unchanged ('All or Nothing').",
                            "choices": [
                                ("All statements within the transaction succeed together, or the entire transaction is aborted and rolled back.", True),
                                ("Transactions executing concurrently produce the same state as if executed serially.", False),
                                ("Once a transaction commits, its modifications survive system crashes or power failures.", False),
                                ("Database constraints like foreign keys and unique indexes are never violated.", False),
                            ]
                        }
                    ]
                }
            ]
        },
        {
            "name": "Data Structures & Algorithms",
            "slug": "dsa",
            "description": "Arrays, hash tables, linked lists, binary trees, heaps, dynamic programming, and complexity bounds.",
            "icon_class": "fa-solid fa-code-fork",
            "color_hex": "#10b981",
            "order": 4,
            "quizzes": [
                {
                    "title": "Data Structures, Big-O Complexity & Algorithms",
                    "description": "Test your time complexity analysis, graph traversals, tree balancing, and hash collision mechanisms.",
                    "difficulty": "Intermediate",
                    "time_limit_minutes": 10,
                    "passing_percentage": 70,
                    "questions": [
                        {
                            "question_text": "What is the worst-case time complexity of searching for an element in an unbalanced Binary Search Tree (BST)?",
                            "code_snippet": "",
                            "explanation": "In an unbalanced BST (for example, when elements are inserted in already sorted order), the tree degenerates into a linear linked list where each node has only one child. Searching in such a degenerate tree takes O(N) time in the worst case. Self-balancing trees (AVL, Red-Black) maintain O(log N).",
                            "choices": [
                                ("O(N)", True),
                                ("O(log N)", False),
                                ("O(1)", False),
                                ("O(N log N)", False),
                            ]
                        },
                        {
                            "question_text": "Which data structure is fundamentally used to implement Breadth-First Search (BFS) on a graph?",
                            "code_snippet": "",
                            "explanation": "BFS explores vertices level by level, processing nodes in First-In-First-Out (FIFO) order, which requires a Queue. Depth-First Search (DFS) uses a Stack (or the call stack via recursion).",
                            "choices": [
                                ("Queue (FIFO)", True),
                                ("Stack (LIFO)", False),
                                ("Min-Heap / Priority Queue", False),
                                ("Disjoint Set (Union-Find)", False),
                            ]
                        },
                        {
                            "question_text": "What is the average time complexity of inserting a key-value pair into a well-designed Hash Map?",
                            "code_snippet": "",
                            "explanation": "With a good hash function that distributes keys uniformly and maintains an appropriate load factor (usually under 0.75), insertion takes O(1) average time. In the worst case where all keys hash to the same bucket, it degrades to O(N) or O(log N) if bucket chaining uses balanced trees.",
                            "choices": [
                                ("O(1) average time", True),
                                ("O(log N) average time", False),
                                ("O(N) average time", False),
                                ("O(N log N) average time", False),
                            ]
                        },
                        {
                            "question_text": "What is the optimal time complexity to find the Kth largest element in an unsorted array of size N using a Min-Heap?",
                            "code_snippet": "",
                            "explanation": "By maintaining a Min-Heap of size K, we iterate through the N elements. For each element, heap insertion takes O(log K). When heap size exceeds K, we pop the minimum element in O(log K). Total time is O(N log K) with O(K) extra space, which is optimal for streaming data.",
                            "choices": [
                                ("O(N log K)", True),
                                ("O(N log N)", False),
                                ("O(N^2)", False),
                                ("O(K)", False),
                            ]
                        },
                        {
                            "question_text": "Which algorithmic technique breaks a problem down into overlapping subproblems with optimal substructure?",
                            "code_snippet": "",
                            "explanation": "Dynamic Programming (DP) solves complex problems by breaking them down into overlapping subproblems, computing each subproblem once, and storing the results in a lookup table (memoization or tabulation) to avoid redundant recalculation.",
                            "choices": [
                                ("Dynamic Programming", True),
                                ("Greedy Algorithm", False),
                                ("Divide and Conquer (without overlapping subproblems)", False),
                                ("Backtracking", False),
                            ]
                        }
                    ]
                }
            ]
        },
        {
            "name": "System Design & Scalability",
            "slug": "system-design",
            "description": "Distributed systems, caching tiers (Redis/Memcached), message brokers (Kafka/RabbitMQ), and CAP theorem.",
            "icon_class": "fa-solid fa-network-wired",
            "color_hex": "#f59e0b",
            "order": 5,
            "quizzes": [
                {
                    "title": "Distributed Architecture & Scalability Fundamentals",
                    "description": "Assess your understanding of CAP theorem, database sharding, consistency models, and message queues.",
                    "difficulty": "Advanced",
                    "time_limit_minutes": 10,
                    "passing_percentage": 70,
                    "questions": [
                        {
                            "question_text": "According to the CAP Theorem, in the presence of a Network Partition (P), what trade-off must a distributed system make?",
                            "code_snippet": "",
                            "explanation": "Network partitions are unavoidable in distributed physical networks. Therefore, when a network partition occurs, a distributed system must choose between Consistency (C - returning the most recent write or an error) OR Availability (A - every non-failing node returns a response, but it may contain stale data). You cannot achieve both simultaneously during a partition.",
                            "choices": [
                                ("Choose between Consistency (C) and Availability (A).", True),
                                ("Choose between Performance and Security.", False),
                                ("Choose between Storage Capacity and CPU Speed.", False),
                                ("A distributed system can guarantee Consistency, Availability, and Partition Tolerance simultaneously.", False),
                            ]
                        },
                        {
                            "question_text": "What is the primary difference between a Message Queue (e.g. RabbitMQ) and a Distributed Event Log (e.g. Apache Kafka)?",
                            "code_snippet": "",
                            "explanation": "In traditional message queues like RabbitMQ, messages are removed or marked acknowledged once a consumer processes them. In Apache Kafka, events are written to an append-only distributed commit log and retained on disk for a configured retention period, allowing multiple independent consumer groups to replay and read events at their own pace.",
                            "choices": [
                                ("Kafka retains immutable append-only logs that multiple consumer groups can replay independently; traditional queues generally delete messages after consumption.", True),
                                ("RabbitMQ is distributed across clusters while Kafka only runs on a single server instance.", False),
                                ("Kafka only supports point-to-point messaging while RabbitMQ only supports pub-sub.", False),
                                ("RabbitMQ stores messages forever on disk while Kafka stores messages strictly in volatile RAM.", False),
                            ]
                        },
                        {
                            "question_text": "What is 'Cache Invalidation' and why is it notoriously challenging in distributed architectures?",
                            "code_snippet": "",
                            "explanation": "When data changes in the primary database, ensuring that all distributed caching layers (Redis, CDN, edge caches) immediately reflect the new data or purge stale entries without race conditions or stampedes is complex, especially under high concurrent write loads.",
                            "choices": [
                                ("Ensuring that cached copies of data remain consistent with the database without serving stale data or causing cache stampedes.", True),
                                ("Ensuring that the cache disk does not run out of hardware storage.", False),
                                ("Encrypting cache keys using SSL certificates.", False),
                                ("Converting SQL tabular data into JSON format.", False),
                            ]
                        },
                        {
                            "question_text": "What problem does 'Consistent Hashing' solve in distributed caching and storage clusters?",
                            "code_snippet": "",
                            "explanation": "When using simple modulo hashing `hash(key) % N`, adding or removing a single node changes the hash value of almost all keys, resulting in massive cache misses and data reshuffling. Consistent hashing maps both keys and nodes onto a virtual ring, so adding or removing a node only requires remapping `K / N` keys on average.",
                            "choices": [
                                ("It minimizes key remapping when nodes are added or removed from a distributed cluster.", True),
                                ("It ensures that passwords stored in the database cannot be decrypted.", False),
                                ("It guarantees zero network latency between microservices.", False),
                                ("It compresses JSON payloads before sending them over WebSockets.", False),
                            ]
                        },
                        {
                            "question_text": "What is a 'Database Read Replica' and how does it help scale application traffic?",
                            "code_snippet": "",
                            "explanation": "Read replicas are read-only copies of the primary database synchronized via asynchronous or semi-synchronous replication. They allow read-heavy applications (where reads vastly outnumber writes) to offload SELECT queries across multiple replica nodes, keeping the primary instance free for write transactions.",
                            "choices": [
                                ("It is a read-only database copy that offloads query volume from the primary write database.", True),
                                ("It is an active-active database that handles both writes and schema migrations simultaneously.", False),
                                ("It is a backup database that is only turned on during disaster recovery.", False),
                                ("It is a database proxy that rewrites SQL queries into NoSQL queries.", False),
                            ]
                        }
                    ]
                }
            ]
        },
        {
            "name": "HR & Behavioral Frameworks",
            "slug": "behavioral-hr",
            "description": "STAR methodology, conflict resolution, leadership principles, and culture-fit assessments.",
            "icon_class": "fa-solid fa-users-gear",
            "color_hex": "#ec4899",
            "order": 6,
            "quizzes": [
                {
                    "title": "STAR Framework & Behavioral Interview Excellence",
                    "description": "Master behavioral interview structures, conflict de-escalation, ownership metrics, and failure retrospective techniques.",
                    "difficulty": "Beginner",
                    "time_limit_minutes": 10,
                    "passing_percentage": 70,
                    "questions": [
                        {
                            "question_text": "What do the letters in the STAR interview response framework stand for?",
                            "code_snippet": "",
                            "explanation": "The STAR framework stands for: Situation (context/background), Task (challenge or responsibility), Action (what YOU specifically did and decisions made), and Result (quantifiable outcome, lessons learned, and metrics).",
                            "choices": [
                                ("Situation, Task, Action, Result", True),
                                ("Strategy, Target, Approach, Review", False),
                                ("Scope, Timeline, Allocation, Return", False),
                                ("Skill, Teamwork, Attitude, Reliability", False),
                            ]
                        },
                        {
                            "question_text": "What is the recommended distribution of time when answering a behavioral question using STAR?",
                            "code_snippet": "",
                            "explanation": "Candidates often spend too long describing the Situation and Task. Interviewers care most about the Action (what you personally did, trade-offs evaluated, how you communicated) and the Result (hard metrics, impact, retrospective). Action should take ~50% of your response.",
                            "choices": [
                                ("Situation ~15%, Task ~15%, Action ~50%, Result ~20%", True),
                                ("Situation ~60%, Task ~20%, Action ~10%, Result ~10%", False),
                                ("Situation ~25%, Task ~25%, Action ~25%, Result ~25%", False),
                                ("Situation ~10%, Task ~10%, Action ~20%, Result ~60%", False),
                            ]
                        },
                        {
                            "question_text": "When answering 'Tell me about a time you made a major mistake or failed', what is the interviewer primarily evaluating?",
                            "code_snippet": "",
                            "explanation": "Interviewers look for genuine self-awareness, accountability (not blaming others), root-cause analysis, and how you applied the learning to implement preventative measures so the mistake never occurs again.",
                            "choices": [
                                ("Your self-awareness, accountability, ability to learn from failure, and implementation of preventative systems.", True),
                                ("Whether you have a flawless track record with zero past mistakes.", False),
                                ("How effectively you can redirect the blame onto colleagues or external vendors.", False),
                                ("Your ability to conceal errors from leadership until they are resolved.", False),
                            ]
                        },
                        {
                            "question_text": "Which response demonstrates the principle of 'Disagree and Commit' during an architectural dispute?",
                            "code_snippet": "",
                            "explanation": "'Disagree and Commit' means you respectfully voice your alternative perspective with data during the decision-making phase, but once a final architectural direction is chosen by the team or lead, you commit 100% to making it successful without passive resistance.",
                            "choices": [
                                ("I presented benchmarks showing my concerns, but once the team decided on the alternative approach, I fully backed the execution and helped deliver it on schedule.", True),
                                ("I refused to write code for the project until the tech lead adopted my architecture proposal.", False),
                                ("I agreed immediately in the meeting without sharing my concerns, then complained to teammates afterward.", False),
                                ("I continued building my preferred solution in a separate secret branch.", False),
                            ]
                        },
                        {
                            "question_text": "Why is it important to say 'I decided/I implemented' rather than 'We decided/We built' when explaining your actions?",
                            "code_snippet": "",
                            "explanation": "While teamwork is essential, the interviewer is evaluating YOU, not your previous colleagues. Overusing 'we' makes it impossible for the interviewer to discern whether you led the initiative, wrote the code, or just attended the standup.",
                            "choices": [
                                ("It clearly distinguishes your specific personal contributions and leadership from the collective team efforts.", True),
                                ("Interviewers prefer engineers who work as solo contributors without relying on teams.", False),
                                ("Using 'we' is prohibited under international interview regulations.", False),
                                ("It artificially inflates your seniority on paper.", False),
                            ]
                        }
                    ]
                }
            ]
        }
    ]

    for cat_data in categories_data:
        quizzes_info = cat_data.pop("quizzes", [])
        category, _ = QuizCategory.objects.update_or_create(
            slug=cat_data["slug"],
            defaults=cat_data
        )
        print(f"  Category: {category.name}")

        for q_info in quizzes_info:
            questions_info = q_info.pop("questions", [])
            quiz, q_created = Quiz.objects.update_or_create(
                category=category,
                title=q_info["title"],
                defaults={
                    "description": q_info["description"],
                    "difficulty": q_info["difficulty"],
                    "time_limit_minutes": q_info["time_limit_minutes"],
                    "passing_percentage": q_info["passing_percentage"],
                    "is_published": True,
                }
            )
            print(f"    Quiz: {quiz.title} ({'Created' if q_created else 'Updated'})")

            # Wipe existing questions for clean update
            quiz.questions.all().delete()

            for order_idx, q_item in enumerate(questions_info, start=1):
                choices_info = q_item.pop("choices", [])
                question = QuizQuestion.objects.create(
                    quiz=quiz,
                    question_text=q_item["question_text"],
                    code_snippet=q_item.get("code_snippet", ""),
                    explanation=q_item["explanation"],
                    order=order_idx
                )
                for c_idx, (choice_text, is_correct) in enumerate(choices_info, start=1):
                    QuizChoice.objects.create(
                        question=question,
                        choice_text=choice_text,
                        is_correct=is_correct,
                        order=c_idx
                    )
            print(f"      -> {len(questions_info)} questions seeded.")


if __name__ == "__main__":
    seed_demo_interviews()
    seed_quizzes()
    print("\n[SUCCESS] All Demo Interviews and Quizzes successfully seeded!")
