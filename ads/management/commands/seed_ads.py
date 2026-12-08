from django.core.management.base import BaseCommand
from ads.models import Advertisement


class Command(BaseCommand):
    help = "Seed initial sample advertisements for popups and notifications"

    def handle(self, *args, **options):
        ads_data = [
            {
                'title': '50% OFF 1-on-1 Mock Interviews with Google & Meta Mentors!',
                'subtitle': 'Limited Career Sprint Offer — Accelerate Your Hiring Journey',
                'content': 'Practice live technical architecture, concurrency deep-dives, and STAR behavioral loops directly with verified FAANG Staff Engineers. Receive actionable rubric grading and personalized roadmaps.',
                'display_type': 'both',
                'badge_text': '50% OFF LIMITED OFFER',
                'badge_color': 'gold',
                'image_url_fallback': 'https://images.unsplash.com/photo-1522071820081-009f0129c71c?auto=format&fit=crop&w=800&q=80',
                'cta_text': 'Explore Mentors & Claim 50% Off',
                'cta_url': '/trainers/',
                'target_audience': 'all',
                'page_target': 'all',
                'priority': 10,
                'popup_delay_seconds': 2,
                'show_once_per_session': True,
                'is_active': True,
                'broadcast_to_notifications': True,
            },
            {
                'title': 'New: DeviX AI ATS Resume Builder is Live!',
                'subtitle': 'Generate 95+ score ATS-friendly resumes in 10 seconds',
                'content': 'Craft hiring-manager-ready resumes formatted specifically for ATS parsers (Workday, Greenhouse, Taleo). Built with Google X-Y-Z formula metrics and 4 export templates.',
                'display_type': 'banner',
                'badge_text': 'NEW FEATURE',
                'badge_color': 'cyan',
                'cta_text': 'Build ATS Resume Free',
                'cta_url': '/resume-builder/',
                'target_audience': 'all',
                'page_target': 'all',
                'priority': 5,
                'popup_delay_seconds': 1,
                'show_once_per_session': True,
                'is_active': True,
                'broadcast_to_notifications': False,
            },
            {
                'title': 'System Design & High Concurrency Masterclass Cheat Sheets',
                'subtitle': 'Free study cheat sheets and YouTube demo lectures now available',
                'content': 'Download free FAANG system design primers, Redis caching patterns, and database sharding architectural blueprints prepared by industry faculty.',
                'display_type': 'notification',
                'badge_text': 'FREE RESOURCES',
                'badge_color': 'emerald',
                'cta_text': 'View Faculty Resources',
                'cta_url': '/trainers/',
                'target_audience': 'all',
                'page_target': 'all',
                'priority': 4,
                'is_active': True,
                'broadcast_to_notifications': True,
            }
        ]

        for item in ads_data:
            ad, created = Advertisement.objects.update_or_create(
                title=item['title'],
                defaults=item
            )
            status = 'Created' if created else 'Updated'
            self.stdout.write(self.style.SUCCESS(f"{status} ad: {ad.title}"))

            if ad.broadcast_to_notifications:
                count = ad.broadcast_notification_to_users()
                self.stdout.write(self.style.SUCCESS(f"  -> Broadcasted to {count} users"))

        self.stdout.write(self.style.SUCCESS("All sample advertisements successfully seeded!"))
