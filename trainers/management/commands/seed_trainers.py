from django.core.management.base import BaseCommand
from trainers.models import TrainerProfile, TrainerDemoVideo, TrainerMaterial

class Command(BaseCommand):
    help = "Seed initial top FAANG & industry trainers with demo videos and free materials"

    def handle(self, *args, **options):
        trainers_data = [
            {
                'full_name': 'Alex Rivera',
                'headline': 'Staff Distributed Systems Engineer @ Google | Ex-Uber Tech Lead',
                'bio': '10+ years architecting high-scale distributed backends serving 50M+ DAUs. Specializes in real-time concurrency, high-throughput microservices, database partitioning, and FAANG system design mock interviews.',
                'current_company': 'Google',
                'current_role': 'Staff Software Engineer',
                'years_of_experience': 11,
                'expertise_areas': ['System Design', 'Python', 'Distributed Systems', 'Microservices', 'Kafka', 'Redis'],
                'avatar_url_fallback': 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=400&q=80',
                'email': 'alex.rivera@mentor.devix.ai',
                'linkedin_url': 'https://linkedin.com',
                'github_url': 'https://github.com',
                'youtube_channel': 'https://youtube.com',
                'rating': 4.96,
                'students_count': 340,
                'is_verified': True,
                'is_featured': True,
                'order': 1,
                'videos': [
                    {
                        'title': 'Staff System Design: Scaling Real-Time Chat & Websockets to 10M Concurrent Users',
                        'youtube_url': 'https://www.youtube.com/watch?v=rw4s4M3hFfs',
                        'topic': 'System Design',
                        'duration_minutes': 38,
                        'difficulty': 'Advanced',
                        'description': 'End-to-end breakdown of websocket connection managers, Redis Pub/Sub, Cassandra message store, and push notification pipelines.'
                    },
                    {
                        'title': 'Python Concurrency Deep Dive: ThreadPool vs AsyncIO vs Multiprocessing with GIL Profiling',
                        'youtube_url': 'https://www.youtube.com/watch?v=XKu_SEDAykw',
                        'topic': 'Python & Concurrency',
                        'duration_minutes': 28,
                        'difficulty': 'Intermediate',
                        'description': 'Real-world benchmarks measuring CPU-bound vs I/O-bound bottlenecks in production Python microservices.'
                    }
                ],
                'materials': [
                    {
                        'title': 'FAANG System Design & Scalability Master Cheat Sheet (2026 Edition)',
                        'category': 'Cheat Sheet',
                        'file_type': 'PDF',
                        'file_size_mb': 3.4,
                        'external_link': 'https://github.com/donnemartin/system-design-primer',
                        'description': 'Complete mathematical capacity estimations, cache eviction policies, CAP theorem tradeoffs, and database sharding patterns.'
                    },
                    {
                        'title': 'Python High-Throughput Async Architecture & Concurrency Templates',
                        'category': 'Code Template',
                        'file_type': 'CODE',
                        'file_size_mb': 1.8,
                        'external_link': 'https://github.com',
                        'description': 'Production-ready asyncio queue consumers, rate limiter middleware, and connection pool wrappers.'
                    }
                ]
            },
            {
                'full_name': 'Priya Sharma',
                'headline': 'Principal Frontend Architect @ Meta | React & Web Performance Mentor',
                'bio': 'Author and core contributor to modern web infrastructure. Guided 250+ software engineers through Senior Frontend & Fullstack technical loops covering React internals, virtualized DOM, web vitals, and frontend architecture.',
                'current_company': 'Meta',
                'current_role': 'Principal Frontend Architect',
                'years_of_experience': 9,
                'expertise_areas': ['React', 'Frontend System Design', 'JavaScript', 'TypeScript', 'Web Performance', 'Next.js'],
                'avatar_url_fallback': 'https://images.unsplash.com/photo-1573496359142-b8d87734a5a2?auto=format&fit=crop&w=400&q=80',
                'email': 'priya.sharma@mentor.devix.ai',
                'linkedin_url': 'https://linkedin.com',
                'github_url': 'https://github.com',
                'youtube_channel': 'https://youtube.com',
                'rating': 4.98,
                'students_count': 415,
                'is_verified': True,
                'is_featured': True,
                'order': 2,
                'videos': [
                    {
                        'title': 'Frontend System Design: Building Infinite Feed, Virtualization & State Normalization',
                        'youtube_url': 'https://www.youtube.com/watch?v=DhyMliwS5HA',
                        'topic': 'React & Frontend',
                        'duration_minutes': 34,
                        'difficulty': 'Advanced',
                        'description': 'Designing infinite scrolling lists with windowing, cache invalidation, optimistic UI updates, and offline fallback.'
                    },
                    {
                        'title': 'JavaScript V8 Internals: Event Loop, Microtasks & Memory Leak Diagnostics',
                        'youtube_url': 'https://www.youtube.com/watch?v=YgIIFAmzNbA',
                        'topic': 'JavaScript',
                        'duration_minutes': 24,
                        'difficulty': 'Intermediate',
                        'description': 'How V8 handles garbage collection, heap snapshots, closure memory retention, and microtask queues.'
                    }
                ],
                'materials': [
                    {
                        'title': 'Ultimate React 19 & Frontend Architecture Playbook',
                        'category': 'Cheat Sheet',
                        'file_type': 'PDF',
                        'file_size_mb': 4.2,
                        'external_link': 'https://react.dev',
                        'description': 'Complete guide on React Server Components, Suspense boundaries, custom hooks design patterns, and state machines.'
                    },
                    {
                        'title': 'Frontend System Design & Core Web Vitals Optimization Checklist',
                        'category': 'Interview Notes',
                        'file_type': 'PDF',
                        'file_size_mb': 2.1,
                        'external_link': 'https://web.dev/vitals/',
                        'description': 'LCP, INP, CLS debugging strategies, critical rendering path breakdown, and bundle splitting tactics.'
                    }
                ]
            },
            {
                'full_name': 'David Chen',
                'headline': 'Senior Engineering Manager & Bar Raiser @ Amazon | Leadership Principles Coach',
                'bio': 'Conducted 400+ Amazon Bar Raiser and FAANG managerial interviews. Specializes in turning complex engineering situations into compelling STAR framework stories and passing difficult behavioral filters.',
                'current_company': 'Amazon',
                'current_role': 'Senior Engineering Manager',
                'years_of_experience': 14,
                'expertise_areas': ['Behavioral & HR', 'Amazon Leadership Principles', 'System Design', 'Engineering Leadership', 'Java'],
                'avatar_url_fallback': 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?auto=format&fit=crop&w=400&q=80',
                'email': 'david.chen@mentor.devix.ai',
                'linkedin_url': 'https://linkedin.com',
                'github_url': 'https://github.com',
                'youtube_channel': 'https://youtube.com',
                'rating': 4.95,
                'students_count': 520,
                'is_verified': True,
                'is_featured': True,
                'order': 3,
                'videos': [
                    {
                        'title': 'Amazon Bar Raiser Interview: Cracking All 16 Leadership Principles with STAR Method',
                        'youtube_url': 'https://www.youtube.com/watch?v=r1MXwyiGi_U',
                        'topic': 'Behavioral & HR',
                        'duration_minutes': 45,
                        'difficulty': 'Intermediate',
                        'description': 'Detailed breakdown of Customer Obsession, Bias for Action, Have Backbone Disagree and Commit, and Deliver Results.'
                    },
                    {
                        'title': 'Designing Distributed Payment Gateway with Idempotency & Two-Phase Commit',
                        'youtube_url': 'https://www.youtube.com/watch?v=rw4s4M3hFfs',
                        'topic': 'System Design',
                        'duration_minutes': 32,
                        'difficulty': 'Advanced',
                        'description': 'Handling network partitions, double-spend prevention, reconciliation jobs, and saga patterns.'
                    }
                ],
                'materials': [
                    {
                        'title': 'FAANG Behavioral & Leadership Principles Answer Matrix (STAR Framework)',
                        'category': 'Interview Notes',
                        'file_type': 'PDF',
                        'file_size_mb': 2.8,
                        'external_link': 'https://www.amazon.jobs/content/en/our-workplace/leadership-principles',
                        'description': 'Ready-to-adapt STAR story worksheet covering failure stories, cross-team conflict resolution, and technical disagreements.'
                    },
                    {
                        'title': 'Engineering Manager & Tech Lead Behavioral Question Bank',
                        'category': 'Interview Notes',
                        'file_type': 'PDF',
                        'file_size_mb': 1.9,
                        'external_link': 'https://github.com',
                        'description': '60+ real scenario questions asked by hiring managers at FAANG, Stripe, Uber, and Datadog.'
                    }
                ]
            }
        ]

        for data in trainers_data:
            videos = data.pop('videos')
            materials = data.pop('materials')

            trainer, created = TrainerProfile.objects.update_or_create(
                full_name=data['full_name'],
                defaults=data
            )
            status = 'Created' if created else 'Updated'
            self.stdout.write(self.style.SUCCESS(f"{status} trainer: {trainer.full_name}"))

            for v in videos:
                TrainerDemoVideo.objects.get_or_create(
                    trainer=trainer,
                    title=v['title'],
                    defaults=v
                )

            for m in materials:
                TrainerMaterial.objects.get_or_create(
                    trainer=trainer,
                    title=m['title'],
                    defaults=m
                )

        self.stdout.write(self.style.SUCCESS("All trainers, demo videos, and materials successfully seeded!"))
