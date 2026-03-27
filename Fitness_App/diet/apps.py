from django.apps import AppConfig


class DietConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'diet'

    def ready(self):
        import sys
        skip_commands = ('migrate', 'makemigrations', 'test', 'shell', 'collectstatic', 'createsuperuser')
        if any(cmd in sys.argv for cmd in skip_commands):
            return
        
        if '--noreload' in sys.argv or 'RUN_MAIN' not in __import__('os').environ:
            try:
                from .scheduler import start_scheduler
                start_scheduler()
            except Exception as e:
                import logging
                logging.getLogger(__name__).error(f"Scheduler failed to start: {e}")
