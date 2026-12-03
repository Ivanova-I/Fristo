from django.contrib.auth.management import create_permissions
from django.db import migrations


def _get_editors_group_permissions(apps):
    Group = apps.get_model('auth', 'Group')
    Permission = apps.get_model('auth', 'Permission')

    editors_group = Group.objects.get(name='Editors')
    permissions = Permission.objects.filter(
        content_type__app_label='providers',
        codename__in=[
            'view_provider',
            'add_provider',
            'change_provider',
            'delete_provider',
        ],
    )
    return editors_group, permissions


def forwards(apps, schema_editor):
    for app_config in apps.get_app_configs():
        app_config.models_module = True
        create_permissions(app_config, verbosity=0, apps=apps)
        app_config.models_module = None

    editors_group, permissions = _get_editors_group_permissions(apps)
    editors_group.permissions.add(*permissions)


def backwards(apps, schema_editor):
    editors_group, permissions = _get_editors_group_permissions(apps)
    editors_group.permissions.remove(*permissions)


class Migration(migrations.Migration):
    dependencies = [
        ('accounts', '0005_appuser_avatar'),
        ('providers', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]