from django.apps import AppConfig


class BittradingConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'Bittrading'
    
    def ready(self):
        import Bittrading.signals