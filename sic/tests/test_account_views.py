import json

from datetime import datetime

from django.test import TestCase, Client
from django.utils.timezone import make_aware

from ..models import (
    User,
    Tag,
    Story,
)


class AccountViewTests(TestCase):
    def setUp(self):
        admin = User.objects.create_user("admin@example.com", "hunter2")
        admin.is_admin = True
        admin.save()
        user = User.objects.create_user("user@example.com", "hunter3")
        user.email_validated = True
        user.save()
        _, _ = admin.invited.get_or_create(
            inviter=admin,
            receiver=user,
            address=user.email,
            accepted=make_aware(datetime.now()),
        )
        user2 = User.objects.create_user("user2@example.com", "hunter4")
        user2.email_validated = True
        user2.save()
        _, _ = admin.invited.get_or_create(
            inviter=admin,
            receiver=user2,
            address=user2.email,
            accepted=make_aware(datetime.now()),
        )
        tag = Tag.objects.create(name="root")

        self.admin = admin
        self.user = user
        self.user2 = user2
        self.tag = tag

    def test_bookmarks(self):
        story_obj = Story.objects.create(
            title="foo",
            url="",
            publish_date=None,
            description=None,
            user=self.user,
            user_is_author=False,
            requires_javascript=False,
            content_warning=None,
        )
        story_obj.title = "foo"
        c = Client()
        c.force_login(self.user2)

        response = c.post("/save/", {"story_pk": story_obj.pk})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/")
        response = c.get("/accounts/bookmarks.json")
        self.assertEqual(response.status_code, 200)
        bookmarks_json = json.loads(response.content.decode("utf-8"))
        bookmarks_json[0]["created"] = None
        bookmarks_json[0]["story"]["created"] = None
        self.assertEqual(
            json.dumps(bookmarks_json),
            """[{"type": "story", "story": {"id": 1, "user": "user@example.com", "title": "foo", "description": null, "url": "", "sic_url": "https://localhost/s/1/foo/", "created": null, "publish_date": null, "tags": [], "kind": []}, "created": null, "annotation": null}]""",
        )

        response = c.get("/accounts/bookmarks/")
        self.assertEqual(response.status_code, 200)
        bookmarks = response.context["bookmarks"]
        self.assertEqual(len(list(bookmarks)), 1)

        c = Client()
        c.force_login(self.user)
        response = c.get("/accounts/bookmarks.json")
        self.assertEqual(response.status_code, 200)
        bookmarks_json = json.loads(response.content.decode("utf-8"))
        self.assertEqual(bookmarks_json, [])

        response = c.get("/accounts/bookmarks/")
        self.assertEqual(response.status_code, 200)
        bookmarks = response.context["bookmarks"]
        self.assertEqual(len(list(bookmarks)), 0)
