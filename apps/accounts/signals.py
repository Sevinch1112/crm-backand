from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import User, EmployeeProfile, StudentProfile


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """
    Create appropriate profile when user is created
    """
    if created:
        if instance.is_student:
            # Agar birth_date yoki parent_phone berilmagan bo'lsa default qiymat
            StudentProfile.objects.create(
                user=instance,
                birth_date=None,
                parent_name='Unknown',
                parent_phone=None,
                address='Unknown'
            )
        else:
            EmployeeProfile.objects.create(
                user=instance,
                birth_date=None,
                position='Unknown'
            )


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """
    Save user profile when user is saved
    """
    if instance.is_student:
        if hasattr(instance, 'student_profile'):
            instance.student_profile.save()
    else:
        if hasattr(instance, 'employee_profile'):
            instance.employee_profile.save()
