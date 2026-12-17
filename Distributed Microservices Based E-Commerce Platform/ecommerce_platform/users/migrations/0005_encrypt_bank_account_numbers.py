"""Re-encrypt any plaintext bank account numbers still stored in the database."""

from django.db import migrations


def encrypt_existing(apps, schema_editor):
    from users.crypto import encrypt_text, is_encrypted

    User = apps.get_model('users', 'User')
    for user in User.objects.exclude(bank_account_number='').exclude(bank_account_number__isnull=True):
        if user.bank_account_number and not is_encrypted(user.bank_account_number):
            user.bank_account_number = encrypt_text(user.bank_account_number)
            user.save(update_fields=['bank_account_number'])


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0004_alter_user_bank_account_number'),
    ]

    operations = [
        migrations.RunPython(encrypt_existing, migrations.RunPython.noop),
    ]
