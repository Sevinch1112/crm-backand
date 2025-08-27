from django.test import TestCase
from django.contrib.auth.models import User

class UserTestCase(TestCase):
    def test_create_user(self):
        user = User.objects.create_user(username="shohjahon", password="12345678")
        self.assertEqual(user.username, "shohjahon")
