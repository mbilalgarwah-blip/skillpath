"""Tests for the matching engine and both student journeys.

Run with:  python manage.py test
"""

from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from .catalogue import import_catalogue
from .engine import (
    build_roadmap,
    recommend_careers,
    save_recommendations,
    similar_careers,
    skill_gaps,
)
from .models import (
    Career,
    CareerField,
    CareerInterest,
    CareerRequest,
    CareerSkill,
    Interest,
    InterestRequest,
    MajorCategory,
    QuizAnswer,
    QuizArea,
    QuizAreaResult,
    QuizOption,
    QuizOptionAreaScore,
    QuizOptionStyleScore,
    QuizQuestion,
    QuizSession,
    QuizStyle,
    RequestStatus,
    RoadmapProgress,
    Skill,
    StudentInterest,
    StudentSkill,
    profile_for,
)
from .management.commands.catalogue_data import CATEGORIES, NEW_INTERESTS
from .management.commands.quiz_data import QUIZ_AREAS, QUIZ_QUESTIONS, QUIZ_STYLES
from .services import approve_career_request, approve_interest_request


class BaseCatalogue(TestCase):
    def setUp(self):
        self.category = MajorCategory.objects.create(
            name="Technology", slug="technology"
        )
        self.other_category = MajorCategory.objects.create(name="Arts", slug="arts")
        self.field = CareerField.objects.create(
            name="Software Development", slug="software-development",
            major_category=self.category,
        )
        self.coding = Interest.objects.create(
            name="Programming", slug="programming", question="I like writing code."
        )
        self.logic = Interest.objects.create(
            name="Problem solving", slug="problem-solving", question="I like puzzles."
        )
        self.design = Interest.objects.create(
            name="Design", slug="design", question="I like designing visuals."
        )
        self.python = Skill.objects.create(name="Python", slug="python")
        self.django = Skill.objects.create(name="Django", slug="django")
        self.sql = Skill.objects.create(name="SQL", slug="sql")

        self.career = Career.objects.create(
            title="Software Developer", slug="software-developer",
            description="Builds software.", typical_tasks="Write code\nFix bugs",
        )
        self.career.fields.add(self.field)
        CareerInterest.objects.create(career=self.career, interest=self.coding, weight=5)
        CareerInterest.objects.create(career=self.career, interest=self.logic, weight=5)
        CareerSkill.objects.create(
            career=self.career, skill=self.python, required_level=80, priority=1
        )
        CareerSkill.objects.create(
            career=self.career, skill=self.sql, required_level=70, priority=2
        )
        CareerSkill.objects.create(
            career=self.career, skill=self.django, required_level=75, priority=3
        )

        self.art_career = Career.objects.create(
            title="Graphic Designer", slug="graphic-designer", description="Designs."
        )
        self.art_career.fields.add(
            CareerField.objects.create(
                name="Graphic Design", slug="graphic-design",
                major_category=self.other_category,
            )
        )
        CareerInterest.objects.create(
            career=self.art_career, interest=self.design, weight=5
        )

        self.user = User.objects.create_user(username="student", password="test-pass-123")
        profile_for(self.user)


class MatchingEngineTests(BaseCatalogue):
    def test_perfect_answers_score_100(self):
        StudentInterest.objects.create(user=self.user, interest=self.coding, rating=5)
        StudentInterest.objects.create(user=self.user, interest=self.logic, rating=5)
        result = recommend_careers(self.user, [self.career])[0]
        self.assertEqual(result["score"], 100)

    def test_half_answers_score_50(self):
        StudentInterest.objects.create(user=self.user, interest=self.coding, rating=3)
        StudentInterest.objects.create(user=self.user, interest=self.logic, rating=2)
        result = recommend_careers(self.user, [self.career])[0]
        self.assertEqual(result["score"], 50)

    def test_no_answers_score_zero(self):
        result = recommend_careers(self.user, [self.career])[0]
        self.assertEqual(result["score"], 0)

    def test_results_are_ranked_best_first(self):
        StudentInterest.objects.create(user=self.user, interest=self.design, rating=5)
        StudentInterest.objects.create(user=self.user, interest=self.coding, rating=1)
        results = recommend_careers(self.user, [self.career, self.art_career])
        self.assertEqual(results[0]["career"], self.art_career)
        self.assertEqual(results[0]["score"], 100)

    def test_explanation_mentions_matched_interest(self):
        StudentInterest.objects.create(user=self.user, interest=self.coding, rating=5)
        from .engine import explain

        result = recommend_careers(self.user, [self.career])[0]
        self.assertIn("Programming", explain(result))


