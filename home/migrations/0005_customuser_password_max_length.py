from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('home', '0004_order_delivery_address_order_phone'),
    ]

    operations = [
        migrations.AlterField(
            model_name='customuser',
            name='password',
            field=models.CharField(max_length=128),
        ),
    ]
