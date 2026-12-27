from datetime import datetime

from django.apps import apps
from django.test import TestCase, Client
from django.utils.timezone import make_aware
from django.contrib.messages import get_messages

from ..models import (
    User,
    Notification,
)


class InvitationRequestTests(TestCase):
    def setUp(self):
        admin = User.objects.create_user("admin@example.com", "hunter2")
        admin.is_admin = True
        admin.save()
        user = User.objects.create_user("user@example.com", "hunter3")
        user.email_validated = True
        user.notify_on_new_invitation_request = True
        user.save()
        _, _ = admin.invited.get_or_create(
            inviter=admin,
            receiver=user,
            address=user.email,
            accepted=make_aware(datetime.now()),
        )

        self.admin = admin
        self.user = user
        config = apps.get_app_config("sic")
        config.ALLOW_REGISTRATIONS = False
        config.ALLOW_INVITATION_REQUESTS = True

    def test_invitation_request(self):
        c = Client()
        response = c.post(
            "/accounts/signup-help/",
            {"name": "user2", "address": "user2@example.com", "choose_dead": "rock"},
        )
        messages = [m.message for m in get_messages(response.wsgi_request)]
        self.assertEqual(
            messages, ["Invalid form. Error: about: This field is required."]
        )
        response = c.post(
            "/accounts/signup-help/",
            {
                "name": "user2",
                "address": "user2@example.com",
                "choose_dead": "rock",
                "about": "asdfasfsaasdfasfsaasdfasfsaasdfasfsaasdfasfsa",
            },
        )
        messages = [m.message for m in get_messages(response.wsgi_request)]
        self.assertEqual(messages, ["Request submitted."])
        notif = Notification.objects.latest("created")
        self.assertEqual(notif.user, self.user)
        self.assertEqual(notif.caused_by, None)
        self.assertEqual(notif.kind, Notification.Kind.OTHER)
        self.assertEqual(
            notif.name, "New invitation request from user2 <user2@example.com>"
        )
        self.assertEqual(
            notif.body,
            "asdfasfsaasdfasfsaasdfasfsaasdfasfsaasdfasfsa\n\nTurn these notifications off from the following page",
        )
        self.assertEqual(notif.url, "/accounts/invitations/requests/")
