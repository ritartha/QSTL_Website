from django.db import migrations

# The services that were previously hardcoded in frontend/app.js.
SERVICES = [
    [
        "system-design",
        "Custom system design",
        "⌘",
        "Purpose-built equipment around your process, sample geometry and lab constraints.",
        "From process requirements to instrument architecture, our engineering team works with your researchers to scope the right configuration. We can support thermal, gas-delivery, chamber and control-system design."
    ],
    [
        "automation",
        "Process automation",
        "⟳",
        "Reliable control and instrumentation for repeatable research workflows.",
        "We help connect sensors, process controllers and data capture into practical lab automation. Each engagement is scoped around your equipment, safety requirements and experimental workflow."
    ],
    [
        "installation",
        "Installation & commissioning",
        "⌖",
        "On-site setup, commissioning and operator handover for your new system.",
        "Our commissioning process includes installation coordination, system checks, operator orientation and handover documentation to help your team get started confidently."
    ],
    [
        "application-support",
        "Application support",
        "◉",
        "Technical guidance to help translate materials questions into experiments.",
        "Discuss process setup, experimental planning, system configuration and practical troubleshooting with our scientific and engineering team."
    ],
    [
        "maintenance",
        "Maintenance & upgrades",
        "⚙",
        "Keep equipment dependable with planned service and upgrade options.",
        "We provide service planning, component replacement and upgrade scoping to extend system usefulness as your research needs evolve."
    ],
    [
        "training",
        "User training",
        "▣",
        "Practical training for safe operation and confident day-to-day use.",
        "Training sessions can be tailored to the system configuration and experience level of your operators, with emphasis on safe operation and routine workflows."
    ]
]


def seed(apps, schema_editor):
    Service = apps.get_model("services", "Service")
    if Service.objects.exists():
        return
    for order, (slug, title, icon, summary, content) in enumerate(SERVICES):
        Service.objects.create(slug=slug, title=title, icon=icon, summary=summary, content=content, order=order, is_published=True)


class Migration(migrations.Migration):
    dependencies = [("services", "0001_initial")]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
