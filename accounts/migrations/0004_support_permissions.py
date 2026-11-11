from django.contrib.auth.management import create_permissions

from django.db import migrations


def _get_support_group_permissions(apps):
    Group = apps.get_model('auth', 'Group')
    Permission = apps.get_model('auth', 'Permission')

    support_group = Group.objects.get(name='Support')
    permissions = Permission.objects.filter(content_type__app_label='accounts',
                                            codename__in=['view_appuser', 'change_appuser'])
    return support_group, permissions


def forwards(apps, schema_editor):
    for app_config in apps.get_app_configs():
        app_config.models_module = True
        create_permissions(app_config, verbosity=0, apps=apps)
        app_config.models_module = None

    support_group, permissions = _get_support_group_permissions(apps)
    support_group.permissions.add(*permissions)


def backwards(apps, schema_editor):
    support_group, permissions = _get_support_group_permissions(apps)
    support_group.permissions.remove(*permissions)


class Migration(migrations.Migration):
    dependencies = [
        ('accounts', '0003_create_groups'),
    ]

    operations = [migrations.RunPython(forwards, backwards),
                  ]
