from abc import ABC, abstractmethod
from typing import List, Dict, Any
from datetime import datetime
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)



class NotificationSender(ABC):
    
    @abstractmethod
    def send(self, message: str, recipient: str, **kwargs) -> bool:
        pass
    
    @abstractmethod
    def validate_recipient(self, recipient: str) -> bool:
        pass


class NotificationLogger(ABC):
    
    @abstractmethod
    def log_notification(self, notification_type: str, recipient: str, 
                        message: str, success: bool, timestamp: datetime) -> None:
        pass


class EmailNotification(NotificationSender):
    
    def validate_recipient(self, recipient: str) -> bool:
        return "@" in recipient and "." in recipient.split("@")[-1]
    
    def send(self, message: str, recipient: str, **kwargs) -> bool:

        if not self.validate_recipient(recipient):
            logger.error(f"Email inválido: {recipient}")
            return False
        
        subject = kwargs.get('subject', 'Notificación')
        

        logger.info(f"Enviando email a {recipient}")
        logger.info(f"   Asunto: {subject}")
        logger.info(f"   Mensaje: {message}")
        
        return True


class SMSNotification(NotificationSender):

    
    def validate_recipient(self, recipient: str) -> bool:
        return recipient.replace("+", "").replace("-", "").replace(" ", "").isdigit()
    
    def send(self, message: str, recipient: str, **kwargs) -> bool:

        if not self.validate_recipient(recipient):
            logger.error(f"Número telefónico inválido: {recipient}")
            return False
        
        if len(message) > 160:
            message = message[:157] + "..."
        
        logger.info(f"📱 Enviando SMS a {recipient}")
        logger.info(f"   Mensaje: {message}")

        return True


class PushNotification(NotificationSender):

    
    def validate_recipient(self, recipient: str) -> bool:

        return len(recipient) >= 10
    
    def send(self, message: str, recipient: str, **kwargs) -> bool:

        if not self.validate_recipient(recipient):
            logger.error(f"Token de dispositivo inválido: {recipient}")
            return False
        
        title = kwargs.get('title', 'Nueva notificación')
        
        logger.info(f" Enviando push notification a dispositivo {recipient[:10]}...")
        logger.info(f"   Título: {title}")
        logger.info(f"   Mensaje: {message}")
        
        return True



class ConsoleNotificationLogger(NotificationLogger):

    def log_notification(self, notification_type: str, recipient: str, 
                        message: str, success: bool, timestamp: datetime) -> None:
        status = "✅ ÉXITO" if success else " FALLO"
        print(f"[{timestamp.strftime('%Y-%m-%d %H:%M:%S')}] {status} - "
              f"{notification_type} a {recipient}")


class FileNotificationLogger(NotificationLogger):
    
    def __init__(self, filename: str = "notifications.log"):
        self.filename = filename
    
    def log_notification(self, notification_type: str, recipient: str, 
                        message: str, success: bool, timestamp: datetime) -> None:
        log_entry = {
            "timestamp": timestamp.isoformat(),
            "type": notification_type,
            "recipient": recipient,
            "message": message,
            "success": success
        }
        
        try:
            with open(self.filename, "a", encoding="utf-8") as f:
                f.write(json.dumps(log_entry, ensure_ascii=False) + "\n")
        except Exception as e:
            logger.error(f"Error guardando log: {e}")



class NotificationService:

    
    def __init__(self):
        self.senders: Dict[str, NotificationSender] = {}
        self.loggers: List[NotificationLogger] = []
    
    def register_sender(self, name: str, sender: NotificationSender) -> None:
        self.senders[name] = sender
        logger.info(f"Registrado sender: {name}")
    
    def add_logger(self, logger_instance: NotificationLogger) -> None:

        self.loggers.append(logger_instance)
    
    def send_notification(self, notification_type: str, message: str, 
                         recipient: str, **kwargs) -> bool:

        if notification_type not in self.senders:
            logger.error(f"Tipo de notificación no registrado: {notification_type}")
            return False
        
        sender = self.senders[notification_type]
        timestamp = datetime.now()
        
        try:
            success = sender.send(message, recipient, **kwargs)

            for log in self.loggers:
                log.log_notification(notification_type, recipient, message, 
                                   success, timestamp)
            
            return success
            
        except Exception as e:
            logger.error(f"Error enviando notificación: {e}")
            return False
    
    def send_bulk_notifications(self, notifications: List[Dict[str, Any]]) -> Dict[str, int]:

        stats = {"sent": 0, "failed": 0}
        
        for notification in notifications:
            success = self.send_notification(
                notification["type"],
                notification["message"],
                notification["recipient"],
                **notification.get("kwargs", {})
            )
            
            if success:
                stats["sent"] += 1
            else:
                stats["failed"] += 1
        
        return stats


def demo_notification_system():

    print("=== Demo Sistema de Notificaciones ===\n")
    
    service = NotificationService()

    service.register_sender("email", EmailNotification())
    service.register_sender("sms", SMSNotification())
    service.register_sender("push", PushNotification())
    

    service.add_logger(ConsoleNotificationLogger())
    service.add_logger(FileNotificationLogger())

    print(" Enviando notificaciones individuales...\n")
    
    service.send_notification(
        "email", 
        "Bienvenido a nuestro servicio", 
        "usuario@ejemplo.com",
        subject="¡Bienvenido!"
    )
    
    service.send_notification(
        "sms", 
        "Código de verificación: 123456", 
        "+34123456789"
    )
    
    service.send_notification(
        "push", 
        "Tienes un nuevo mensaje", 
        "device_token_123456",
        title="Nuevo mensaje"
    )
    
    print("\n Enviando notificaciones en lote...\n")
    
    bulk_notifications = [
        {
            "type": "email",
            "message": "Oferta especial para ti",
            "recipient": "cliente@ejemplo.com",
            "kwargs": {"subject": "Oferta Especial"}
        },
        {
            "type": "sms",
            "message": "Su pedido está en camino",
            "recipient": "+34987654321"
        },
        {
            "type": "push",
            "message": "Actualización disponible",
            "recipient": "device_token_789012",
            "kwargs": {"title": "Actualización"}
        }
    ]
    
    stats = service.send_bulk_notifications(bulk_notifications)
    print(f"\n Estadísticas: {stats['sent']} enviadas, {stats['failed']} fallidas")


if __name__ == "__main__":
    demo_notification_system()