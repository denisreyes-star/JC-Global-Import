from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("crm", "0002_paquete"),
    ]

    operations = [
        migrations.AlterField(
            model_name="interaccion",
            name="tipo",
            field=models.CharField(
                choices=[
                    ("llamada", "Llamada"),
                    ("whatsapp", "WhatsApp"),
                    ("correo", "Correo"),
                    ("reunion", "Reunion"),
                    ("cambio_estado", "Cambio de estado"),
                ],
                max_length=20,
            ),
        ),
    ]