class SkillGapTests(BaseCatalogue):
    def test_gap_is_required_minus_current(self):
        StudentSkill.objects.create(user=self.user, skill=self.python, current_level=40)
        rows = {row["skill"].name: row for row in skill_gaps(self.user, self.career)}
        self.assertEqual(rows["Python"]["gap"], 40)
        self.assertEqual(rows["SQL"]["gap"], 70)

    def test_gap_never_negative(self):
        StudentSkill.objects.create(user=self.user, skill=self.python, current_level=95)
        rows = {row["skill"].name: row for row in skill_gaps(self.user, self.career)}
        self.assertEqual(rows["Python"]["gap"], 0)

    def test_roadmap_skips_met_skills_and_keeps_priority_order(self):
        StudentSkill.objects.create(user=self.user, skill=self.python, current_level=80)
        steps = build_roadmap(self.user, self.career)
        self.assertEqual([step["skill"].name for step in steps], ["SQL", "Django"])
        self.assertEqual([step["step"] for step in steps], [1, 2])

    def test_roadmap_defaults_to_not_started(self):
        steps = build_roadmap(self.user, self.career)
        self.assertTrue(all(step["status"] == RoadmapProgress.NOT_STARTED for step in steps))


class PageTests(BaseCatalogue):
    def test_home_page_loads(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "SkillPath")

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)

    def test_registration_creates_profile_and_logs_in(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "newstudent",
                "email": "new@example.com",
                "password1": "a-strong-pass-987",
                "password2": "a-strong-pass-987",
            },
        )
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username="newstudent")
        self.assertTrue(hasattr(user, "profile"))

    def test_path_a_choose_career_then_skills(self):
        self.client.login(username="student", password="test-pass-123")
        response = self.client.post(
            reverse("choose_career", args=[self.career.slug]), follow=True
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Software Developer")

        response = self.client.post(
            reverse("skill_assessment"),
            {
                f"skill_{self.python.id}": 40,
                f"skill_{self.sql.id}": 20,
                f"skill_{self.django.id}": 0,
            },
            follow=True,
        )
        self.assertContains(response, "Skill gap")
        self.assertContains(response, "40")

    def test_roadmap_status_update(self):
        self.client.login(username="student", password="test-pass-123")
        profile = profile_for(self.user)
        profile.selected_career = self.career
        profile.save()

        self.client.post(
            reverse("update_roadmap_status"),
            {"skill_id": self.python.id, "status": RoadmapProgress.COMPLETED},
        )
        progress = RoadmapProgress.objects.get(user=self.user, skill=self.python)
        self.assertEqual(progress.status, RoadmapProgress.COMPLETED)


class CustomRequestTests(BaseCatalogue):
    """The student side of custom careers and custom interests."""

    def setUp(self):
        super().setUp()
        self.client.login(username="student", password="test-pass-123")

    def test_request_pages_require_login(self):
        self.client.logout()
        for name in ("career_request", "my_requests"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 302)
            self.assertIn(reverse("login"), response.url)

        response = self.client.post(
            reverse("interest_request"), {"interest_name": "Astronomy"}
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response.url)
        self.assertEqual(InterestRequest.objects.count(), 0)

    def test_student_can_submit_and_track_a_career_request(self):
        response = self.client.post(
            reverse("career_request"),
            {
                "career_name": "Data Analyst",
                "description": "I enjoy numbers and charts.",
                "requested_category": self.category.id,
            },
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Data Analyst")

        request_obj = CareerRequest.objects.get(
            student=self.user, career_name="Data Analyst"
        )
        self.assertEqual(request_obj.status, RequestStatus.PENDING)
        self.assertIsNone(request_obj.reviewed_at)
        self.assertEqual(request_obj.requested_category, self.category)

    def test_existing_career_shows_its_profile_instead_of_a_request(self):
        response = self.client.post(
            reverse("career_request"), {"career_name": "software developer"}
        )
        self.assertRedirects(
            response, reverse("career_detail", args=[self.career.slug])
        )
        self.assertEqual(CareerRequest.objects.count(), 0)
        self.assertEqual(
            Career.objects.filter(title__iexact="software developer").count(), 1
        )

    def test_duplicate_request_is_not_created(self):
        self.client.post(reverse("career_request"), {"career_name": "Data Analyst"})
        self.client.post(reverse("career_request"), {"career_name": "data analyst"})
        self.assertEqual(
            CareerRequest.objects.filter(student=self.user).count(), 1
        )

    def test_rejected_request_can_be_submitted_again(self):
        CareerRequest.objects.create(
            student=self.user,
            career_name="Data Analyst",
            status=RequestStatus.REJECTED,
        )
        self.client.post(reverse("career_request"), {"career_name": "Data Analyst"})
        self.assertEqual(
            CareerRequest.objects.filter(
                student=self.user, career_name="Data Analyst"
            ).count(),
            2,
        )

    def test_students_only_see_their_own_requests(self):
        other = User.objects.create_user(username="other", password="test-pass-123")
        CareerRequest.objects.create(student=other, career_name="Marine Biologist")
        InterestRequest.objects.create(student=other, interest_name="Oceanography")

        for name in ("my_requests", "career_request", "dashboard"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200)
            self.assertNotContains(response, "Marine Biologist")
            self.assertNotContains(response, "Oceanography")

    def test_interest_request_creates_one_pending_row_and_skips_known_names(self):
        response = self.client.post(
            reverse("interest_request"),
            {
                "interest_name": ["Astronomy", "Programming", "Astronomy"],
                "interest_explanation": ["I love space.", "", ""],
            },
        )
        self.assertEqual(response.status_code, 302)

        self.assertEqual(InterestRequest.objects.filter(student=self.user).count(), 1)
        created = InterestRequest.objects.get(student=self.user)
        self.assertEqual(created.interest_name, "Astronomy")
        self.assertEqual(created.status, RequestStatus.PENDING)
        self.assertFalse(
            InterestRequest.objects.filter(
                student=self.user, interest_name="Programming"
            ).exists()
        )

    def test_interest_request_needs_a_name(self):
        response = self.client.post(
            reverse("interest_request"), {"interest_name": ["   "]}, follow=True
        )
        self.assertContains(response, "at least one interest")
        self.assertEqual(InterestRequest.objects.count(), 0)

    def test_similar_careers_use_existing_catalogue_data(self):
        matches = similar_careers("Software Engineer")
        self.assertIn(self.career, matches)

    def test_similar_careers_fall_back_to_the_chosen_category(self):
        matches = similar_careers("Underwater Basket Weaver", category=self.category)
        self.assertIn(self.career, matches)
        self.assertNotIn(self.art_career, matches)

    def test_career_without_interest_links_gets_no_percentage(self):
        career = Career.objects.create(
            title="Mystery Role", slug="mystery-role", description="Not mapped yet."
        )
        results = recommend_careers(self.user, [career])
        self.assertIsNone(results[0]["score"])
        self.assertFalse(results[0]["has_data"])

        save_recommendations(self.user, results)
        self.assertEqual(self.user.recommendations.count(), 0)


class RequestApprovalTests(BaseCatalogue):
    """What happens when an administrator approves a request."""

    def test_approving_a_career_creates_the_official_record_once(self):
        request_obj = CareerRequest.objects.create(
            student=self.user,
            career_name="Data Analyst",
            description="I enjoy numbers and charts.",
        )

        career = approve_career_request(
            request_obj,
            field=self.field,
            summary="Turns data into insight.",
            description="Analyses data and explains what it means.",
            interests=[self.coding, self.logic],
            skills=[self.python, self.sql],
        )

        request_obj.refresh_from_db()
        self.assertEqual(request_obj.status, RequestStatus.APPROVED)
        self.assertIsNotNone(request_obj.reviewed_at)
        self.assertEqual(request_obj.approved_career, career)
        self.assertIn(self.field, career.fields.all())
        self.assertEqual(career.interest_links.count(), 2)
        self.assertEqual(
            [link.skill.name for link in career.skill_links.order_by("priority")],
            ["Python", "SQL"],
        )

        # Approving the same request again must not duplicate anything.
        approve_career_request(
            request_obj, field=self.field, interests=[self.coding]
        )
        self.assertEqual(Career.objects.filter(title="Data Analyst").count(), 1)
        self.assertEqual(career.interest_links.count(), 2)

    def test_approving_an_existing_title_reuses_the_career(self):
        request_obj = CareerRequest.objects.create(
            student=self.user, career_name="software developer"
        )
        career = approve_career_request(request_obj, field=self.field)
        self.assertEqual(career, self.career)
        self.assertEqual(
            Career.objects.filter(title__iexact="software developer").count(), 1
        )

    def test_approved_interest_appears_in_the_next_assessment(self):
        request_obj = InterestRequest.objects.create(
            student=self.user,
            interest_name="Astronomy",
            explanation="I love space and planets.",
        )
        approve_interest_request(request_obj)

        request_obj.refresh_from_db()
        self.assertEqual(request_obj.status, RequestStatus.APPROVED)
        self.assertIsNotNone(request_obj.reviewed_at)
        self.assertTrue(Interest.objects.filter(name="Astronomy").exists())

        self.client.login(username="student", password="test-pass-123")
        response = self.client.get(reverse("assessment"))
        self.assertContains(response, "Astronomy")

    def test_approving_an_existing_interest_reuses_it(self):
        request_obj = InterestRequest.objects.create(
            student=self.user, interest_name="programming"
        )
        interest = approve_interest_request(request_obj)
        self.assertEqual(interest, self.coding)
        self.assertEqual(
            Interest.objects.filter(name__iexact="programming").count(), 1
        )

    def test_student_can_rate_an_approved_custom_interest(self):
        request_obj = InterestRequest.objects.create(
            student=self.user,
            interest_name="Astronomy",
            explanation="I love space and planets.",
        )
        interest = approve_interest_request(request_obj)
        self.client.login(username="student", password="test-pass-123")

        response = self.client.post(
            reverse("rate_extra_interests"),
            {f"extra_{interest.id}": 4},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            StudentInterest.objects.get(
                user=self.user, interest=interest
            ).rating,
            4,
        )

    def test_admin_pages_render_for_a_superuser(self):
        admin_user = User.objects.create_superuser(
            username="root", email="root@example.com", password="admin-pass-123"
        )
        self.client.force_login(admin_user)

        request_obj = CareerRequest.objects.create(
            student=self.user, career_name="Data Analyst"
        )
        interest_request = InterestRequest.objects.create(
            student=self.user, interest_name="Astronomy"
        )

        urls = [
            reverse("admin:core_careerrequest_changelist"),
            reverse("admin:core_careerrequest_change", args=[request_obj.id]),
            reverse("admin:core_interestrequest_changelist"),
            reverse("admin:core_interestrequest_change", args=[interest_request.id]),
        ]
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 200)

    def test_admin_form_approval_creates_the_career(self):
        admin_user = User.objects.create_superuser(
            username="root", email="root@example.com", password="admin-pass-123"
        )
        self.client.force_login(admin_user)

        request_obj = CareerRequest.objects.create(
            student=self.user,
            career_name="Data Analyst",
            description="I enjoy numbers.",
        )
        response = self.client.post(
            reverse("admin:core_careerrequest_change", args=[request_obj.id]),
            {
                "student": self.user.id,
                "career_name": "Data Analyst",
                "description": "I enjoy numbers.",
                "requested_category": self.category.id,
                "status": RequestStatus.APPROVED,
                "admin_note": "Approved for the demo.",
                "official_category": self.category.id,
                "official_field": self.field.id,
                "official_summary": "Turns data into insight.",
                "official_description": "Analyses data and explains what it means.",
                "official_interests": [self.coding.id, self.logic.id],
                "official_skills": [self.python.id],
                "_save": "Save",
            },
        )
        self.assertEqual(response.status_code, 302)

        request_obj.refresh_from_db()
        self.assertEqual(request_obj.status, RequestStatus.APPROVED)
        self.assertIsNotNone(request_obj.approved_career)
        self.assertTrue(Career.objects.filter(title="Data Analyst").exists())


MINI_CATEGORIES = [
    {
        "name": "Test Category",
        "icon": "🧪",
        "description": "A category used by the import tests.",
        "renamed_from": "Old Name",
        "fields": [
            {
                "name": "Existing Field",
                "skills": ["Existing Skill", "Brand New Skill"],
                "interests": [
                    ("Existing Interest", 5),
                    ("Brand New Interest", 3),
                ],
                "tools": "Tool A, Tool B",
                "education": "A relevant degree.",
                "careers": [
                    (
                        "Existing Career",
                        "An existing role that must keep its original description.",
                    ),
                    (
                        "Brand New Career",
                        "A brand new role created by the importer.",
                    ),
                ],
            }
        ],
    }
]


class CatalogueImportTests(TestCase):
    """The import command must build the hierarchy and be safe to repeat."""

    def setUp(self):
        self.skill = Skill.objects.create(name="Existing Skill", slug="existing-skill")
        self.interest = Interest.objects.create(
            name="Existing Interest",
            slug="existing-interest",
            question="I enjoy testing.",
        )
        self.category = MajorCategory.objects.create(name="Old Name", slug="old-name")
        self.field = CareerField.objects.create(
            name="Existing Field",
            slug="existing-field",
            major_category=self.category,
        )
        self.career = Career.objects.create(
            title="Existing Career",
            slug="existing-career",
            summary="Original summary.",
            description="Original description.",
        )

    def test_import_builds_hierarchy_and_is_repeatable(self):
        stats = import_catalogue(MINI_CATEGORIES)

        self.assertEqual(stats["categories_renamed"], 1)
        self.assertEqual(stats["categories_added"], 0)
        self.assertEqual(stats["fields_added"], 0)
        self.assertEqual(stats["careers_added"], 1)
        self.assertEqual(stats["careers_linked"], 1)

        self.category.refresh_from_db()
        self.assertEqual(self.category.name, "Test Category")
        self.assertEqual(self.category.slug, "test-category")

        # Existing careers keep their own content and only gain links.
        self.career.refresh_from_db()
        self.assertEqual(self.career.description, "Original description.")
        self.assertIn(self.field, self.career.fields.all())
        self.assertEqual(self.career.interest_links.count(), 2)
        self.assertEqual(self.career.skill_links.count(), 2)

        new = Career.objects.get(title="Brand New Career")
        self.assertEqual(new.summary, "A brand new role created by the importer.")
        self.assertIn("Test Category", new.description)
        self.assertEqual(new.education, "A relevant degree.")
        self.assertEqual(new.tools, "Tool A, Tool B")
        self.assertTrue(new.typical_tasks)
        self.assertEqual(list(new.fields.all()), [self.field])
        self.assertEqual(new.interest_links.count(), 2)
        self.assertEqual(new.skill_links.count(), 2)
        self.assertTrue(Interest.objects.filter(name="Brand New Interest").exists())
        self.assertTrue(Skill.objects.filter(name="Brand New Skill").exists())

        second = import_catalogue(MINI_CATEGORIES)
        self.assertEqual(second["categories_added"], 0)
        self.assertEqual(second["fields_added"], 0)
        self.assertEqual(second["careers_added"], 0)
        self.assertEqual(second["skills_added"], 0)
        self.assertEqual(second["interests_added"], 0)
        self.assertEqual(
            Career.objects.filter(title="Brand New Career").count(), 1
        )


class CatalogueDataTests(SimpleTestCase):
    """The shipped data really is the expanded catalogue, without importing it."""

    def test_expanded_catalogue_meets_targets(self):
        names = [category["name"] for category in CATEGORIES]
        self.assertGreaterEqual(len(names), 25)
        self.assertEqual(len(names), len(set(names)))

        titles = []
        for category in CATEGORIES:
            self.assertGreaterEqual(
                len(category["fields"]), 5, msg=category["name"]
            )
            for field in category["fields"]:
                self.assertGreaterEqual(len(field["careers"]), 2, msg=field["name"])
                self.assertTrue(field["skills"], msg=field["name"])
                self.assertTrue(field["interests"], msg=field["name"])
                self.assertTrue(field["education"], msg=field["name"])
                for title, blurb in field["careers"]:
                    self.assertTrue(title.strip())
                    self.assertTrue(blurb.strip())
                    titles.append(title)

        self.assertGreaterEqual(len(titles), 500)
        self.assertEqual(len(titles), len(set(titles)))
        self.assertGreaterEqual(len(NEW_INTERESTS), 20)


class CataloguePageTests(BaseCatalogue):
    """Search, filters, pagination and related careers on the real pages."""

    def setUp(self):
        super().setUp()
        self.client.login(username="student", password="test-pass-123")
        self.related = Career.objects.create(
            title="Backend Developer",
            slug="backend-developer",
            summary="Builds APIs and services.",
            description="Builds the server side of applications.",
        )
        self.related.fields.add(self.field)
        self.career.education = "A computer science degree."
        self.career.save()

    def test_search_by_name(self):
        response = self.client.get(reverse("career_list"), {"q": "software"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Software Developer")
        self.assertNotContains(response, "Graphic Designer")

    def test_filter_by_field(self):
        response = self.client.get(
            reverse("career_list"), {"field": self.field.slug}
        )
        self.assertContains(response, "Software Developer")
        self.assertContains(response, "Backend Developer")
        self.assertNotContains(response, "Graphic Designer")

    def test_filter_by_category(self):
        response = self.client.get(
            reverse("career_list"), {"category": self.category.slug}
        )
        self.assertContains(response, "Software Developer")
        self.assertNotContains(response, "Graphic Designer")

    def test_career_detail_shows_education_and_related_careers(self):
        response = self.client.get(
            reverse("career_detail", args=[self.career.slug])
        )
        self.assertContains(response, "Education and qualifications")
        self.assertContains(response, "A computer science degree.")
        self.assertContains(response, "Related careers")
        self.assertContains(response, "Backend Developer")

    def test_catalogue_is_paginated(self):
        for index in range(30):
            Career.objects.create(
                title=f"Test Career {index}",
                slug=f"test-career-{index}",
                description="Created for the pagination test.",
            )
        response = self.client.get(reverse("career_list"), {"page": 2})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].number, 2)
        self.assertEqual(response.context["page_obj"].paginator.per_page, 24)
        self.assertContains(response, "Showing 25")

    def test_admin_catalogue_pages_are_searchable(self):
        admin_user = User.objects.create_superuser(
            username="catalogue-admin",
            email="catalogue@example.com",
            password="admin-pass-123",
        )
        self.client.force_login(admin_user)
        urls = [
            reverse("admin:core_career_changelist"),
            reverse("admin:core_careerfield_changelist"),
            reverse("admin:core_majorcategory_changelist"),
        ]
        for url in urls:
            response = self.client.get(url, {"q": "software"})
            self.assertEqual(response.status_code, 200)


class QuizFlowTests(BaseCatalogue):
    """The one-question-at-a-time interest quiz and its scoring."""

    def setUp(self):
        super().setUp()
        self.client.login(username="student", password="test-pass-123")

        self.tech_area = QuizArea.objects.create(
            name="Technology & Computing",
            slug="technology-computing",
            description="Software and data.",
            order=1,
        )
        self.tech_area.categories.add(self.category)
        self.tech_area.interests.add(self.coding, self.logic)

        self.art_area = QuizArea.objects.create(
            name="Arts & Creative Work",
            slug="arts-creative",
            description="Art and design.",
            order=2,
        )
        self.art_area.categories.add(self.other_category)
        self.art_area.interests.add(self.design)

        self.analytical = QuizStyle.objects.create(
            name="Analytical", slug="analytical", order=1
        )
        self.creative = QuizStyle.objects.create(
            name="Creative", slug="creative", order=2
        )

        self.q1 = QuizQuestion.objects.create(
            slug="pick-a-task", prompt="Pick a task.", order=1
        )
        self.q1_tech = self.make_option(
            self.q1, 1, "Build the app.", self.tech_area, 5, self.analytical, 5
        )
        self.q1_art = self.make_option(
            self.q1, 2, "Draw the poster.", self.art_area, 5, self.creative, 5
        )

        self.q2 = QuizQuestion.objects.create(
            slug="pick-a-subject", prompt="Pick a subject.", order=2
        )
        self.q2_tech = self.make_option(
            self.q2, 1, "Computing.", self.tech_area, 5, self.analytical, 5
        )
        self.q2_art = self.make_option(
            self.q2, 2, "Art.", self.art_area, 5, self.creative, 5
        )

    def make_option(self, question, order, text, area, points, style, style_points):
        option = QuizOption.objects.create(question=question, order=order, text=text)
        QuizOptionAreaScore.objects.create(option=option, area=area, points=points)
        QuizOptionStyleScore.objects.create(
            option=option, style=style, points=style_points
        )
        return option

    def start(self):
        response = self.client.post(reverse("assessment"), {"action": "start"})
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("quiz"), response.url)
        return QuizSession.objects.filter(user=self.user).order_by("-started_at").first()

    def answer(self, number, option, follow=True):
        return self.client.post(
            f"{reverse('quiz')}?step={number}",
            {"step": number, "option": option.id},
            follow=follow,
        )

    def test_quiz_pages_require_login(self):
        self.client.logout()
        for name in ("assessment", "quiz", "recommendations"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 302)
            self.assertIn(reverse("login"), response.url)

    def test_starting_the_quiz_creates_one_session(self):
        session = self.start()
        self.assertIsNotNone(session)
        self.assertIsNone(session.completed_at)
        self.start()
        self.assertEqual(
            QuizSession.objects.filter(user=self.user, completed_at__isnull=True).count(),
            1,
        )

    def test_one_question_is_shown_at_a_time_with_progress(self):
        self.start()
        response = self.client.get(reverse("quiz"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Question 1 of 2")
        self.assertContains(response, "Pick a task.")
        self.assertNotContains(response, "Pick a subject.")
        self.assertContains(response, "Build the app.")

    def test_answering_saves_the_choice_and_moves_on(self):
        session = self.start()
        response = self.answer(1, self.q1_tech)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Question 2 of 2")

        answer = QuizAnswer.objects.get(session=session, question=self.q1)
        self.assertEqual(answer.option, self.q1_tech)

    def test_required_answer_is_validated(self):
        session = self.start()
        response = self.client.post(
            f"{reverse('quiz')}?step=1", {"step": 1}
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Choose one answer")
        self.assertEqual(QuizAnswer.objects.filter(session=session).count(), 0)
        self.assertIsNone(QuizSession.objects.get(id=session.id).completed_at)

    def test_going_back_shows_the_previous_answer(self):
        self.start()
        self.answer(1, self.q1_tech)
        response = self.client.get(f"{reverse('quiz')}?step=1")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["selected_id"], self.q1_tech.id)
        self.assertContains(response, "checked")

    def test_answers_can_be_changed_before_submitting(self):
        session = self.start()
        self.answer(1, self.q1_art)
        self.answer(1, self.q1_tech, follow=False)
        self.assertEqual(
            QuizAnswer.objects.get(session=session, question=self.q1).option,
            self.q1_tech,
        )

    def test_all_questions_must_be_answered_before_results(self):
        session = self.start()
        response = self.answer(2, self.q2_tech)
        self.assertContains(response, "unanswered question")
        session.refresh_from_db()
        self.assertIsNone(session.completed_at)
        self.assertEqual(QuizAreaResult.objects.filter(session=session).count(), 0)

        self.answer(1, self.q1_tech)
        self.answer(2, self.q2_tech)
        session.refresh_from_db()
        self.assertIsNotNone(session.completed_at)

    def test_completion_scores_areas_and_saves_career_matches(self):
        session = self.start()
        self.answer(1, self.q1_tech)
        response = self.answer(2, self.q2_tech)

        session.refresh_from_db()
        self.assertIsNotNone(session.completed_at)

        tech = session.area_results.get(area=self.tech_area)
        self.assertEqual(tech.percent, 100)
        self.assertTrue(tech.is_primary)
        self.assertIn("Build the app.", tech.explanation)

        art = session.area_results.get(area=self.art_area)
        self.assertEqual(art.percent, 0)
        self.assertFalse(art.is_primary)

        self.assertEqual(
            StudentInterest.objects.get(user=self.user, interest=self.coding).rating, 5
        )
        self.assertEqual(self.user.recommendations.first().career, self.career)

        self.assertContains(response, "Technology &amp; Computing")
        self.assertContains(response, "Software Developer")
        self.assertContains(response, "Primary interest areas")
        self.assertContains(response, "not a final decision")

    def test_secondary_interest_area_is_identified(self):
        QuizQuestion.objects.create(slug="art-one", prompt="Sketch.", order=3)
        art_one = QuizQuestion.objects.get(slug="art-one")
        art_one_option = self.make_option(
            art_one, 1, "Sketch every day.", self.art_area, 5, self.creative, 5
        )
        QuizQuestion.objects.create(slug="art-two", prompt="Paint.", order=4)
        art_two = QuizQuestion.objects.get(slug="art-two")
        art_two_option = self.make_option(
            art_two, 1, "Paint every day.", self.art_area, 5, self.creative, 5
        )

        session = self.start()
        self.answer(1, self.q1_tech)
        self.answer(2, self.q2_art)
        self.answer(3, art_one_option)
        response = self.answer(4, art_two_option)

        art = QuizAreaResult.objects.get(session=session, area=self.art_area)
        tech = QuizAreaResult.objects.get(session=session, area=self.tech_area)
        self.assertGreater(art.percent, tech.percent)
        self.assertTrue(art.is_primary)
        self.assertTrue(tech.is_secondary)
        self.assertContains(response, "Secondary interest areas")

    def test_retaking_the_quiz_keeps_the_earlier_attempt(self):
        first = self.start()
        self.answer(1, self.q1_tech)
        self.answer(2, self.q2_tech)

        response = self.client.post(reverse("assessment"), {"action": "start"})
        self.assertEqual(response.status_code, 302)
        second = (
            QuizSession.objects.filter(user=self.user, completed_at__isnull=True)
            .order_by("-started_at")
            .first()
        )
        self.assertIsNotNone(second)
        self.assertNotEqual(second.id, first.id)

    def test_results_page_prompts_for_the_quiz_when_there_is_no_result(self):
        response = self.client.get(reverse("recommendations"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Take the interest quiz first")


class QuizBroadResultTests(BaseCatalogue):
    """Weak answers must not force a strong recommendation."""

    def setUp(self):
        super().setUp()
        self.client.login(username="student", password="test-pass-123")
        self.area = QuizArea.objects.create(
            name="Technology & Computing", slug="technology-computing", order=1
        )
        self.area.categories.add(self.category)
        self.area.interests.add(self.coding)
        style = QuizStyle.objects.create(name="Technical", slug="technical", order=1)

        self.question = QuizQuestion.objects.create(
            slug="only-question", prompt="Pick one.", order=1
        )
        low = QuizOption.objects.create(
            question=self.question, order=1, text="A small technical task."
        )
        QuizOptionAreaScore.objects.create(option=low, area=self.area, points=2)
        QuizOptionStyleScore.objects.create(option=low, style=style, points=2)
        self.low_option = low

        high = QuizOption.objects.create(
            question=self.question, order=2, text="A big technical task."
        )
        QuizOptionAreaScore.objects.create(option=high, area=self.area, points=5)
        QuizOptionStyleScore.objects.create(option=high, style=style, points=5)

    def test_weak_answers_show_broader_possibilities(self):
        self.client.post(reverse("assessment"), {"action": "start"})
        response = self.client.post(
            f"{reverse('quiz')}?step=1",
            {"step": 1, "option": self.low_option.id},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "No single area stands out yet")
        self.assertContains(response, "Areas worth exploring")
        self.assertContains(response, "Software Developer")

        session = QuizSession.objects.get(user=self.user)
        result = QuizAreaResult.objects.get(session=session, area=self.area)
        self.assertEqual(result.percent, 40)
        self.assertFalse(result.is_primary)
        self.assertFalse(result.is_secondary)


class QuizSeedTests(TestCase):
    """The seed command must load the full quiz and be safe to repeat."""

    def test_seed_quiz_loads_everything_once(self):
        call_command("seed_quiz", stdout=StringIO())
        counts = (
            QuizArea.objects.count(),
            QuizStyle.objects.count(),
            QuizQuestion.objects.count(),
            QuizOption.objects.count(),
        )
        self.assertEqual(counts, (15, 7, 18, 72))
        self.assertEqual(
            QuizQuestion.objects.get(slug="group-project").options.count(), 4
        )
        self.assertTrue(
            QuizOptionAreaScore.objects.exists()
        )

        call_command("seed_quiz", stdout=StringIO())
        self.assertEqual(
            (
                QuizArea.objects.count(),
                QuizStyle.objects.count(),
                QuizQuestion.objects.count(),
                QuizOption.objects.count(),
            ),
            counts,
        )
        self.assertEqual(
            QuizQuestion.objects.get(slug="group-project").options.count(), 4
        )

    def test_quiz_admin_pages_render(self):
        call_command("seed_quiz", stdout=StringIO())
        admin_user = User.objects.create_superuser(
            username="quiz-admin", email="quiz@example.com", password="admin-pass-123"
        )
        self.client.force_login(admin_user)
        question = QuizQuestion.objects.get(slug="group-project")
        option = question.options.first()

        urls = [
            reverse("admin:core_quizquestion_changelist"),
            reverse("admin:core_quizquestion_change", args=[question.id]),
            reverse("admin:core_quizarea_changelist"),
            reverse("admin:core_quizoption_change", args=[option.id]),
            reverse("admin:core_quizsession_changelist"),
            reverse("admin:core_quizarearesult_changelist"),
        ]
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 200)


class QuizDataTests(SimpleTestCase):
    """The question bank itself covers every area and work style."""

    def test_question_bank_covers_all_areas_and_styles(self):
        area_slugs = {area["slug"] for area in QUIZ_AREAS}
        style_slugs = {style["slug"] for style in QUIZ_STYLES}
        self.assertEqual(len(area_slugs), 15)
        self.assertEqual(len(style_slugs), 7)
        self.assertEqual(len(QUIZ_QUESTIONS), 18)

        used_areas = set()
        used_styles = set()
        for question in QUIZ_QUESTIONS:
            self.assertEqual(question["order"], QUIZ_QUESTIONS.index(question) + 1)
            self.assertTrue(question["prompt"].strip())
            self.assertGreaterEqual(len(question["options"]), 3)
            for option in question["options"]:
                self.assertTrue(option["areas"], msg=question["slug"])
                self.assertTrue(option["styles"], msg=question["slug"])
                used_areas.update(option["areas"])
                used_styles.update(option["styles"])

        self.assertEqual(used_areas, area_slugs)
        self.assertEqual(used_styles, style_slugs)

        for slug in area_slugs:
            appearances = sum(
                1
                for question in QUIZ_QUESTIONS
                if any(slug in option["areas"] for option in question["options"])
            )
            self.assertGreaterEqual(appearances, 2, msg=slug)
